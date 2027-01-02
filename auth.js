// PortlandLive -- Fork Stage 1: Supabase accounts (sign up / log in / log out)
// Stage 10 Part 1 added handles: a required @handle at sign-up
// (handle_available RPC, stored via handle_new_user), the caller's own
// handle in the header menu (my_handle RPC -- profiles.handle is not
// selectable by any client role, see supabase/schema-handles.sql), and a
// one-time rename for accounts whose handle was assigned from their name
// (set_handle RPC).
//
// This is the ONLY backend surface at this stage: an auth.users identity
// plus a display_name in public.profiles. No comments, no ticket posts, no
// messaging live yet -- see BUILDLOG.md / the PR description for scope.
//
// SUPABASE_ANON_KEY below is the public/anon key. It is meant to be shipped
// in client-side code -- Supabase's Row Level Security (see supabase/schema.sql)
// is what actually protects data, not secrecy of this key. The service_role
// key must NEVER appear here, in any client-side file, or in a commit.
(function () {
  "use strict";

  const FROM_CONFIRM = /[#&]type=signup(&|$)/.test(location.hash);
  const SUPABASE_URL = "https://mhdysfdqoqrohlltgsig.supabase.co";
  const SUPABASE_ANON_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1oZHlzZmRxb3Fyb2hsbHRnc2lnIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODczMjg4OTgsImV4cCI6MjEwMjkwNDg5OH0.8-U0mRC32n1oGL0JaK3iK54L3pJDoDhuXRmOXQih-h0";

  if (!window.supabase || typeof window.supabase.createClient !== "function") {
    console.error("[auth] supabase-js failed to load; auth is disabled.");
    return;
  }
  if (!SUPABASE_URL || SUPABASE_URL.indexOf("__") === 0 || !SUPABASE_ANON_KEY || SUPABASE_ANON_KEY.indexOf("__") === 0) {
    console.warn("[auth] Supabase credentials not configured yet; auth is disabled.");
    return;
  }

  const sb = window.supabase.createClient(SUPABASE_URL, SUPABASE_ANON_KEY, {
    auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true }
  });
  // Exposed only so the browser console / test harness can drive the same
  // client the UI uses when verifying auth end to end. Not used by any other
  // page script.
  window.__plAuth = sb;

  const $ = (id) => document.getElementById(id);

  const el = {
    signInBtn: $("authSignInBtn"),
    userPill: $("authUserPill"),
    displayName: $("authDisplayName"),
    quickMenuAccount: $("quickMenuAccount"),
    menuBtn: $("authMenuBtn"),
    menu: $("authMenu"),
    logoutBtn: $("authLogoutBtn"),
    overlay: $("authOverlay"),
    sheet: $("authSheet"),
    close: $("authClose"),
    tabSignIn: $("authTabSignIn"),
    tabSignUp: $("authTabSignUp"),
    title: $("authTitle"),
    form: $("authForm"),
    displayNameField: $("authDisplayNameField"),
    displayNameInput: $("authDisplayNameInput"),
    handleField: $("authHandleField"),
    handleInput: $("authHandleInput"),
    handle: $("authHandle"),
    handleEditor: $("handleEditor"),
    visibilityEditor: $("visibilityEditor"),
    nameEditor: $("nameEditor"),
    tickerEditor: $("tickerEditor"),
    emailInput: $("authEmailInput"),
    passwordInput: $("authPasswordInput"),
    submitBtn: $("authSubmitBtn"),
    msg: $("authMsg")
  };

  let mode = "signin"; // "signin" | "signup"
  let oauthOn = false; // true once Supabase says Google or Apple is enabled

  // Modes: signin, signup, and (Sep 24 2026, forgot password) "reset" --
  // email only, sends a reset link -- and "newpass" -- password only, shown
  // when someone arrives from that link.
  function setMode(next) {
    mode = next;
    const isSignUp = mode === "signup";
    const isReset = mode === "reset";
    const isNewPass = mode === "newpass";
    el.tabSignIn.classList.toggle("active", mode === "signin");
    el.tabSignUp.classList.toggle("active", isSignUp);
    el.displayNameField.hidden = !isSignUp;
    el.displayNameInput.required = isSignUp;
    if (el.handleField) el.handleField.hidden = !isSignUp;
    if (el.handleInput) el.handleInput.required = isSignUp;
    const oauthBox = document.getElementById("authOAuth");
    if (oauthBox) oauthBox.hidden = !oauthOn || isReset || isNewPass;
    const nlBox = document.getElementById("authLetter");
    if (nlBox) nlBox.hidden = !isSignUp;
    const emailField = el.emailInput.closest(".auth-field");
    const passField = el.passwordInput.closest(".auth-field");
    if (emailField) emailField.hidden = isNewPass;
    el.emailInput.required = !isNewPass;
    if (passField) passField.hidden = isReset;
    el.passwordInput.required = !isReset;
    el.passwordInput.autocomplete = (isSignUp || isNewPass) ? "new-password" : "current-password";
    const passLabel = passField && passField.querySelector(".auth-label");
    if (passLabel) passLabel.textContent = isNewPass ? "New password" : "Password";
    const forgot = document.getElementById("authForgot");
    if (forgot) forgot.hidden = mode !== "signin";
    const back = document.getElementById("authBackToSignIn");
    if (back) back.hidden = !isReset;
    const tabs = el.tabSignIn.parentNode;
    if (tabs) tabs.hidden = isReset || isNewPass;
    el.title.textContent = isSignUp ? "Sign Up" : isReset ? "Reset your password" : isNewPass ? "Choose a new password" : "Sign In";
    el.submitBtn.textContent = isSignUp ? "Create account" : isReset ? "Send reset link" : isNewPass ? "Save new password" : "Sign In";
    setMsg(isReset ? "Enter the email you signed up with and we\u2019ll send you a link to set a new password." : "");
  }

  function setMsg(text, isError) {
    el.msg.textContent = text || "";
    el.msg.classList.toggle("auth-msg-error", !!isError);
  }

  // The city's newsletter, checked, above the sign-up buttons (Jan 1 2027, Nick): the city is the one being looked at,
  // and the list lets someone who landed on the wrong one fix it. What it says when they join is kept for
  // reportSignupCity (index.html), since Google and Apple can't carry it.
  function letterFill() {
    const sel = document.getElementById("authLetterCity"), on = document.getElementById("authLetterOn");
    if (!sel || !on || typeof CITIES === "undefined") return;
    sel.innerHTML = Object.keys(CITIES).map((k) => '<option value="' + k + '">' + CITIES[k].name + "</option>").join("");
    sel.value = currentCity(); letterTick();
    try { localStorage.removeItem("ros:join"); } catch (_) {}
  }
  // Canada's email law (CASL): a box that is already ticked doesn't count as saying yes, so Vancouver's starts empty (Jan 2 2027).
  function letterTick() {
    const sel = document.getElementById("authLetterCity"), on = document.getElementById("authLetterOn");
    on.checked = !(CITIES[sel.value] || {}).country;
  }
  function letterChoice() {
    const sel = document.getElementById("authLetterCity"), on = document.getElementById("authLetterOn");
    return { city: (sel && sel.value) || currentCity(), letter: !on || on.checked };
  }
  function letterKeep() {
    const c = letterChoice(); c.at = Date.now();
    try { localStorage.setItem("ros:join", JSON.stringify(c)); } catch (_) {}
  }
  { const s = document.getElementById("authLetterCity"); if (s) s.addEventListener("change", letterTick); }
  ["authLetterCity", "authLetterOn"].forEach((id) => { const x = document.getElementById(id); if (x) x.addEventListener("change", letterKeep); });

  function openSheet(startMode) {
    setMode(startMode || "signin");
    el.form.reset();
    letterFill();
    el.overlay.classList.add("open");
    el.overlay.setAttribute("aria-hidden", "false");
    (mode === "signup" ? el.displayNameInput : mode === "newpass" ? el.passwordInput : el.emailInput).focus();
  }

  function closeSheet() {
    el.overlay.classList.remove("open");
    el.overlay.setAttribute("aria-hidden", "true");
    setMsg("");
  }

  function renderLoggedOut() {
    el.signInBtn.hidden = false;
    el.userPill.hidden = true;
    el.menu.hidden = true;
    // #authUserPill above is the RETIRED container (permanently hidden; kept
    // only because this file still looks it up by id). The row people actually
    // see is #quickMenuAccount inside the header quick-menu, and nothing was
    // clearing it -- so after signing out the header kept saying "Signed in as
    // <name>" until a reload. Clear the visible one too.
    if (el.quickMenuAccount) el.quickMenuAccount.hidden = true;
    if (el.displayName) el.displayName.textContent = "";
    if (el.handle) el.handle.textContent = "";
    renderHandleEditor(null);
    renderNameEditor(null, null);
    renderVisibilityEditor(null, null);
    renderTickerEditor(null);
  }

  // The header quick-menu is closed by its own outside-click handler in
  // index.html; a link inside it navigates without an outside click, so
  // close it the way handleLogout does.
  function closeQuickMenu() {
    const qlist = document.getElementById("quickMenuList");
    const qbtn = document.getElementById("quickMenuBtn");
    if (qlist) qlist.hidden = true;
    if (qbtn) qbtn.setAttribute("aria-expanded", "false");
  }

  function renderLoggedIn(displayName, handleInfo, visibility, userId) {
    el.signInBtn.hidden = true;
    el.userPill.hidden = false;
    el.displayName.textContent = displayName || "Account";
    el.menu.hidden = true;
    if (el.quickMenuAccount) el.quickMenuAccount.hidden = false;
    if (el.handle) {
      // Your @handle links to your own profile page (Stage 10 Part 2). The
      // handle charset is [A-Za-z0-9_] by database CHECK, so it is inert in
      // both the href and the text.
      if (handleInfo && handleInfo.handle) {
        el.handle.innerHTML = '<a href="#/u/' + encodeURIComponent(handleInfo.handle) + '">@' + handleInfo.handle + "</a>";
        const a = el.handle.querySelector("a");
        if (a) a.addEventListener("click", closeQuickMenu);
      } else {
        el.handle.textContent = "";
      }
    }
    renderHandleEditor(handleInfo);
    renderNameEditor(displayName, userId);
    renderVisibilityEditor(visibility, userId);
    renderTickerEditor(userId);
  }

  async function fetchDisplayName(userId) {
    const { data, error } = await sb
      .from("profiles")
      .select("display_name")
      .eq("id", userId)
      .single();
    if (error) {
      console.warn("[auth] could not load profile:", error.message);
      return null;
    }
    return data && data.display_name;
  }

  // profiles.handle is granted to no client role (D3), so even your own is
  // read through a SECURITY DEFINER function. Returns
  // { handle, rename_available } or null.
  async function fetchMyHandle() {
    try {
      const { data, error } = await sb.rpc("my_handle");
      if (error) {
        console.warn("[auth] my_handle unavailable:", error.message);
        return null;
      }
      const row = Array.isArray(data) ? data[0] : data;
      return row && row.handle ? { handle: row.handle, rename_available: !!row.rename_available } : null;
    } catch (err) {
      console.warn("[auth] my_handle threw:", err);
      return null;
    }
  }

  // upcoming_visibility has an explicit column grant (schema-profile-pages.sql),
  // and profiles_update_own scopes the write to your own row. Returns
  // 'followers' | 'public' | null.
  async function fetchVisibility(userId) {
    try {
      const { data, error } = await sb
        .from("profiles")
        .select("upcoming_visibility")
        .eq("id", userId)
        .single();
      if (error) {
        console.warn("[auth] could not load visibility:", error.message);
        return null;
      }
      return data && data.upcoming_visibility ? data.upcoming_visibility : null;
    } catch (err) {
      console.warn("[auth] visibility threw:", err);
      return null;
    }
  }

  // Who may see your upcoming shows, saved shows and stubs (D1): your
  // accepted followers, everyone, or no one (Sep 17 2026 -- 'private').
  // One setting, profiles.upcoming_visibility, read by can_see_upcoming().
  // Your name (Sep 23 2026, Nick: Tim couldn't change his). The name people
  // see -- not the @handle, which stays fixed. profiles.display_name is
  // already updatable by its owner (grant + profiles_update_own); the table
  // allows 1-60 characters. New activity shows the new name; comments and
  // posts made before keep the name they were made with.
  function renderNameEditor(displayName, userId) {
    const slot = el.nameEditor;
    if (!slot) return;
    if (!userId) {
      slot.hidden = true;
      slot.innerHTML = "";
      return;
    }
    slot.hidden = false;
    slot.innerHTML =
      '<div class="handle-edit">' +
        '<label class="av-edit-note" style="padding:0" for="pfNameInput">Your name</label>' +
        '<div class="handle-edit-row">' +
          '<input type="text" id="pfNameInput" maxlength="60" autocomplete="name" data-name-input>' +
          '<button type="button" class="av-edit-btn" data-name-save>Save</button>' +
        "</div>" +
        '<div class="handle-edit-msg" data-name-msg>The name people see on your profile and posts.</div>' +
      "</div>";
    const input = slot.querySelector("[data-name-input]");
    const btn = slot.querySelector("[data-name-save]");
    const msg = slot.querySelector("[data-name-msg]");
    input.value = displayName || "";
    async function save() {
      const next = input.value.replace(/\s+/g, " ").trim();
      if (!next) { msg.textContent = "Your name can't be blank."; return; }
      if (next === (displayName || "")) { msg.textContent = "That's already your name."; return; }
      btn.disabled = true;
      msg.textContent = "Saving\u2026";
      const { error } = await sb.from("profiles").update({ display_name: next }).eq("id", userId);
      btn.disabled = false;
      if (error) { msg.textContent = /objectionable_content/i.test(error.message || "") ? "That name has language we don't allow. See the Terms of Use." : "Couldn't save that. Try again."; return; }
      displayName = next;
      msg.textContent = "Saved.";
      if (el.displayName) el.displayName.textContent = next;
      try {
        if (typeof AV_CACHE !== "undefined" && AV_CACHE[userId]) AV_CACHE[userId].display_name = next;
        if (typeof window.reRenderCurrentView === "function") window.reRenderCurrentView();
      } catch (_) {}
    }
    btn.addEventListener("click", save);
    input.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); save(); } });
  }

  // Opening the bookmark menu re-reads the People-you-may-know switches.
  (function () {
    const qb = document.getElementById("quickMenuBtn");
    if (qb) qb.addEventListener("click", function () {
      const vs = el.visibilityEditor;
      if (vs && !vs.hidden && typeof vs._readPymk === "function") vs._readPymk();
      if (vs && !vs.hidden && typeof vs._readCities === "function") vs._readCities();
    });
  })();

  // Your city: on this device at once, and on the account when signed in, so the website and the app agree. What's on
  // screen doesn't change, and neither do newsletters. Resolves false (and puts it back) if the account didn't take it.
  let savingHome = false;
  window.saveHomeCity = async function (c) {
    let was = null;
    try { was = localStorage.getItem("ros:city"); } catch (_) {}
    keepHome(c);
    savingHome = true;
    try {
      const { data } = await sb.auth.getSession();
      if (!data || !data.session) return true;
      const { error } = await sb.auth.updateUser({ data: { home_city: c } });
      if (!error) return true;
    } catch (_) {} finally { savingHome = false; }
    if (was) keepHome(was);
    else { try { localStorage.removeItem("ros:city"); localStorage.removeItem("ros:home"); } catch (_) {} document.dispatchEvent(new Event("ros:home")); }
    return false;
  };
  function keepHome(c) {
    const cur = currentCity();
    setHomeCity(c);
    if (document.documentElement.classList.contains("ros-app")) lookAtCity(cur);
  }
  // Picked on another device: it's home here too, from the next time this one opens.
  function homeFromAccount(session) {
    const c = session && session.user && (session.user.user_metadata || {}).home_city;
    if (savingHome || typeof CITIES === "undefined" || !CITIES[c]) return;
    let has = null; try { has = localStorage.getItem("ros:city"); } catch (_) {}
    if (has !== c) keepHome(c);
  }

  function renderVisibilityEditor(visibility, userId) {
    const slot = el.visibilityEditor;
    if (!slot) return;
    if (!visibility || !userId) {
      slot.hidden = true;
      slot.innerHTML = "";
      return;
    }
    slot.hidden = false;
    slot.innerHTML =
      '<div class="handle-edit">' +
        // Your city (Jan 1 2027, Nick: "There should be a default city"). The list is the city menu's.
        '<label class="av-edit-note" style="padding:0" for="pfCitySelect">Your city</label>' +
        '<select id="pfCitySelect" data-city-select>' + Array.from(document.querySelectorAll("#cityMenu .city-opt")).filter((o) => !o.hidden).map((o) =>
          '<option value="' + o.getAttribute("data-city") + '">' + CITIES[o.getAttribute("data-city")].name + "</option>").join("") + "</select>" +
        '<div class="handle-edit-msg" data-city-msg role="status" style="margin-bottom:10px">Rain Or Shows opens here. You can still look at any city.</div>' +
        '<label class="av-edit-note" style="padding:0" for="pfVisSelect">Shows & stubs visible to</label>' +
        '<select id="pfVisSelect" data-vis-select>' +
          '<option value="followers">Followers only</option>' +
          '<option value="public">Everyone</option>' +
          '<option value="private">No one</option>' +
        "</select>" +
        '<div class="handle-edit-msg" data-vis-msg>Your upcoming shows, saved shows and stubs.</div>' +
        // People you may know (Sep 22 2026): both on unless switched off.
        '<label class="av-edit-note" style="padding:6px 0 0;display:flex;gap:6px;align-items:center"><input type="checkbox" data-pymk-pref="suggest_me" checked> Suggest me to others</label>' +
        '<label class="av-edit-note" style="padding:2px 0 0;display:flex;gap:6px;align-items:center"><input type="checkbox" data-pymk-pref="show_card" checked> Show People you may know</label>' +
        // Message emails (Sep 22 2026): one email per unread conversation.
        '<label class="av-edit-note" style="padding:2px 0 0;display:flex;gap:6px;align-items:center"><input type="checkbox" data-dm-email checked> Email me about messages and follow requests</label>' +
        // Which cities' newsletter: a drop-down (Nick, Jan 1 2027) holding the same checkboxes as #/newsletter.
        '<div data-nl hidden><div class="av-edit-note" style="padding:10px 0 0">Thursday newsletter</div>' +
        '<details class="set-dd"><summary><span data-nl-now></span><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></summary><div class="set-nl"></div></details>' +
        '<div class="handle-edit-msg" data-nl-msg role="status">The week\u2019s shows by email. Free-ticket alerts follow the same choice.</div></div>' +
      "</div>";
    const sel = slot.querySelector("[data-vis-select]");
    const msg = slot.querySelector("[data-vis-msg]");
    const pymkBoxes = slot.querySelectorAll("[data-pymk-pref]");
    // Read the saved switches now AND every time the menu opens (Sep 24 2026,
    // Nick: "Don't show this" on the card hid it, but this box stayed checked
    // -- the menu had read the setting once, at sign-in, and never again).
    slot._readPymk = function () {
      Promise.resolve(sb.rpc("pymk_prefs_get")).then(function (r) {
        const row = r && !r.error && r.data ? (Array.isArray(r.data) ? r.data[0] : r.data) : null;
        if (!row) return;
        pymkBoxes.forEach(function (b) { if (!b.disabled) b.checked = row[b.getAttribute("data-pymk-pref")] !== false; });
      }).catch(function () {});
    };
    slot._readPymk();
    const citySel = slot.querySelector("[data-city-select]"), cityMsg = slot.querySelector("[data-city-msg]");
    citySel.value = homeCity();
    citySel.addEventListener("change", async () => {
      const c = citySel.value;
      citySel.disabled = true;
      cityMsg.textContent = "Saving\u2026";
      const ok = await window.saveHomeCity(c);
      citySel.disabled = false;
      citySel.value = homeCity();
      cityMsg.textContent = ok ? "Saved. Rain Or Shows opens on " + cityThe(c) + " from now on." : "Couldn\u2019t save. Try again.";
    });
    slot._readCities = function () {
      citySel.value = homeCity();
      const nl = slot.querySelector("[data-nl]");
      Promise.resolve(sb.rpc("newsletter_cities_get")).then(function (r) {
        if (!r || r.error || !Array.isArray(r.data) || !r.data.length) return;
        newsletterBoxes(nl.querySelector(".set-nl"), nl.querySelector("[data-nl-msg]"), r.data, function (names) {
          nl.querySelector("[data-nl-now]").textContent = names.join(", ") || "None";
        });
        nl.hidden = false;
      }).catch(function () {});
    };
    slot._readCities();
    const dmEmailBox = slot.querySelector("[data-dm-email]");
    Promise.resolve(sb.rpc("dm_email_pref_get")).then(function (r) {
      if (r && !r.error && dmEmailBox) dmEmailBox.checked = r.data !== false;
    }).catch(function () {});
    if (dmEmailBox) dmEmailBox.addEventListener("change", async function () {
      dmEmailBox.disabled = true;
      try {
        const { error } = await sb.rpc("dm_email_pref_set", { p_enabled: dmEmailBox.checked });
        if (error) { dmEmailBox.checked = !dmEmailBox.checked; msg.textContent = "Couldn\u2019t save. Try again."; msg.classList.add("is-error"); }
      } catch (err) { dmEmailBox.checked = !dmEmailBox.checked; }
      finally { dmEmailBox.disabled = false; }
    });
    pymkBoxes.forEach(function (b) {
      b.addEventListener("change", async function () {
        const key = b.getAttribute("data-pymk-pref");
        const args = key === "suggest_me" ? { p_suggest_me: b.checked } : { p_show_card: b.checked };
        b.disabled = true;
        try {
          const { error } = await sb.rpc("pymk_prefs_set", args);
          if (error) { b.checked = !b.checked; msg.textContent = "Couldn\u2019t save. Try again."; msg.classList.add("is-error"); }
          else if (key === "show_card" && typeof window.__pymkReset === "function") { window.__pymkReset(b.checked); }
        } catch (err) { b.checked = !b.checked; }
        finally { b.disabled = false; }
      });
    });
    sel.value = visibility;
    sel.addEventListener("change", async () => {
      const next = sel.value === "public" ? "public" : sel.value === "private" ? "private" : "followers";
      sel.disabled = true;
      msg.classList.remove("is-error");
      msg.textContent = "Saving\u2026";
      try {
        const { error } = await sb.from("profiles").update({ upcoming_visibility: next }).eq("id", userId);
        if (error) {
          msg.textContent = "Couldn\u2019t save. Try again.";
          msg.classList.add("is-error");
          sel.value = visibility;
        } else {
          visibility = next;
          msg.textContent = next === "public" ? "Anyone can see your shows and stubs."
            : next === "private" ? "Only you can see your shows and stubs."
            : "Only followers you\u2019ve approved can see your shows and stubs.";
        }
      } catch (err) {
        msg.textContent = "Couldn\u2019t save. Try again.";
        msg.classList.add("is-error");
        sel.value = visibility;
      } finally {
        sel.disabled = false;
      }
    });
  }

  // Ticker editor (Sep 18 2026): moderators write ticker lines here instead
  // of editing news.json. A line, the last day it runs, Add; the list below
  // shows what's on file with an x to delete. Rendered only when
  // is_moderator() says so.
  let _tickerRun = 0;
  async function renderTickerEditor(userId) {
    const slot = el.tickerEditor;
    if (!slot) return;
    if (!userId) { slot.hidden = true; slot.innerHTML = ""; slot.dataset.for = ""; paintHealth(); return; }
    // Once per signed-in user: refreshAuthUI runs several times as a session
    // settles, and each pass was appending its own Media line (Sep 19 2026).
    if (slot.dataset.for === userId && slot.innerHTML) return;
    const run = ++_tickerRun;
    let isMod = false;
    try { const r = await sb.rpc("is_moderator"); isMod = !r.error && r.data === true; } catch (_) {}
    if (run !== _tickerRun) return;
    if (!isMod) { slot.hidden = true; slot.innerHTML = ""; slot.dataset.for = ""; paintHealth(); return; }
    slot.dataset.for = userId;
    slot.hidden = false;
    const today = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Los_Angeles", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
    const twoWeeks = new Date(today + "T12:00:00"); twoWeeks.setDate(twoWeeks.getDate() + 14);
    const dflt = twoWeeks.toISOString().slice(0, 10);
    // Folded behind a "Ticker" line so the menu stays short on a phone.
    // All of it sits under one switch (Jan 1 2027): off, a moderator sees the site
    // as a visitor does. setModTools() in index.html hides or shows the rest.
    slot.innerHTML =
      '<button type="button" class="mod-sw" role="switch" data-mod-sw><span><b>Moderator tools</b><em></em></span><i aria-hidden="true"></i></button>' +
      '<a class="quick-menu-pill" href="#/claims">Band and venue claims</a>' +
      '<button type="button" class="quick-menu-pill ticker-head" data-tk-toggle aria-expanded="false">Ticker <span class="ticker-caret">&#9656;</span></button>' +
      '<div class="handle-edit ticker-edit" hidden>' +
        '<input id="tkText" type="text" maxlength="200" placeholder="A line for the bar\u2026" data-tk-text>' +
        // One city or all of them (Dec 31 2026, Nick: the bar must be city specific). Saved as "[Seattle] the line".
        '<select data-tk-city aria-label="Which city sees this line"><option value="">Every city</option>' +
          (typeof CITIES === "undefined" ? [] : Object.keys(CITIES)).map(function (c) { return '<option value="' + CITIES[c].name + '">' + CITIES[c].name + ' only</option>'; }).join("") + '</select>' +
        '<label class="av-edit-note" style="padding:6px 0 0" for="tkUntil">Runs until</label>' +
        '<div class="ticker-edit-row">' +
        '<input id="tkUntil" type="date" value="' + dflt + '" min="' + today + '" data-tk-until>' +
        '<button type="button" class="quick-menu-pill ticker-add" data-tk-add>Add</button></div>' +
        '<div class="handle-edit-msg" data-tk-msg></div>' +
        '<div class="ticker-list" data-tk-list></div>' +
      "</div>";
    slot.querySelector("[data-mod-sw]").onclick = function (e) {
      e.stopPropagation();
      setModTools(!modToolsOn());
      paintHealth();
    };
    slot.querySelector("[data-tk-toggle]").onclick = function (e) {
      e.stopPropagation();
      const box = slot.querySelector(".ticker-edit"), open = box.hidden;
      box.hidden = !open; this.setAttribute("aria-expanded", open ? "true" : "false");
      this.querySelector(".ticker-caret").innerHTML = open ? "&#9662;" : "&#9656;";
    };
    const msg = slot.querySelector("[data-tk-msg]"), list = slot.querySelector("[data-tk-list]");
    async function load() {
      try {
        const r = await sb.rpc("ticker_lines_all");
        const rows = (r && !r.error && r.data) || [];
        list.innerHTML = rows.length ? rows.map(function (l) {
          const live = l.run_from <= today && l.run_until >= today;
          return '<div class="ticker-line' + (live ? "" : " is-off") + '"><span class="ticker-line-text">' + esc(l.text) + '</span>' +
                 '<span class="ticker-line-until">' + (live ? "until " : (l.run_until < today ? "ended " : "from " + esc(l.run_from) + " to ")) + esc(l.run_until) + '</span>' +
                 '<button type="button" class="ticker-line-del" data-tk-edit="' + esc(l.id) + '" data-tk-edit-text="' + esc(l.text) + '" data-tk-edit-until="' + esc(l.run_until) + '" title="Edit line" aria-label="Edit this ticker line">&#9998;</button>' +
                 '<button type="button" class="ticker-line-del" data-tk-del="' + esc(l.id) + '" title="Delete line" aria-label="Delete this ticker line">&times;</button></div>';
        }).join("") : '<div class="handle-edit-msg">No lines of yours on file.</div>';
      } catch (_) {}
    }
    function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]; }); }
    // Assigned, not added: refreshAuthUI re-renders this editor on every auth
    // event, and stacked listeners fired Add (and the delete confirm) once per
    // render -- three rows from one click (Sep 18 2026).
    // Editing (Sep 21 2026, Nick: "modify the stubs for prizes on the ticker"):
    // the pencil loads a line into the boxes above and Add becomes Save. Save
    // writes the new line, then removes the old one, so a failed save never
    // loses the line that was there.
    let editingId = null;
    function stopEditing() {
      editingId = null;
      const b = slot.querySelector("[data-tk-add]"); if (b) b.textContent = "Add";
      const c = slot.querySelector("[data-tk-cancel]"); if (c) c.remove();
    }
    slot.onclick = async function (e) {
      e.stopPropagation();
      const ed = e.target.closest("[data-tk-edit]");
      if (ed) {
        editingId = ed.getAttribute("data-tk-edit");
        const was = (ed.getAttribute("data-tk-edit-text") || "").match(/^(?:\[([^\]]+)\]\s*)?([\s\S]*)$/);
        const ci = slot.querySelector("[data-tk-city]"); ci.value = was[1] || ""; if (ci.selectedIndex < 0) ci.value = "";
        slot.querySelector("[data-tk-text]").value = ci.value === (was[1] || "") ? was[2] : was[0];
        const u = ed.getAttribute("data-tk-edit-until") || "";
        const ui = slot.querySelector("[data-tk-until]"); if (u) { if (u < ui.min) ui.min = u; ui.value = u; }
        const b = slot.querySelector("[data-tk-add]"); b.textContent = "Save";
        if (!slot.querySelector("[data-tk-cancel]")) {
          const c = document.createElement("button"); c.type = "button"; c.className = "quick-menu-pill ticker-add"; c.setAttribute("data-tk-cancel", ""); c.textContent = "Cancel";
          b.parentNode.appendChild(c);
        }
        msg.textContent = "Editing \u2014 change the line or the date, then Save.";
        slot.querySelector("[data-tk-text]").focus();
        return;
      }
      if (e.target.closest("[data-tk-cancel]")) { stopEditing(); slot.querySelector("[data-tk-text]").value = ""; msg.textContent = ""; return; }
      const add = e.target.closest("[data-tk-add]");
      if (add) {
        const typed = slot.querySelector("[data-tk-text]").value.trim(), only = slot.querySelector("[data-tk-city]").value;
        const text = typed && only ? "[" + only + "] " + typed : typed, until = slot.querySelector("[data-tk-until]").value;
        if (!text) { msg.textContent = "Type the line first."; return; }
        if (!until) { msg.textContent = "Pick the last day it runs."; return; }
        const wasEditing = editingId;
        add.disabled = true; msg.textContent = wasEditing ? "Saving\u2026" : "Adding\u2026";
        try {
          const r = await sb.rpc("ticker_add", { p_text: text, p_until: until });
          if (r.error) { msg.textContent = "Couldn\u2019t " + (wasEditing ? "save" : "add") + ": " + r.error.message; }
          else {
            if (wasEditing) {
              try { const d = await sb.rpc("ticker_delete", { p_id: wasEditing }); if (d.error) msg.textContent = "Saved, but the old line is still there: " + d.error.message; } catch (_) {}
            }
            if (!/still there/.test(msg.textContent)) msg.textContent = (wasEditing ? "Saved. " : "") + "On the bar the next time the site loads.";
            slot.querySelector("[data-tk-text]").value = ""; stopEditing(); await load();
          }
        } catch (err) { msg.textContent = "Couldn\u2019t " + (wasEditing ? "save" : "add") + ". Try again."; }
        add.disabled = false;
        return;
      }
      const del = e.target.closest("[data-tk-del]");
      if (del) {
        if (!confirm("Delete this ticker line?")) return;
        del.disabled = true;
        try { const r = await sb.rpc("ticker_delete", { p_id: del.getAttribute("data-tk-del") }); if (r.error) { msg.textContent = "Couldn\u2019t delete: " + r.error.message; del.disabled = false; return; } }
        catch (_) { del.disabled = false; return; }
        await load();
      }
    };
    slot.querySelector("[data-tk-text]").onkeydown = function (e) { if (e.key === "Enter") { e.preventDefault(); slot.querySelector("[data-tk-add]").click(); } };
    await load();
    // Media usage (Sep 18 2026): files and bytes per bucket, so growth is
    // visible before Spend Cap's ceiling is. Storage only; egress is on the
    // Supabase dashboard (Reports -> Usage) and in its quota emails.
    try {
      const u = await sb.rpc("media_usage");
      const rows = (u && !u.error && u.data) || [];
      if (rows.length) {
        const gb = function (b) { return (b / 1073741824).toFixed(2) + " GB"; };
        const total = rows.reduce(function (s, r) { return s + Number(r.bytes || 0); }, 0);
        const old = slot.querySelector(".ticker-usage"); if (old) old.remove();
        const line = document.createElement("div");
        line.className = "handle-edit-msg ticker-usage";
        line.title = rows.map(function (r) { return r.bucket + ": " + r.files + " files, " + gb(Number(r.bytes || 0)); }).join("\n");
        line.textContent = "Media " + gb(total) + " of 100 GB \u00b7 " + rows.reduce(function (s, r) { return s + Number(r.files || 0); }, 0) + " files";
        slot.appendChild(line);
      }
    } catch (_) {}
    paintHealth();
  }

  // Feed health (Sep 24 2026, Nick): the build's safety-net report, from
  // shows.json "health" (index.html puts it on window.__plHealth and fires
  // "pl-health"). Moderators only: a line in the menu under Ticker, and a
  // rust dot on the bookmark button while anything needs a look.
  function paintHealth() {
    const slot = el.tickerEditor, btn = document.getElementById("quickMenuBtn");
    const isMod = !!(slot && !slot.hidden && slot.dataset.for);
    const h = window.__plHealth;
    // Build-time items from shows.json, plus notes the page works out itself
    // (the Heating Up revisit flag).
    const items = ((h && Array.isArray(h.items)) ? h.items : []).concat(window.__plHealthExtra || []);
    // A venue with nothing upcoming posted yet is news, not an alarm: no dot.
    const loud = items.filter(function (i) { return i.kind !== "quiet"; });
    const on = isMod && modToolsOn();
    if (btn) btn.classList.toggle("has-alert", on && loud.length > 0);
    if (!slot) return;
    slot.classList.toggle("mod-on", on);
    const sw = slot.querySelector("[data-mod-sw]");
    if (sw) {
      sw.setAttribute("aria-checked", on ? "true" : "false");
      // With the dot gone, the count still shows here.
      sw.querySelector("em").textContent = on ? "On. Visitors don\u2019t see these." :
        "Off. You see what visitors see." + (loud.length ? " Feed health has " + items.length + (items.length === 1 ? " note." : " notes.") : "");
    }
    const old = slot.querySelector(".feed-health"); if (old) old.remove();
    if (!isMod || (!h && !items.length)) return;
    const md = function (iso) {
      if (!iso) return "";
      const d = new Date(iso + "T12:00:00");
      return isNaN(d) ? iso : d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
    };
    const esc = function (t) { return String(t == null ? "" : t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
    const line = function (i) {
      const v = "<b>" + esc(i.venue) + "</b> \u2014 ";
      if (i.kind === "zero") return v + "scraped 0. Showing " + i.shown + " from the last good scrape (" + md(i.since) + "). Drops off " + md(i.drops) + " unless fixed." + (i.why ? " Tiers: " + esc(i.why) + "." : "");
      if (i.kind === "quiet") return v + esc(i.why || "nothing upcoming posted yet") + ".";
      if (i.kind === "partial") return v + "scraped " + i.scraped + " (usually ~" + i.usual + "). Added back " + i.added + " since " + md(i.since) + ". Drops off " + md(i.drops) + ".";
      if (i.kind === "expired") return v + (i.seasonal ? "off-season; shows dropped after " : "shows DROPPED today after ") + i.days + " days without a good scrape.";
      if (i.kind === "dark") return v + "no shows on the site since " + md(i.since) + " (" + i.days + " days).";
      if (i.kind === "empty") return v + "page loaded but found nothing" + (i.why ? " (" + esc(i.why) + ")" : "") + ".";
      if (i.kind === "tm") return v + "got " + i.scraped + " of ~" + i.usual + "; kept " + i.added + " from " + md(i.since) + ".";
      if (i.kind === "short") return v + i.scraped + " upcoming but nothing past " + md(i.furthest) + " (" + i.days + " days out). Calendar may be paged or behind a next-month button.";
      if (i.kind === "stale") return v + "no newly announced show since " + md(i.since) + " (" + i.days + " days). Reader may be stuck.";
      if (i.kind === "note") return v + esc(i.text || "");
      return v + esc(i.kind);
    };
    const box = document.createElement("div");
    box.className = "feed-health";
    if (!items.length) {
      box.innerHTML = '<div class="quick-menu-pill feed-health-head ok">\u2713 All venues scraping' +
        ((h && h.checked) ? " \u00b7 " + md(h.checked) : "") + "</div>";
    } else {
      box.innerHTML = '<button type="button" class="quick-menu-pill feed-health-head" aria-expanded="false">\u26a0 Feed health \u00b7 ' +
        items.length + (items.length === 1 ? " venue" : " venues") + ' <span class="ticker-caret">&#9656;</span></button>' +
        '<div class="feed-health-list" hidden>' + items.map(function (i) { return "<div>" + line(i) + "</div>"; }).join("") +
        ((h && h.checked) ? '<div class="handle-edit-msg">Build checked ' + md(h.checked) + "</div>" : "") + "</div>";
      box.querySelector("button").onclick = function (e) {
        e.stopPropagation();
        const list = box.querySelector(".feed-health-list"), open = list.hidden;
        list.hidden = !open; this.setAttribute("aria-expanded", open ? "true" : "false");
        this.querySelector(".ticker-caret").innerHTML = open ? "&#9662;" : "&#9656;";
      };
    }
    slot.appendChild(box);
  }
  window.addEventListener("pl-health", paintHealth);

  async function refreshAuthUI() {
    const { data: { session } } = await sb.auth.getSession();
    if (!session || !session.user) {
      renderLoggedOut();
      return;
    }
    const [name, handleInfo, visibility] = await Promise.all([
      fetchDisplayName(session.user.id),
      fetchMyHandle(),
      fetchVisibility(session.user.id)
    ]);
    renderLoggedIn(name, handleInfo, visibility, session.user.id);
  }

  // Same charset and length as the database CHECK. Checked here first so the
  // form can explain the rule instead of round-tripping a guaranteed no.
  const HANDLE_RE = /^[A-Za-z0-9_]{3,20}$/;
  const HANDLE_RULE = "Handles are 3\u201320 letters, numbers or underscores.";

  // true = definitely taken (or reserved -- the RPC does not say which),
  // false = definitely free, null = could not tell (RPC missing or errored).
  // Null deliberately does NOT block signup; the database is the final word.
  async function handleTaken(handle) {
    try {
      const { data, error } = await sb.rpc("handle_available", { candidate: handle });
      if (error || typeof data !== "boolean") {
        console.warn("[auth] handle_available unavailable:", error && error.message);
        return null;
      }
      return !data;
    } catch (err) {
      console.warn("[auth] handle_available threw:", err);
      return null;
    }
  }

  // Tokens raised by handle_new_user / set_handle, plus GoTrue's flattening
  // of any trigger error into a generic "Database error saving new user".
  function handleErrorMessage(error) {
    const msg = ((error && error.message) || "").toLowerCase();
    if (msg.indexOf("objectionable_content") !== -1) return "That has language we don't allow. See the Terms of Use.";
    if (msg.indexOf("handle_taken") !== -1 || msg.indexOf("profiles_handle_lower_idx") !== -1) return "That handle is taken. Try another.";
    if (msg.indexOf("handle_reserved") !== -1) return "That handle is reserved. Try another.";
    if (msg.indexOf("handle_invalid") !== -1) return HANDLE_RULE;
    if (msg.indexOf("handle_rename_unavailable") !== -1) return "This handle has already been changed once.";
    if (msg.indexOf("rate_limited") !== -1) return "Too many attempts. Wait a minute and try again.";
    if (msg.indexOf("database error saving new user") !== -1) return "That handle is taken. Try another.";
    return null;
  }

  // The one-time rename. Shown only when the account's handle was assigned
  // from its display name (backfill, or a sign-up from before handles) and
  // the rename has not been used. set_handle() clears the flag server-side;
  // nothing here can grant a second go.
  function renderHandleEditor(info) {
    const slot = el.handleEditor;
    if (!slot) return;
    if (!info || !info.rename_available) {
      slot.hidden = true;
      slot.innerHTML = "";
      return;
    }
    slot.hidden = false;
    slot.innerHTML =
      // Labelled as the @handle, with the @ shown, so it doesn't read as a
      // second copy of the "Your name" box above it (Sep 23 2026, Nick).
      '<div class="handle-edit">' +
        '<div class="av-edit-note" style="padding:0">Your @handle</div>' +
        '<div class="handle-edit-row">' +
          '<span class="handle-at" aria-hidden="true">@</span>' +
          '<input type="text" maxlength="20" autocapitalize="off" spellcheck="false" aria-label="New @handle" placeholder="' + info.handle.replace(/"/g, "&quot;") + '" data-handle-input>' +
          '<button type="button" class="av-edit-btn" data-handle-save>Save</button>' +
        '</div>' +
        '<div class="handle-edit-msg" data-handle-msg>How people find and mention you. It was made from your name; you can change it once.</div>' +
      '</div>';
    const input = slot.querySelector("[data-handle-input]");
    const save = slot.querySelector("[data-handle-save]");
    const msg = slot.querySelector("[data-handle-msg]");
    const say = (t, isErr) => { msg.textContent = t || ""; msg.classList.toggle("is-error", !!isErr); };

    async function submit() {
      const next = input.value.trim();
      if (!HANDLE_RE.test(next)) { say(HANDLE_RULE, true); input.focus(); return; }
      if (next.toLowerCase() === info.handle.toLowerCase()) { say("That is already your handle.", true); return; }
      save.disabled = true;
      say("Saving\u2026");
      try {
        // set_handle returns its outcome as a status string ('ok' or a
        // token) rather than raising, so a refused or failed attempt is
        // still counted against the rate limit -- see
        // supabase/schema-profile-pages.sql. A thrown error here is
        // something else (network, not signed in).
        const { data, error } = await sb.rpc("set_handle", { p_handle: next });
        if (error) {
          say(handleErrorMessage(error) || error.message, true);
          save.disabled = false;
          return;
        }
        if (data !== "ok") {
          say(handleErrorMessage({ message: String(data || "") }) || "Couldn\u2019t change that. Try another.", true);
          save.disabled = false;
          return;
        }
        // Server confirmed; re-read so the flag and header come from the
        // database, not from what we hoped happened.
        await refreshAuthUI();
      } catch (err) {
        say("Something went wrong. Try again.", true);
        save.disabled = false;
      }
    }
    save.addEventListener("click", submit);
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); submit(); } });
  }

  async function handleSubmit(evt) {
    evt.preventDefault();
    setMsg("");
    el.submitBtn.disabled = true;
    try {
      if (mode === "signup") {
        const displayName = el.displayNameInput.value.trim();
        if (!displayName) {
          setMsg("Enter a display name.", true);
          return;
        }
        // Display names are no longer unique (Stage 10 Part 1); the handle
        // is. It is the addressable key, so it is required, shape-checked
        // here, and availability-checked through handle_available -- a
        // SECURITY DEFINER RPC granted to anon, because sign-up has no
        // session and profiles.handle is selectable by nobody. If the check
        // itself fails we fall through and let the database decide rather
        // than blocking a legitimate signup.
        const handle = (el.handleInput ? el.handleInput.value : "").trim();
        if (!HANDLE_RE.test(handle)) {
          setMsg(HANDLE_RULE, true);
          if (el.handleInput) { el.handleInput.focus(); el.handleInput.select(); }
          return;
        }
        const taken = await handleTaken(handle);
        if (taken === true) {
          setMsg("That handle is taken. Try another.", true);
          el.handleInput.focus();
          el.handleInput.select();
          return;
        }
        const { data, error } = await sb.auth.signUp({
          email: el.emailInput.value.trim(),
          password: el.passwordInput.value,
          options: { data: Object.assign({ display_name: displayName, handle: handle }, letterChoice()) }
        });
        if (error) {
          // Backstop for the race between the check above and the insert:
          // two people can claim the same handle in the same instant, and
          // only profiles_handle_lower_idx settles it. handle_new_user
          // re-raises that as 'handle_taken'; GoTrue may also flatten it into
          // a generic "Database error saving new user", so both read as the
          // same thing rather than showing a raw database error to a person.
          const friendly = handleErrorMessage(error);
          setMsg(friendly || error.message, true);
          if (friendly && el.handleInput) { el.handleInput.focus(); el.handleInput.select(); }
          return;
        }
        if (data.session) {
          // Email confirmation is off: signUp() returned a live session already.
          closeSheet();
          await refreshAuthUI();
        } else {
          setMsg("Check your email to confirm your account, then sign in.", false);
        }
      } else if (mode === "reset") {
        // Always the same answer, whether or not the email has an account,
        // so the form can't be used to find out who's signed up.
        const { error } = await sb.auth.resetPasswordForEmail(el.emailInput.value.trim(), {
          redirectTo: location.origin + "/"
        });
        if (error && /rate|too many/i.test(error.message || "")) {
          setMsg("Too many tries. Wait a few minutes and try again.", true);
          return;
        }
        setMsg("If there\u2019s an account for that email, a reset link is on its way. Check your inbox (and spam).", false);
      } else if (mode === "newpass") {
        const pw = el.passwordInput.value;
        if (!pw || pw.length < 6) { setMsg("Use at least 6 characters.", true); return; }
        const { error } = await sb.auth.updateUser({ password: pw });
        // The reset link has already signed them in. Choosing the password
        // they already had isn't a failure -- nothing needed changing
        // (Sep 24 2026, Nick got Supabase's "should be different" error).
        if (error && /different from the old|same password|same_password/i.test((error.message || "") + " " + (error.code || ""))) {
          setMsg("That\u2019s already your password, so there\u2019s nothing to change. You\u2019re signed in.", false);
          await refreshAuthUI();
          setTimeout(closeSheet, 2200);
          return;
        }
        if (error) { setMsg(error.message, true); return; }
        setMsg("Password updated. You\u2019re signed in.", false);
        await refreshAuthUI();
        setTimeout(closeSheet, 1200);
      } else {
        const { error } = await sb.auth.signInWithPassword({
          email: el.emailInput.value.trim(),
          password: el.passwordInput.value
        });
        if (error) {
          setMsg(error.message, true);
          return;
        }
        closeSheet();
        await refreshAuthUI();
        // Signing in re-renders the feed for the account; start it from the
        // top rather than wherever the sheet caught the page (Sep 18 2026).
        try { window.scrollTo({ top: 0, behavior: "instant" }); } catch (_) { window.scrollTo(0, 0); }
      }
    } catch (err) {
      setMsg("Something went wrong. Try again.", true);
      console.error("[auth]", err);
    } finally {
      el.submitBtn.disabled = false;
    }
  }

  async function handleLogout() {
    el.menu.hidden = true;
    // el.menu above is #authMenu -- part of the retired, permanently-hidden
    // #authUserPill block. The dropdown actually on screen is #quickMenuList,
    // which nothing was closing, so it stayed open after signing out. Close it
    // the same way its own outside-click handler in index.html does, including
    // the aria state on its trigger.
    const qlist = document.getElementById("quickMenuList");
    const qbtn = document.getElementById("quickMenuBtn");
    if (qlist) qlist.hidden = true;
    if (qbtn) qbtn.setAttribute("aria-expanded", "false");
    await sb.auth.signOut();
    renderLoggedOut();
  }

  el.signInBtn.addEventListener("click", () => openSheet("signin"));
  el.close.addEventListener("click", closeSheet);
  el.overlay.addEventListener("click", (e) => { if (e.target === el.overlay) closeSheet(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeSheet(); });
  el.tabSignIn.addEventListener("click", () => setMode("signin"));
  el.tabSignUp.addEventListener("click", () => setMode("signup"));
  el.form.addEventListener("submit", handleSubmit);
  el.menuBtn.addEventListener("click", () => { el.menu.hidden = !el.menu.hidden; });
  el.logoutBtn.addEventListener("click", handleLogout);
  document.addEventListener("click", (e) => {
    if (!el.userPill.contains(e.target)) el.menu.hidden = true;
  });

  sb.auth.onAuthStateChange((_event, _session) => {
    if (_event === "USER_UPDATED" && savingHome) return;   // only the city changed; redrawing would shut the box being used
    homeFromAccount(_session);
    refreshAuthUI();
    // Arrived from a password-reset email: ask for the new password.
    if (_event === "PASSWORD_RECOVERY") setTimeout(() => openSheet("newpass"), 300);
    if (_event === "SIGNED_IN" || _event === "INITIAL_SESSION") { if (!confirmLanded(_session)) oauthLanded(_session); }
  });
  // ---- Google / Apple sign-in (Nov 6 2026) ----
  // Ask Supabase which providers are switched on and show only those
  // buttons. If the lookup fails, the sheet is just email, as before.
  const OAUTH_BACK = "ros_oauth_back";
  const oauthBtns = Array.prototype.slice.call(document.querySelectorAll("[data-oauth]"));
  // Dec 17 2026: the iPhone and Android apps sign in with the phone's own Apple /
  // Google sheet (the SocialLogin plugin) and hand the ID token to Supabase
  // (signInWithIdToken) -- same as Tomatoes. Google refuses sign-in inside an
  // app's web view, so the app never uses the redirect flow. On the website
  // the redirect flow needs each provider's web secret in Supabase; until
  // that is saved, WEB_OAUTH keeps the website's buttons off.
  // Dec 17 2026 (later): the website signs in the same way, without the
  // redirect: Google's own button (Google Identity Services) and Sign in with
  // Apple JS (popup, Services ID com.rainorshows.web) hand their ID token to
  // signInWithIdToken -- no provider secrets needed, and nothing shows the
  // supabase.co address (the Tomatoes "sign in on our own domain" approach).
  // If either library can't load, that button just stays hidden.
  const WEB_OAUTH = { google: true, apple: true };
  const APPLE_SERVICES_ID = "com.rainorshows.web";
  const NATIVE = (function () {
    try {
      const C = window.Capacitor;
      if (!C || typeof C.isNativePlatform !== "function" || !C.isNativePlatform()) return null;
      const P = C.Plugins && C.Plugins.SocialLogin;
      if (!P) return null;   // an older app build without the plugin: email only
      const os = typeof C.getPlatform === "function" ? C.getPlatform() : "";
      return { P, os };
    } catch (_) { return null; }
  })();
  const GOOGLE_WEB_CLIENT = "797704437771-an02bvn183nb6kpk8e7r7lmc7e82dp78.apps.googleusercontent.com";
  const GOOGLE_IOS_CLIENT = "797704437771-b0270vut91i1j0vvn3a96lpee4ebbcdu.apps.googleusercontent.com";
  function allowed(provider) {
    if (NATIVE) return provider === "google" || (provider === "apple" && NATIVE.os === "ios");
    return !!WEB_OAUTH[provider];
  }
  if (NATIVE) document.documentElement.classList.add("ros-native-login");
  function loadScript(src) {
    return new Promise((res, rej) => { const t = document.createElement("script"); t.src = src; t.async = true; t.onload = () => res(); t.onerror = () => rej(new Error("load " + src)); document.head.appendChild(t); });
  }
  const WEB = { gNonce: null, aNonce: null, gsi: false, apple: false };
  function webBack() {
    try { sessionStorage.setItem(OAUTH_BACK, JSON.stringify({ to: (typeof window.appHash === "function" ? window.appHash() : location.hash) || "#/", at: Date.now() })); } catch (_) {}
  }
  async function gsiArm() {
    const g = window.google && google.accounts && google.accounts.id;
    const raw = nonceRaw(); WEB.gNonce = raw;
    g.initialize({ client_id: GOOGLE_WEB_CLIENT, callback: gsiCallback, nonce: await sha256(raw), ux_mode: "popup", use_fedcm_for_button: true, itp_support: true, context: "signin" });
  }
  async function gsiInit(btn) {
    await loadScript("https://accounts.google.com/gsi/client");
    if (!(window.google && google.accounts && google.accounts.id)) throw new Error("no google.accounts.id");
    await gsiArm();
    let host = document.getElementById("authGsi");
    if (!host) { host = document.createElement("div"); host.id = "authGsi"; host.className = "auth-gsi"; btn.parentNode.insertBefore(host, btn); }
    const w = Math.max(200, Math.min(400, Math.round(btn.parentNode.getBoundingClientRect().width || 320)));
    google.accounts.id.renderButton(host, { type: "standard", theme: "outline", size: "large", shape: "rectangular", text: "continue_with", logo_alignment: "center", width: w });
    btn.hidden = true; host.hidden = false; WEB.gsi = true;
  }
  async function gsiCallback(resp) {
    const tok = resp && resp.credential;
    if (!tok) { setMsg("Google sign-in didn\u2019t come back. Try again, or use email.", true); return; }
    webBack();
    const { error } = await sb.auth.signInWithIdToken({ provider: "google", token: tok, nonce: WEB.gNonce });
    gsiArm().catch(() => {});
    if (error) { console.warn("[auth] google id token:", error.message); setMsg("Google sign-in didn\u2019t take. Try again, or use email.", true); }
  }
  async function appleArm() {
    // hashed before the tap, so the popup opens inside the tap (Safari blocks a popup after an await)
    const raw = nonceRaw(); WEB.aNonce = raw;
    AppleID.auth.init({ clientId: APPLE_SERVICES_ID, scope: "name email", redirectURI: location.origin + "/", usePopup: true, nonce: await sha256(raw), state: raw.slice(0, 16) });
  }
  async function appleInit(btn) {
    await loadScript("https://appleid.cdn-apple.com/appleauth/static/jsapi/appleid/1/en_US/appleid.auth.js");
    if (!(window.AppleID && AppleID.auth)) throw new Error("no AppleID.auth");
    await appleArm(); WEB.apple = true;
  }
  async function appleWebSignIn() {
    if (!WEB.apple) { setMsg("Apple sign-in isn\u2019t ready yet. Try again in a moment, or use email.", true); return; }
    let r = null;
    try { r = await AppleID.auth.signIn(); }
    catch (e) {
      const why = (e && (e.error || e.message)) || "";
      if (!/popup_closed_by_user|user_cancelled_authorize/.test(why)) { console.warn("[auth] apple popup:", why); setMsg("Apple sign-in didn\u2019t work. Try again, or use email.", true); }
      appleArm().catch(() => {});
      return;
    }
    const nonce = WEB.aNonce; appleArm().catch(() => {});
    const tok = r && r.authorization && r.authorization.id_token;
    if (!tok) { setMsg("Apple sign-in didn\u2019t come back. Try again, or use email.", true); return; }
    webBack();
    const { error } = await sb.auth.signInWithIdToken({ provider: "apple", token: tok, nonce });
    if (error) { console.warn("[auth] apple id token:", error.message); setMsg("Apple sign-in didn\u2019t take. Try again, or use email.", true); return; }
    try { const n = r.user && r.user.name; const full = n ? [n.firstName, n.lastName].filter(Boolean).join(" ") : ""; if (full) await sb.auth.updateUser({ data: { full_name: full } }); } catch (_) {}
  }
  fetch(SUPABASE_URL + "/auth/v1/settings", { headers: { apikey: SUPABASE_ANON_KEY } })
    .then((r) => (r.ok ? r.json() : null))
    .then((s) => {
      const ext = (s && s.external) || {};
      oauthBtns.forEach((b) => { const p = b.getAttribute("data-oauth"); b.hidden = !(ext[p] && allowed(p)); });
      if (!NATIVE && window.crypto && crypto.subtle) {
        oauthBtns.forEach((b) => {
          if (b.hidden) return;
          const p = b.getAttribute("data-oauth");
          // the button stays hidden until its library is ready, so it never leads nowhere
          b.hidden = true;
          (p === "google" ? gsiInit(b) : appleInit(b).then(() => { b.hidden = false; }))
            .catch((e) => { console.warn("[auth] " + p + " button unavailable:", e && e.message); })
            .then(() => {
              oauthOn = oauthBtns.some((x) => !x.hidden) || WEB.gsi;
              const box = document.getElementById("authOAuth");
              if (box) box.hidden = !oauthOn || mode === "reset" || mode === "newpass";
            });
        });
      }
      oauthOn = oauthBtns.some((b) => !b.hidden);
      const box = document.getElementById("authOAuth");
      if (box) box.hidden = !oauthOn || mode === "reset" || mode === "newpass";
    })
    .catch(() => {});
  let nativeReady = null;
  function nativeInit() {
    if (!nativeReady) {
      const cfg = { google: { webClientId: GOOGLE_WEB_CLIENT, iOSClientId: GOOGLE_IOS_CLIENT, iOSServerClientId: GOOGLE_WEB_CLIENT, mode: "online" } };
      if (NATIVE.os === "ios") cfg.apple = { clientId: "com.rainorshows.app" };
      nativeReady = NATIVE.P.initialize(cfg).catch((e) => { nativeReady = null; throw e; });
    }
    return nativeReady;
  }
  function nonceRaw() { const a = new Uint8Array(24); crypto.getRandomValues(a); return Array.from(a, (x) => x.toString(16).padStart(2, "0")).join(""); }
  async function sha256(t) { const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t)); return Array.from(new Uint8Array(d), (x) => x.toString(16).padStart(2, "0")).join(""); }
  async function nativeSignIn(provider) {
    const name = provider === "apple" ? "Apple" : "Google";
    oauthBtns.forEach((x) => { x.disabled = true; });
    setMsg("Opening " + name + "\u2026");
    try {
      await nativeInit();
      const raw = nonceRaw(), hashed = await sha256(raw);
      const r = await NATIVE.P.login({ provider, options: provider === "apple" ? { scopes: ["name", "email"], nonce: hashed } : { nonce: hashed } });
      const res = (r && r.result) || {};
      if (!res.idToken) { setMsg(name + " sign-in didn\u2019t come back. Try again, or use email.", true); return; }
      const { error } = await sb.auth.signInWithIdToken({ provider, token: res.idToken, nonce: raw });
      if (error) { console.warn("[auth] " + provider + " id token:", error.message); setMsg(name + " sign-in didn\u2019t take. Try again, or use email.", true); return; }
      if (provider === "apple") {
        try { const pr = res.profile || {}; const full = [pr.givenName, pr.familyName].filter(Boolean).join(" "); if (full) await sb.auth.updateUser({ data: { full_name: full } }); } catch (_) {}
      }
      setMsg("");
    } catch (e) {
      const why = String((e && (e.message || e.code)) || e || "");
      if (/cancel/i.test(why)) { setMsg(""); return; }
      console.warn("[auth] native " + provider + ":", why);
      setMsg(name + " sign-in didn\u2019t work. Try again, or use email.", true);
    } finally {
      oauthBtns.forEach((x) => { x.disabled = false; });
    }
  }
  oauthBtns.forEach((b) => b.addEventListener("click", async () => {
    if (!NATIVE && b.getAttribute("data-oauth") === "apple") { await appleWebSignIn(); return; }
    if (NATIVE) {
      try { sessionStorage.setItem(OAUTH_BACK, JSON.stringify({ to: (typeof window.appHash === "function" ? window.appHash() : location.hash) || "#/", at: Date.now() })); } catch (_) {}
      await nativeSignIn(b.getAttribute("data-oauth"));
      return;
    }
    // Come back to the page you were on. The return trip lands on "/" (the
    // address Supabase already allows) with the sign-in in the #, which the
    // router would read as the home feed -- so the page is remembered here
    // and reopened once the sign-in lands.
    try {
      const back = typeof window.appHash === "function" ? window.appHash() : location.hash;
      sessionStorage.setItem(OAUTH_BACK, JSON.stringify({ to: back || "#/", at: Date.now() }));
    } catch (_) {}
    oauthBtns.forEach((x) => { x.disabled = true; });
    setMsg("Opening " + (b.getAttribute("data-oauth") === "apple" ? "Apple" : "Google") + "\u2026");
    const { error } = await sb.auth.signInWithOAuth({
      provider: b.getAttribute("data-oauth"),
      options: { redirectTo: location.origin + "/" }
    });
    if (error) {
      oauthBtns.forEach((x) => { x.disabled = false; });
      setMsg("Couldn\u2019t start that sign-in. Try again, or use email.", true);
      console.warn("[auth] oauth:", error.message);
    }
  }));
  // The link in the confirmation email always opens rainorshows.com, which is Portland: take the new member on to the
  // city they joined from (Jan 1 2027).
  function confirmLanded(session) {
    if (!FROM_CONFIRM || !session || !session.user || typeof CITIES === "undefined") return false;
    const c = (session.user.user_metadata || {}).city;
    if (!CITIES[c] || c === currentCity()) return false;
    if (document.documentElement.classList.contains("ros-app")) setHomeCity(c);
    location.replace((document.documentElement.classList.contains("ros-app") ? "" : CITIES[c].base) + "/");
    return true;
  }
  function oauthLanded(session) {
    // Only acts with a session in hand, so an early signed-out event can't
    // use up the note; a note older than 15 minutes (sign-in abandoned) is
    // dropped.
    if (!session) return;
    let back = null;
    try {
      const raw = sessionStorage.getItem(OAUTH_BACK);
      if (raw !== null) {
        sessionStorage.removeItem(OAUTH_BACK);
        const note = JSON.parse(raw);
        if (note && Date.now() - note.at < 15 * 60 * 1000) back = String(note.to || "");
      }
    } catch (_) {}
    if (back === null) return;
    closeSheet();
    if (back && back !== "#/" && back !== "#") location.hash = back;
    // First time through, the name and @handle came from Google/Apple: open
    // the account menu so they can fix the name and pick a handle (the
    // one-time rename is offered there).
    setTimeout(async () => {
      const info = await fetchMyHandle();
      const qlist = document.getElementById("quickMenuList");
      const qbtn = document.getElementById("quickMenuBtn");
      if (info && info.rename_available && qlist && qlist.hidden && qbtn) qbtn.click();
    }, 900);
  }

  const forgotBtn = document.getElementById("authForgot");
  if (forgotBtn) forgotBtn.addEventListener("click", () => {
    const email = el.emailInput.value;
    setMode("reset");
    el.emailInput.value = email;
    el.emailInput.focus();
  });
  const backBtn = document.getElementById("authBackToSignIn");
  if (backBtn) backBtn.addEventListener("click", () => setMode("signin"));

  refreshAuthUI();
})();
