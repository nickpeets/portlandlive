/*
 * artist-resolver.js  —  PortlandLive artist sampler (STANDALONE PROTOTYPE)
 *
 * LIVE: index.html loads this for every Listen button (sampleFor(title, venue)).
 * Pure, dependency-free, browser + Node compatible. Regression cases in
 * artist-cases.json (node sampler/test_artists.js); nightly audit in
 * artist-audit.js (printed by the build).
 * Static-Pages-safe: no network calls here, no secrets, no API tokens.
 *
 * deriveArtist(title) -> { artist, isArtist, confidence, mediaType, reason }
 *   artist     : derived headliner name (or null)
 *   isArtist   : false => Tier 3 (non-artist event: trivia/karaoke/open mic/etc.)
 *   confidence : 'clean' => safe for a music embed (Tier 1); 'noisy' => search links (Tier 2)
 *   mediaType  : 'music' | 'spoken' (comedians/talks -> 'spoken' => never auto music-embed)
 *
 * sampleFor(title) -> resolution object the UI consumes. <<< FUTURE INTEGRATION POINT >>>
 *   index.html could later import this file and call sampleFor(row.title) to open a
 *   modal / new tab. DO NOT call from the live site yet.
 */

// Whole-title / dominant markers that mean NOT an artist booking (Tier 3).
var NON_ARTIST = [
  'trivia','quiz night','karaoke','open mic','open jam','bingo','music bingo',
  'comedy show','comedy night','stand-up','standup','drag brunch','drag show',
  'dj night','silent disco','line dancing','salsa night','speed dating',
  'paint night','game night','book club','story slam',
  // Sep 22 2026 audit: nights with no act to play.
  'art opening','art exhibition','birthday bash','hall of fame','induction ceremony',
  'variety show','burlesque','student band'
];
// Generic recurring "social" labels. BUGFIX (a): only reject when the generic term
// IS essentially the whole derived name, not when it is a substring of a real band
// name (e.g. "...Fantastic Happy Hour Band" must NOT be rejected).
var GENERIC = [
  'wednesday social','night social','happy hour','jam session','social club',
  'dance party','live music & dancing','live music and dancing','live music'
];
// Spoken-word / non-music acts: still derive a name (good for search) but never
// auto music-embed. BUGFIX (b).
var SPOKEN = [
  'in conversation',' live in portland',' comedy',' stand up',' standup',
  ' a conversation',' speaks',' book tour',' lecture',' podcast',' storytelling'
];

// Trailing-noise patterns that make a derived name "noisy" (Tier 2, not Tier 1).
var NOISE = /[:!]|\bhosted by\b|\bvariety show\b|\bvs\b|\bpresents?\b|\banniversary\b|\bspectacle\b|\bchampionships?\b|\bplay(s)?\b/i;

// ---- Series labels (Sep 21 2026, Nick: "Music Mondays W/ Richard Gans" sent
// YouTube to "Music Mondays"). A venue's recurring night often leads the title
// ("Whiskey Wednesday with ...", "Live Music: ...", "PJCE Happy Hour Jazz w/
// ..."). When the part before a separator is such a label, the act is the part
// after it; when the label trails ("... - Jazz Titan Thursdays"), the act is
// the part before.
var DAYS = '(?:mon|tues?|wednes|thurs?|fri|satur|sun)days?';
var LABEL = new RegExp('\\b' + DAYS + '\\b|\\bni(?:ght|te)s?\\s*[!.]*$|\\bnight (?:special|social)\\b|\\w*fest\\b|\\bresidency\\b|\\blive music\\b|\\blive from\\b|' +
  '\\bhappy[- ]hour\\b|\\bsuperjam\\b|\\bvaudeville\\b|\\bsounds of\\b|\\bseries\\b|\\bshowcase\\b|\\bpresents?\\b|' +
  '\\bspecial\\b|\\bsocial\\b|\\bparty\\s*[!.]*$|\\bglobal rhythms\\b|\\bbenefit\\b|\\banniversary\\b|\\bfundraiser\\b|\\bbrunch\\b|\\bjam session\\b|\\bopen stage\\b|\\bfest(ival)?\\b|' +
  '^live\\s+(?:music|bluegrass|jazz|blues|country|folk|band|dj)\\b|^djs?$', 'i');
function isLabel(s){
  s = (s || '').trim();
  if (!s) return false;
  // "WEDNESDAY 13" is a band: a weekday followed by a number is a name.
  if (new RegExp('^' + DAYS + '\\s+\\d', 'i').test(s)) return false;
  return LABEL.test(s);
}
// Whole-title nights with no act at all.
var WHOLE_NIGHT = new RegExp('^(?:' + DAYS + '\\s+\\S+|\\S+\\s+' + DAYS + ')$', 'i');
var NIGHT_END = /\b(night|party|social|scaries|brewfest|oktoberfest|festival|fest)\s*[!.]*$/i;
// Bill separators: headliner is the FIRST act before any of these.
var BILL_SPLIT = /\s+(?:with|feat\.?|featuring|ft\.?|and\s+(?:special\s+)?guests?)\s+|\s+w\/\s*|\s*(?:\/\/?|\+|&|,|•|\u00b7|\||\s\*\s)\s*/i;
// Series separators: the first of these splits "label: act" or "act - label".
var SERIES_SPLIT = /\s*:\s+|\s+\|\s+|\s+\/\s+|\s+hosted by\s+|\s+[-\u2013\u2014]+\s+|\s+presented by\s+|\s+presents?\b\s*[-\u2013\u2014:]*\s*|\s+(?:with|featuring|feat\.?)\s+|\s+w\/\s*/i;
// Tails that are about the night, not the act.
var TAILS = [
  /\s+(?:and|&)\s+(?:dance\s+)?lessons\b.*$/i,
  /[’']s\s+(?:\w+\s+){0,2}jam\b.*$/i,                          // "Kevin Selfe's Blues Jam"
  /\s+(?:vocal\s+)?(?:jazz|blues|bluegrass|old[- ]time|funk|soul)?\s*jam\b.*$/i,  // "Ron Steen Vocal Jazz Jam"
  /\s+listening party\b.*$/i,
  /\s+record release\b.*$/i, /\s+album release\b.*$/i,
  // A role on the bill isn't part of the name (Dec 11 2026, Nick: "Nick
  // Peets opening" -- "it's just Nick Peets").
  /\s+(?:is\s+)?(?:opening|opener|opens|to open|supporting|support set|headlining|headliner)\b(?!\s+(?:night|day|weekend|reception|party|celebration|kickoff))(?!-).*$/i,
  /\s+(?:ep|lp|cd|single|vinyl|tape|cassette)\s+release\b.*$/i,
  /\s+happy[- ]hour\b.*$/i, /\s+residency\b.*$/i,
  /\s+[-\u2013\u2014]\s*showcase\b.*$/i,
  /[’']s$/i,                                                    // "JOHN SCOFIELD'S"
  /\s+on vocals\b.*$/i,
  /\s*[-\u2013]\s*live music\b.*$/i,                         // "Mango Twist- Live Music & Dancing!"
  /\s*-\s*performing\b.*$/i, /\s+performs?\b.*$/i,
  /\s+live$/i,                                                 // "Tree Frogs Live (at Tomorrow's Verse)"
  /\s+plays\s+\S.*$/i,                                        // "The Blasting Company plays Over The Garden Wall"
  /\s+brings?\s+\S.*$/i,                                      // "... bring No Requests!"
  /\s+(?:halloween|holiday|christmas|new year[’']?s(?: eve)?)\s+(?:concert|show|party|bash)\b.*$/i
];
// What's left after a series label that still isn't an act.
var NOT_ACT = /^(?:cigars?|dominos?|music|dancing|food|drinks|games|djs?|friends|special guests?|guests?|tba|tbd|and more|lessons?|karaoke)$/i;

function stripPromo(s, keepSupports){
  // A parenthetical with more act-text after it ends the first act (Sep 22
  // 2026: "Constant Debauchery (Depeche Mode tribute) Kiss Me Kiss Me Kiss").
  s = s.replace(/^([^(]*\w[^(]*?)\s+\([^)]*\)\s+(?=[A-Za-z]).*$/, '$1');
  s = s.replace(/\([^)]*\)/g, ' ').replace(/\[[^\]]*\]/g, ' ');
  s = s.replace(/["\u201c\u201d][^"\u201c\u201d]*["\u201c\u201d]/g, ' ');       // quoted show titles
  s = s.replace(/\s+[-\u2013\u2014]\s*(?:ages\s+)?(?:all ages|21\+|18\+)(?:\s+event)?\s*$/i, ' ');
  s = s.replace(/^\s*moved to [^:]+:\s*/i, ' ');
  s = s.replace(/^\s*(?:portland|pdx)[- ]based\s+/i, ' ');
  s = s.replace(/^\s*(?:canceled|cancelled|postponed|sold out|moved)\s*[:!\-\u2013]+\s*/i, ' ');
  s = s.replace(/\bdoors\s+\d{1,2}(?::\d\d)?\s*[ap]m\b/ig, ' ');
  // ...and stops at the supports: "Mod Sun: Don't Be A Poet Tour (w/ Public
  // Works)" kept only Mod Sun (Dec 14 2026 eval: 40+ bills lost their openers).
  // (billActs only; deriveArtist still drops the whole tail.)
  s = s.replace(keepSupports ? /[-\u2013:]\s*[^-\u2013:]*\b(tour|all ages|seated show|phase\s*\d+|record release|album release|matinee)\b(?:(?!\s(?:w\/|with|feat[.:]?|featuring|ft[.:]?|plus)\s).)*/i
                             : /[-\u2013:]\s*[^-\u2013:]*\b(tour|all ages|seated show|phase\s*\d+|record release|album release|matinee)\b.*$/i, ' ');
  s = s.replace(/\b(tour|all ages|21\+|18\+|free|sold out|early show|late show)\b\!*/ig, ' ');
  return s;
}
function cleanup(s){
  return s.replace(/\s{2,}/g,' ').replace(/^[\s\-\u2013\u2014:,&\/!]+|[\s\-\u2013\u2014:,&\/!]+$/g,'').trim();
}
function stripVenue(s, venue){
  if (!venue) return s;
  var v = venue.replace(/^the\s+/i, '').replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return s.replace(new RegExp('\\s+at\\s+(?:the\\s+)?' + v + '\\b', 'i'), '');
}
function stripTails(s){
  var prev;
  do {
    prev = s;
    for (var i = 0; i < TAILS.length; i++) {
      var cut = s.replace(TAILS[i], '');
      // "Mama Sam & the Jam", "Buffalo Traffic Jam": the Jam is the band, not a jam night (Dec 30 2026, Nick).
      if (cut !== s && /^\s*jam\b/i.test(s.slice(cut.length)) && /(?:(?:&|\band)\s+the|\btraffic)\s*$/i.test(cut)) continue;
      s = cut;
    }
    s = cleanup(s);
  } while (s !== prev);
  return s;
}
function none(reason){ return {artist:null,isArtist:false,confidence:null,mediaType:null,reason:reason}; }

function deriveArtist(rawTitle, venue){
  var title = (rawTitle||'').toString();
  var low = title.toLowerCase();
  for (var i=0;i<NON_ARTIST.length;i++){
    if (low.indexOf(NON_ARTIST[i])>=0) return none('non-artist:'+NON_ARTIST[i]);
  }
  if (/dance party|oktoberfest|brewfest/i.test(title)) return none('non-artist:party');
  var work = cleanup(stripVenue(stripPromo(title), venue));
  // Series label on one side of the first series separator.
  var m = SERIES_SPLIT.exec(work);
  if (m) {
    var left = cleanup(work.slice(0, m.index)), right = cleanup(work.slice(m.index + m[0].length));
    var byBill = /^\s+(?:w\/|with|featuring|feat\.?)\s+$/i.test(m[0]);
    if (isLabel(left) && right) work = right;
    else if (isLabel(right) && left) work = left;
    // "Artist - Tour Name", "Artist: Show Title": the act leads.
    else if (!byBill && left) work = left;
  } else if (WHOLE_NIGHT.test(work) || (NIGHT_END.test(work) && !/listening party/i.test(work) && !BILL_SPLIT.test(work) && work.split(/\s+/).length <= 5)) {
    return none('series-only');
  }
  var hadBill = BILL_SPLIT.test(work);
  var head = cleanup(work.split(BILL_SPLIT)[0]).replace(/^the music of\s+/i,'').trim();
  // Two or more "and"s is a bill, not a band name ("Jackstraw and The Last
  // Wild Buffalo and Mark Tegio"); one "and" can be a band ("Jackson Warner
  // and the Damn Well Please"), so it stays. A lowercase " x " joins two DJs.
  head = cleanup(head.split(/\s+x\s+/)[0]);
  head = stripTails(head);
  if ((head.match(/\s+and\s+/gi) || []).length >= 2) head = stripTails(cleanup(head.split(/\s+and\s+/i)[0]));
  if (!head || head.length < 2) return none('empty-after-clean');
  var letters = (head.match(/[a-z]/ig)||[]).length;
  if (letters < 2) return none('no-letters');
  var headLow = head.toLowerCase();
  if (NOT_ACT.test(head)) return none('placeholder');
  if (!hadBill && NIGHT_END.test(head) && !/listening party/i.test(head) && head.split(/\s+/).length <= 5 && isLabel(head)) return none('series-only');
  for (var g=0; g<GENERIC.length; g++){
    if (headLow === GENERIC[g]) return none('generic-exact:'+GENERIC[g]);
  }
  if (isLabel(head) && WHOLE_NIGHT.test(head)) return none('series-only');
  var mediaType = 'music';
  for (var sp=0; sp<SPOKEN.length; sp++){
    if (low.indexOf(SPOKEN[sp].trim())>=0){ mediaType='spoken'; break; }
  }
  var confidence = (mediaType==='music' && !NOISE.test(head) && head.length<=40) ? 'clean' : 'noisy';
  return {artist:head, isArtist:true, confidence:confidence, mediaType:mediaType, reason:'derived'};
}

function buildLinks(artist){
  var q = encodeURIComponent(artist||'');
  return {
    youtube: 'https://www.youtube.com/results?search_query='+q,
    spotify: 'https://open.spotify.com/search/'+q,
    apple:   'https://music.apple.com/search?term='+q
  };
}
// YouTube no-auth embed: an embedded search-results playlist. Static-safe, no API key.
function youtubeEmbedUrl(artist){
  return 'https://www.youtube.com/embed?listType=search&list='+encodeURIComponent(artist||'');
}

// <<< FUTURE INTEGRATION POINT (do not call from live site yet) >>>
function sampleFor(title, venue){
  var d = deriveArtist(title, venue);
  if (!d.isArtist)
    return {title:title, tier:3, artist:null, mediaType:null, reason:d.reason, embed:null, links:null};
  var links = buildLinks(d.artist);
  if (d.confidence==='clean')
    return {title:title, tier:1, artist:d.artist, mediaType:d.mediaType, reason:d.reason,
            embed:{type:'youtube', url:youtubeEmbedUrl(d.artist)}, links:links};
  return {title:title, tier:2, artist:d.artist, mediaType:d.mediaType, reason:d.reason, embed:null, links:links};
}

// ---- Band pages (Dec 11 2026, Nick: "YES build it") ----------------------
// billActs(title, venue) -> every act on the bill, headliner first, in the
// title's own words. Unlike deriveArtist it does NOT split on "&" or a bare
// "and" ("Heather Christie & The Starlettes", "Rob & Victor" are one act);
// it splits on + , w/ with feat. | // and a spaced " / ".
var ACT_SPLIT = /\s+(?:with|feat[.:]?|featuring:?|ft[.:]?|plus|b2b|followed by|accompanied by|backed by|and\s+(?:special\s+)?guests?)\s+|\s+w\/\s*|\s*,\s+and\s+(?!(?:the|his|her|their|more|friends?|others|many|special|guests?)\b)|\s*(?:\/\/|\+|,|;|•|·|\||\s\*\s)\s*|\s+\/\s+/i;   // ", and Male Biter": the last act of a list
// Words that make a name an event, a series or a production, not a band
// (Dec 11 2026, Nick: "we only want bands"). Whole words, case-insensitive.
// Dec 14 2026 (eval_kinds.py, both cities): student showcases, film and game
// "in concert" nights, a symphony's programme, festival weekenders.
var NOT_BAND = new RegExp('\\b(?:' + [
  'comedy','comedian','improv(?:ised|ise)?','stand[- ]?up','roast','cabaret','burlesque','drag','revue','variety',
  'musical','parody','mystery','theat(?:er|re) history','history','lecture','reading','podcast','webcast','screening','film',
  'dueling','piano show','karaoke','trivia','bingo','quiz','cribbage','game night','match','lessons?','class','workshop',
  'sing[- ]?along','singalong','sharing circle','circle','open mic','open jam','jam session','recital','carols? sing',
  'party','parties','night','nite(?=\\s*$)','nights','flashback','dance (?:party|night|society|class|lessons?)','square dance','line dancing',
  'brunch','happy hour','pints?','brews?','wine','tasting','market','fair','festival','fest','benefit','fundraiser','gala',
  'busking','zoonights','ghost tour','tour of','webcast','watch party','listening party','affair','social',
  'drum (?:&|and) bass','dnb','championships?','commentary','songwriters','small batch','touring band','caller','breakfast','lunch','dinner','santa','signing','in-store','covers only','art trail','trail','carols',
  'school of rock','in concert','concert(?!\\s+band)','conversations?','battle of the bands','symphony no','weekender','solstice'
].join('|') + ')\\b', 'i');
// A clipped fragment of a title, not a name: "the Next Generation", "their Six Pack".
var FRAGMENT = /^(?:the\s+[a-z]|(?:their|his|her|our|a|an|and|or|of|on|in|at|to|for|amazing|special|very)\s)/;
function isBandName(n){
  if (!n) return false;
  if (/[$@#~]/.test(n)) return false;
  if (FRAGMENT.test(n)) return false;                // lowercase start only (no /i)
  if (NOT_BAND.test(n.replace(/(?:happy hour|party) band\s*$/i, 'band'))) return false;   // "Taska Party Band"
  if (/^(?:live|music|songs?|tunes?)\b/i.test(n)) return false;
  return true;
}
// A night's name, not an act ("An Evening with ...", "UGLY SWEATER SHOW! with").
var NOT_BILLED = /^(?:[A-Z]{3,5} \d+(?:st|nd|rd|th) birthday|an? (?:[\w-]+ )?(?:evening|night|afternoon)|nye|new year.?s(?: eve)?|.*\b(?:show|party|bash|celebration|dancing|eve|match|benefit|fundraiser|reunion|showcase|night|holidays?)s?|.*\b(?:eve|masquerade|gras|annual|holiday|charity|winter|prom|valentine['\u2019]?s(?: day)?)\s+ball)\s*[!.]*$/i;
// ---- Dec 14 2026 (Seattle + Portland eval, eval_kinds.py) -----------------
// Names with a comma, "&", "+" or "and" in them that are ONE act. Matched
// case-insensitively and protected before the bill is split.
var KNOWN_ACTS = [
  'Earth, Wind & Fire', 'Earth Wind & Fire', 'Crosby, Stills, Nash & Young', 'Crosby, Stills & Nash', 'Emerson, Lake & Palmer',
  'Blood, Sweat & Tears', 'Peter, Paul and Mary', 'Peter, Paul & Mary', 'Clap Your Hands, Say Yeah', 'Clap Your Hands Say Yeah',
  'Tyler, the Creator', 'Florence + the Machine', 'Florence and the Machine', 'Dan + Shay', 'Simon & Garfunkel', 'Hall & Oates',
  'Daryl Hall & John Oates', 'Medeski, Martin & Wood', 'Medeski Martin & Wood', 'Ben & Jerry\'s', 'Brooks & Dunn', 'Big & Rich',
  'Above & Beyond', 'Iron & Wine', 'Mumford & Sons', 'Belle & Sebastian', 'Chase & Status', 'Sly & Robbie', 'Delaney & Bonnie',
  'Booker T. & the M.G.\'s', 'Sergio Mendes & Brasil \'66', 'Rodrigo y Gabriela', 'Of Monsters and Men', 'Run, River North',
  'Me, Myself & I', 'Stop, Look & Listen'
];
var KNOWN_RE = new RegExp('(?:^|\\b)(' + KNOWN_ACTS.map(function(n){ return n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')(?=$|[^\\w])', 'ig');
function protectKnown(s){
  return s.replace(KNOWN_RE, function(m){ return m.replace(/,/g, '\u0001').replace(/&/g, '\u0002').replace(/\+/g, '\u0003').replace(/\band\b/gi, function(a){ return a[0] === 'A' ? '\u0005' : '\u0004'; }); });
}
function restoreKnown(s){
  return s.replace(/\u0001/g, ',').replace(/\u0002/g, '&').replace(/\u0003/g, '+').replace(/\u0004/g, 'and').replace(/\u0005/g, 'And');
}
// A venue, booker or promoter "presents" the act; an act can also present its
// own show ("Liquid Stranger Presents: Electric Helix"), so only these go.
var PROMOTER = /\b(?:presents?|productions?|booking|entertainment|events|promotions?|concerts|live nation|insomniac|stg|aeg|lounge|tavern|club|hall|theat(?:er|re)|ballroom|saloon|records|tapes|radio|kexp|school of rock|ceremony|el corazon|tractor|neumos|crocodile|showbox|monqui|pdx jazz)\b/i;
function isPromoter(l, venue){
  if (PROMOTER.test(l)) return true;
  var v = (venue || '').toLowerCase().replace(/^the\s+/, ''), x = l.toLowerCase().replace(/^the\s+/, '');
  return !!v && (v === x || v.split(/\s+/)[0] === x);
}
// The event the bill sits under, not an act ("CASCADIA WINTER SOLSTICE
// WEEKENDER Ft ...", "Tractor Square Dance! ...", "10th Annual Valentine's Day Ball: ...").
var EVENT_HEAD = /\b(?:square dance|weekend(?:er)?|solstice|showcase|festival|fest|annual|ball|party|celebration|benefit|extravaganza|takeover)\b/i;
var BILL_TAILS = [
  /\s+(?:nye|new year[’']?s eve)(?:\s+20\d\d)?$/i,
  /\s+(?:world|north american?|u\.?s\.?a?|european|international|farewell|reunion|headline|arena|anniversary|winter|spring|summer|fall)\s+tour\b.*$/i,
  /\s+20[2-3]\d$/,                                             // "WONHO 2027" (never "Death From Above 1979")
  /\s+seattle(?:,?\s+wa)?!?$/i,                               // "LEVEL UP WAMU THEATER SEATTLE" (not "Bossa PDX")
  /\s+-\s+[A-Z][a-z]+(?:,\s*(?:WA|OR))?$/,                     // "Pat Barrett - Everett, WA"
  /\s+returns?\s+to\b.*$/i, /\s+save the date\b.*$/i,                                    // "Bonnie Prince Billy Returns to the Tractor"
  /(?:^|\s+)AT\s+(?:THE\s+)?[A-Z][\w'’.-]*(?:\s+[A-Z][\w'’.-]*)*$/,  // "Dan and Peggy Reeder AT Neumos" (capital AT only)
  /\s+(?:&|and)\s+(?:his\s+|her\s+)?band$/i,               // "Richard Thompson & Band"
  /[\u2019']s\s+(?:album|ep|record)\s+(?:pre-?)?release\b.*$/i,     // "HARDY'S ALBUM PRE-RELEASE"
  /\s+en concierto\b.*$/i,
  /\s+play\s+(?:the\s+)?(?:music|songs|album)\b.*$/i, /\s+play\s+[A-Z0-9].*$/
];
function billTails(p, venue){
  var prev;
  do {
    prev = p;
    for (var i = 0; i < BILL_TAILS.length; i++) p = cleanup(p.replace(BILL_TAILS[i], ''));
    if (venue) {
      var v = venue.replace(/^the\s+/i, '').replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      p = cleanup(p.replace(new RegExp('\\s+(?:the\\s+)?' + v + '\\s*$', 'i'), ''));
    }
  } while (p !== prev);
  return p;
}
// One "&" / "and" between two names (Dec 14 2026). Never before "the / his /
// her / their / friends" ("Heather Christie & The Starlettes"), and never
// between two two-word names: a duo or a leader and a sideman is one act on
// Portland's band pages ("Mary Flower and Leon Cotter", "Steve Wilkinson &
// Grant Cumpston" -- Nick's own edits are keyed on the joined name; "Rob &
// Victor", "Nat & Alex Wolff", "Angus and Julia Stone"). It splits when both
// sides are two words or more and one is three or more: "Def Leppard and Goo
// Goo Dolls", "That Handsome Devil & Moon Walker", "Linda Lee Michelet & John
// Gilmore". Ticketmaster's own act list (actsV) covers the rest.
var PERSON = /^(?:[A-Z][a-z\u00c0-\u024f'\u2019-]+|[A-Z]\.)(?:\s+(?:[A-Z][a-z\u00c0-\u024f'\u2019-]+|[A-Z]\.)){1,2}$/;
var BAND_WORD = /\b(?:band|co\.?|center|club|society|brothers|sisters|boys|girls|dolls|kids|collective|project|crew|machine|orchestra|ensemble|quartet|trio|quintet|all-stars|stars|polish|union|trading|company|family)\b/i;
function ampSplit(p, support){
  if (NOT_BILLED.test(p) || NOT_BAND.test(p)) return [p];        // "NW Women Rhythm & Blues Tribute Show"
  var base = billTails(stripTails(p), '');
  var m = /\s+(&|and)\s+/i.exec(base);
  if (!m) return [p];
  p = base;
  var l = cleanup(p.slice(0, m.index)), r = cleanup(p.slice(m.index + m[0].length));
  if (!l || !r) return [p];
  if (/^(?:the|his|her|their|a|an|friends|family|guests?|special|co\.?|company|sons|daughters|orchestra|band|crew|gang|more)\b/i.test(r)) return [p];
  // Two people's names: a duo, or a leader and a sideman (Nick's edits).
  if (PERSON.test(l) && PERSON.test(r.replace(/\s+(?:&|and)\s+friends$/i, '')) && !BAND_WORD.test(l + ' ' + r)) return [p];
  var r2 = r.replace(/\s+(?:&|and)\s+friends$/i, '');
  var lw = stripTails(l).split(/\s+/).length, rw = stripTails(r2).split(/\s+/).length;   // "... Leon Cotter CD Release" is two words
  var ok = lw >= 2 && rw >= 2 && Math.max(lw, rw) >= 3;
  return ok ? [l].concat(ampSplit(r, support)) : [p];
}
// ---- Dec 29 2026 (daily sorting check, sort_check.py; Nick: "refining and verifying band names") ----
// Real acts whose name holds a word the rules read as a kind of night ("Holiday", "Night", "Tuesday", "Eve").
// Each was checked before it was added. Matched as whole names, kept as written on the bill.
var VERIFIED_ACTS = [
  'Vlad Holiday', 'Tuesday String Band', 'Earth to Eve', 'Night Talks', 'Variety Jones', 'Musical Malpractice', 'Pierre & the Night Cats',
  'Bonzai and the Blues in the Night', 'Angus & Julia Stone', 'The Violet Crown Affair', 'DJ Hot Moon Vinyl', 'Cool Style Golf', 'The Brew',
  'Trabants', 'Six Sundays', "Mr. Vale's Math Class", 'Mr. Vale\u2019s Math Class', 'Carrie Clark and the Lonesome Lovers',
  'The Saloon Ensemble', 'Kris Deelane and The Hurt',
  'Eric Blu & The Soul Revue', "Come On, Let's Go!", 'Come On, Let\u2019s Go!',
  'Lydia Lunch', 'OC34N', 'SoRIAH', 'Patrick Stilwell', 'Big White Cloud', 'True Friend', 'Constant Lovers', 'Martyr Party', 'Taken by the Sky',
  // Jan 2 2027
  'Three Dog Night', 'Our Last Night', 'The Bright Light Social Hour', 'The Mystery Lights', '$NOT', 'Marilyn Maye', 'Song Dongye', 'Club Nouveau',
  'Deborah Stafford & The Night Stalkers', 'The Traveling Wilburys Revue', 'The West Coast Blues Revue', 'The Burbank Police Department',
  "Andrew & Courtney's Mystery Box", 'Andrew & Courtney\u2019s Mystery Box', 'Knyght Ryder', 'Alfie Jukes', 'Gilles Vonsattel', 'Amps for Christ'
];
var VERIFIED_RE = new RegExp('(^|[^\\w])(' + VERIFIED_ACTS.map(function(n){ return n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')(?=$|[^\\w])', 'ig');
// The parts of a title that say something about the night, not who plays.
var WEEKDAY_HEAD = /^(?:mon|tues|wednes|thurs|fri|satur|sun)day(?:\s+ni(?:ght|te))?\s*(?:[:\u2013]|\s-)\s+(?=\S)/i;
function plainBill(t, venue){
  t = String(t || '').replace(/^\s*(?:\*+\s*)?sold\s+out!?\s*(?:\*+)?\s*[:\-\u2013]?\s+/i, '').replace(/^\s*free!\s+/i, '');
  var at = /^(.+?)\s+@\s+(.+)$/.exec(t);
  if (at && venue && actKey(venue).indexOf(actKey(at[2])) === 0 && actKey(at[2])) t = at[1];
  // The Spare Room types "Friday Night The Mystic Mama Band", no dash. Elsewhere "Saturday Night Jazz" is the night's name.
  if (/^(?:the\s+)?spare room$/i.test(venue || '')) t = t.replace(/^(?:fri|satur|thurs)day\s+night\s+(?=[A-Z])/i, '');
  if (/^(?:satur|sun)day\s+brunch\s*!/i.test(t) && !/\s(?:w\/|with|feat\.?|featuring)\s/i.test(t)) return '';                // a brunch's menu and show time, no act named
  return t
    // Jan 1 2027: a weekday in front, or a release party at the end, hid the band (Deepest Darkest at the Spare Room).
    .replace(WEEKDAY_HEAD, '').replace(/^[^:]{3,60}\bgathering\s+featuring\s+/i, '')                                                                                            // "Friday Night - Deepest Darkest", "Thursday: ..."
    .replace(/\bw\/(?=[^\s,])/ig, 'w/ ').replace(/,\s+(w\/|with)\s+(?=\S)/ig, ' $1 ')                                                                         // "Blues Band, w/ Kivett Bednar", "Single Release w/Sush 28"
    .replace(/\s+(?:w\/|with)\s+(?:an?\s+|their\s+)?(?:album|record|ep|lp|cd|single|vinyl|tape)\s+release\b(?:(?!\s(?:w\/|with|featuring)\s).)*/i, '')   // "... w/ Album Release Party for Someday Diamonds"
    .replace(/,\s+vol\.?\s+\d+(?=\s+(?:album|record|ep|lp|cd|single|vinyl|tape)\s+release\b)/i, '')                         // "THIS IS GOING WELL, VOL 1 EP RELEASE SHOW"
    .replace(/^((?:(?!\b(?:album|record|ep|lp|cd|single|vinyl|tape|cassette|music|video|game|book|beer)\b).)+?)\s+release\s+(?:show|party)\s*!*$/i, '$1')   // "Picket line Release show"
    .replace(/\s+[-\u2013]\s+new\s+year['\u2019]?s?\s+(?:day|eve)\s+(?:celebration|party|show|bash)\s*!*$/i, '')               // "The Mystic Mama Band - New Years Day Celebration"
    .replace(/\s+[-\u2013]\s+\d{1,2}(?::\d\d)?\s*[ap]?m$/i, '')                                                             // "Joseph Konty - 9m"
    .replace(/(\s(?:&|and)\s+the(?:\s+[\w'\u2019-]+){1,2})\s+and\s+(?=The\s+[A-Z])/, '$1, ')                                          // "LP & the Old Fashioneds and The Lottie Doddies"
    .replace(/^["\u201c][^"\u201c\u201d]{3,60}["\u201d]\s+w\/\s+(?=.*(?:\sw\/|,))/i, '')                                    // "\"St Paddy's Day Assault\" w/ Red Panda Death March w/ Archvile, Maneater"
    .replace(/^[^:\/]{3,40}\s(?:metal|punk|hardcore|goth|ska)\s+show:\s+(?=[^:]*\s\/\s)/i, '')                              // "420 Stoner Metal Show: FarReaches / Hexecutioner"
    .replace(/^\d{2,4}\s+\/\s+(?=\S.*\s\/\s)/, '')                                                                        // "1967 / Bowlers and Spoons / Gipfel": a name with no letters blanked the whole bill
    .replace(/([a-z]{3})\s+\d{1,2}(?::\d\d)?\s*[ap]m(?=\s*,\s*\S)/ig, '$1')                                                // "Landline 5pm, Powder Monkey"
    .replace(/^([^~]{3,40}?)\s+~\s+.*\s+with\s+(?=[A-Z])/, '$1 w/ ')                                                       // "Lydia Lunch ~ The Need To Feed ~ A Hedonist's Guide ... with Constant Lovers"
    .replace(/^.*\s[xX]\s.*\s[xX]\s.*$/, function(all){ return all.replace(/\s+[xX]\s+/g, ' / '); })                          // Tractor Tavern: "Swindler x Buzz Brump x CHONK", three bands or more
    .replace(/([^,\/]{3})\s+&\s+DJ\s+[^,\/&+]{2,30}$/, '$1')                                                                 // "... with Constant Lovers & DJ Uhhcult": the band stays, DJs aren't bands
    .replace(/\s*[-\u2013]\s*no\s+cover\s*!*$/i, '')                                                                    // "... with Bootleg Ridge-No Cover"
    .replace(/\s+a\s+celebration\s+of\s.*$/i, '')                                                                 // "... Celebrates Robert Burns A celebration of Scottish music, dance, and poetry!"
    .replace(/([a-z]{4})\.\s*$/, '$1')                                                                             // "..., and Emma's Revolution."
    .replace(/\s+[-\u2013]\s+karaoke\s+bar\s+world\s+tour$/i, '')                                                   // Angus & Julia Stone's tour name
    .replace(/\s*[-\u2013(]?\s*\b(?:night|day)\s+(?:one|two|three|four|[1-9])\b\)?\s*$/i, '')                       // "SAXSQUATCH NIGHT ONE", "WINTERFEST 2027 – DAY 1"
    .replace(/^(?:[\w'\u2019-]+\s+)?(?:organ|piano|well-being|crozier)\s+(?:recital|concert)s?:\s*/i, '')            // "Organ Recital: Susan Powell"
    .replace(/^(?:well-being|crozier)\s+concert:\s*/i, '')
    .replace(/^(?:[\w\s'\u2019]{0,24}\s)?jam\s+hosted\s+by:?\s+/i, '')                                              // "Jazz Jam hosted by: Kris Kimura"
    .replace(/^new\s+year['\u2019]?s?\s+eve\s+(?:dance|celebration|show)\s+(?:w\/|with)\s*/i, '')                    // "New Year's Eve Dance w/ Alvin Crow"
    .replace(/^((?:(?!\b(?:venue|club|records|the)\b)[\w.'\u2019&-]+\s+){1,3}?)(?:\d+(?:st|nd|rd|th)\s+)?(?:birthday|anniversary)\s+(?:show|celebration)\s*!*$/i, '$1')  // "Chance Hayden 40th Birthday Show"
    .replace(/^((?:[\w.'\u2019-]+\s+){2,3})\w+day\s+residency$/i, '$1')                                               // "Ben Larsen Sunday Residency"
    .replace(/\s*(?:w\/|\bwith\b|\bw\b|\+|\u2022|,|&|\/)?\s*(?:(?:special\s+)?guests?|support|\d\s+more)?\s*\bTB[AD]\b!?/ig, '')   // "+ TBA", "w/ Support TBA"
    .replace(/\s*(?:&|\band\b|\+|,)\s+more(?:\s+special\s+guests)?\s*!*\s*$/i, '')                                   // "Paige Plaisance & More"
    .trim();
}
function billActs(rawTitle, venue){
  var held = [], t = plainBill(rawTitle, venue).replace(VERIFIED_RE, function(all, pre, name){ held.push(name); return pre + 'Qzverified' + 'abcdefghij'.charAt(held.length - 1) + ' Act'; });
  if (held.length > 10) return billFrom(rawTitle, venue);
  var bill = billFrom(t, venue), one = /Qzverified[a-j] Act/ig;
  // A verified name is an act even when the rest of the title is the night's name ("Carrie Clark and the Lonesome Lovers
  // Aquarian Celebration"), and two run together are two acts ("New Year's Eve Bash The Saloon Ensemble Kris Deelane and The Hurt").
  if (held.length && !bill.length) bill = t.match(one);
  bill = bill.reduce(function(out, n){ var v = n.match(one) || []; return out.concat(v.length > 1 ? v : [n]); }, []);
  var acts = bill.map(function(n){
    return n.replace(/Qzverified([a-j]) Act/ig, function(_, c){ return held['abcdefghij'.indexOf(c.toLowerCase())]; });
  });
  return held.length ? applyEdits(acts) : acts;
}
function billFrom(rawTitle, venue){
  // A student showcase has no band to follow (Dec 14 2026).
  if (/\bschool of rock\b/i.test(rawTitle || '')) return [];
  // "Nite Wave's 80s Prom Party": the band throwing the party.
  var own = /^\s*([A-Z][A-Za-z.&-]*(?:\s+[A-Z][A-Za-z.&-]*){0,3})['\u2019]s\s+.*\bparty\s*[!.]*$/i.exec(rawTitle || '');
  if (own && !/^(?:new year|valentine|mother|father|st\.?|saint|halloween|santa|the|portland|seattle|pdx|oregon)\b/i.test(own[1]) && !/[$@#~]/.test(own[1])) return applyEdits([own[1]]);
  var d = deriveArtist(rawTitle, venue);
  if (!d.isArtist) return [];
  // "(w/ A, B)" names support acts -- keep them before stripPromo drops
  // the parentheses; stray backslashes come from some calendars' escaping.
  var title = (rawTitle||'').toString().replace(/\\/g, '')
    .replace(/\*[^*]{1,40}\*/g, ' ')                                    // *SOLD OUT*, *Vinyl Release Show*
    .replace(/\bBonnie\s+["\u201c]Prince["\u201d]\s+Billy\b/ig, 'Bonnie Prince Billy')
    .replace(/'[^']*\btour\b[^']*'/ig, ' ')                              // 'Born To Be Tour'
    .replace(/\s*\|\s*(?:ticket|vip|hotel)[^|]*$/i, '')                  // | Ticket + Hotel Packages
    .replace(/(\S+)\s+(?:(?:\d+(?:st|nd|rd|th)|20[2-3]\d)\s+)?(?:world|north american?|u\.?s\.?a?|european|international|farewell|reunion|headline|arena|anniversary)\s+tour\b/ig,
             function(all, prev){ return /^eat$/i.test(prev) ? all : prev + ' Tour'; })   // "Stray Kids World Tour" (not "Jimmy Eat World")
    .replace(/(\bpresents?:\s*)the\s+[^:|]{0,40}?\btour\s*(?:[:\u2013]|-(?=\s))\s*/i, '$1')       // "El Corazon presents: The Sea-Tac Tour: REVEREND HORTON HEAT"
    .replace(/\btour\s+(?:winter|spring|summer|fall|autumn)\b/ig, 'Tour')                  // "The Movement Tour Winter 2027"
    .replace(/\(\s*(?:w\/|with)\s+([^)]*)\)/ig, ' w/ $1 ')
    .replace(/\s*\([^)]*\)\s+(?=[A-Z0-9])/g, ' + ')   // "A (tribute) B": two acts
    .replace(/\s*\([^)]*\)\s*/g, ' ');
  title = protectKnown(title);
  var work = cleanup(stripVenue(stripPromo(title, true), venue));
  // "Clock-Out Lounge Presents: The Drowns", "STG Presents & EXEM Entertainment
  // Welcomes: Valery Meladze": the promoter isn't on the bill. (An orchestra
  // "presents" its programme -- "Oregon Symphony presents Bizet and Bolero" --
  // so the orchestra leads, as before.)
  for (var hop = 0; hop < 3; hop++) {
    var pm = /^(.{2,60}?)\s+(?:presents?|welcomes?)\b\s*[:\-–]?\s+(.+)$/i.exec(work);
    if (!pm) break;
    var pl = cleanup(pm[1]);
    if (isPromoter(pl, venue)) work = cleanup(pm[2]);
    else break;
  }
  // "Tractor Square Dance! Gabe Morehouse and Friends": the night, then the band.
  var bang = /^([^!:]{3,50})!\s+(?![wW]\/|with\b)(.+)$/.exec(work);
  if (bang && (NOT_BAND.test(bang[1]) || EVENT_HEAD.test(bang[1]))) work = cleanup(bang[2]);
  // "Grass with Class featuring Band of Comerados": a one-word-with-one-word
  // head before "featuring" is the night's name, not a band (Nick, Dec 19
  // 2026: "there's no band Grass"). "NACHO PICASSO with TELEVANGEL featuring
  // ..." keeps every act -- its head has two words before "with".
  var nightFeat = /^([A-Za-z]+\s+with\s+[A-Za-z]+)\s+(?:featuring|feat\.?)\s+(.+)$/i.exec(work);
  if (nightFeat) work = cleanup(nightFeat[2]);
  var m = SERIES_SPLIT.exec(work);
  if (m) {
    var left = cleanup(work.slice(0, m.index)), right = cleanup(work.slice(m.index + m[0].length));
    var byBill = /^\s+(?:w\/|with|featuring|feat\.?)\s+$/i.test(m[0]);
    var wm = /\s(?:w\/|with)\s+/i.exec(right);
    var keep = function(l){ return wm ? l + ' w/ ' + right.slice(wm.index + wm[0].length) : l; };
    if ((isLabel(left) || (!byBill && EVENT_HEAD.test(left) && !EVENT_HEAD.test(right))) && right) work = right;
    else if (byBill) { /* "A with Special Guest B": both are on the bill; ACT_SPLIT splits */ }
    else if (/^\s+\/\s+$/.test(m[0])) { /* "Nile / Coroner": a bill, ACT_SPLIT splits it */ }
    else if (isLabel(right) && left) work = keep(left);            // "The Home Team - 10 Year Anniversary (w/ ...)"
    // "CLUTCH: Tour Name w/ A, B": the act leads, the support follows w/.
    else if (!byBill && left) work = keep(left);
  }
  // Whole-title events with no act ("White Eagle Ghost Tour",
  // "Wildwood: Follow the Crows Art Trail", "Breakfast with Santa").
  if (/\b(?:ghost tour|art trail|breakfast with|watch party|webcast|the musical|musical parody|improvised|panto)\b/i.test(title)) return [];
  // A dance teacher isn't an act: "... and Dance Lessons with Robbie",
  // "Intermediate Two-Step Lessons with Peggy and Dillon".
  work = work.replace(/(?:^|\s+(?:and|&)\s+|[,+]\s*)?(?:[\w-]+\s+){0,2}lessons?\s+(?:with|from|by)\s+[^,+]*$/i, '');
  // "Emo Night w Reggie": a bare "w" between words is "with".
  work = work.replace(/\s+w\s+(?=[A-Z])/g, ' w/ ');
  var parts = work.split(ACT_SPLIT);
  // "William Surly & the Barroom Gospel and Keston Brouillette & the
  // Pickled Hearts": two "& the" bands joined by "and".
  for (var q = 0; q < parts.length; q++) {
    var two = /^(.+?\s&\s+the\s+.+?)\s+and\s+(.+?\s&\s+the\s+.+)$/i.exec(parts[q]);
    if (two) { parts.splice(q, 1, two[1], two[2]); q++; }
  }
  // "A, B and C": the last item of a comma list splits on its "and" -- unless
  // what follows is "the ..." ("Jackson Warner and the Damn Well Please").
  if (parts.length > 1) {
    var last = parts[parts.length - 1], am = /\s+and\s+(?!the\s)/i.exec(last);
    if (am) parts.splice(parts.length - 1, 1, last.slice(0, am.index), last.slice(am.index + am[0].length));
  }
  // One "&" / "and" between two names (ampSplit).
  var split = [];
  for (var s2 = 0; s2 < parts.length; s2++) split = split.concat(ampSplit(cleanup(parts[s2] || ''), s2 > 0));
  parts = split;
  var out = [], seen = {};
  // "Emo Night w Reggie": after an event's name, a lone first name is its host.
  var firstEvent = NOT_BAND.test(parts[0] || '');
  for (var i = 0; i < parts.length; i++) {
    var raw = restoreKnown(parts[i]).replace(/^\s*(?:tickets?\s+(?:going fast|on sale(?: now)?|available)|low tickets|limited tickets|sold out|just announced|new date)\s*[!:.\-–]*\s*/i, '');
    var pre = cleanup(raw);
    // "Mo' Jam Mondays": a weekly night, whatever is left after its tail.
    if (/\bjam\b/i.test(pre) && new RegExp('\\b' + DAYS + '\\b', 'i').test(pre) && pre.split(/\s+/).length <= 4) continue;
    if (/\b(?:calling|caller)\s*$/i.test(pre)) continue;           // the square-dance caller
    var p = (/happy hour band\s*$/i.test(raw) ? function(x){ return x; } : stripTails)(cleanup(raw.replace(/^the music of\s+/i, '').replace(/^(?:featuring|feat[.:]?|ft[.:]?|hosted by|host|with|starring|plus|live music (?:by|from)|(?:with\s+)?(?:special\s+guests?|guests)(?:\s+by)?)\s+/i, '')));
    if (NOT_BILLED.test(p) || /^happy new year\b/i.test(p)) continue;   // "Eastcoast New Years Eve" before its tail goes
    p = billTails(p, venue);
    // "Two-Step Lessons and The James Sasser Quintet": the act is the half
    // that isn't the event.
    var hm = /\s+(?:and|&)\s+/i.exec(p);
    var hr = hm ? p.slice(hm.index + hm[0].length) : '';
    if (hm && NOT_BAND.test(p.slice(0, hm.index)) && !NOT_BAND.test(hr) && hr.trim().split(/\s+/).length >= 2) p = cleanup(hr);
    p = cleanup(p.replace(/\s+in-store(?:\s+performance)?\b.*$/i, ''));
    p = p.replace(/^(.*(?:\b(?:choir|chorale|chorus|orchestra|symphony|ensemble|band|quartet|trio|singers|polyphony|consort|camerata|chamber|voices)\b|cantori).*?)\s+in concert\b.*$/i, '$1');   // "St. Olaf Choir in Concert"
    if (/^the\s+[A-Z]/.test(p)) p = 'The' + p.slice(3);   // "with the Mel Brown Organ Trio"
    if (!p || p.length < 2 || (p.match(/[a-z]/ig) || []).length < 2) continue;
    var pl = p.toLowerCase();
    if (NOT_ACT.test(p) || /^(?:and\s+)?(?:more|friends|many more|others|special guests?|guests?(?:\s+tba)?|tba|tbd)$/i.test(p)) continue;
    if (/^(?:WA|OR|USA?)!?$/.test(p)) continue;                    // "..., WA"
    if (/^\d{1,2}(?::\d\d)?\s*[ap]\.?m\.?$/i.test(p)) continue;  // "Officer Steak Night, 5PM, with ..."
    if (/\btour\s*(?:20\d\d)?$/i.test(p)) continue;                // a tour's name, not an act
    if (isLabel(p) && (WHOLE_NIGHT.test(p) || NIGHT_END.test(p) || p.split(/\s+/).length <= 3)) continue;
    if (NOT_BILLED.test(p)) continue;
    if (!isBandName(p)) continue;
    if (/^djs?\b|\bdj\b/i.test(p)) continue;                  // DJs aren't bands
    if (firstEvent && parts.length === 2 && i > 0 && !/\s/.test(p)) continue;
    var skip = false;
    for (var g = 0; g < GENERIC.length; g++) if (pl === GENERIC[g]) skip = true;
    for (var n = 0; n < NON_ARTIST.length; n++) if (pl.indexOf(NON_ARTIST[n]) >= 0) skip = true;
    if (skip) continue;
    var k = actKey(p);
    if (!k || seen[k]) continue;
    seen[k] = 1; out.push(p);
  }
  return applyEdits(out);
}
// actKey(name) -> the identity of an act: case, accents, a leading "The" and
// a backing-band tail ("& The Starlettes", "and his Orchestra", "& Friends")
// don't make a different act. slug = actKey with hyphens.
// Keys from names the resolver once cut short. Old band addresses and follows
// saved under them still reach the band (Dec 30 2026).
var OLD_KEYS = {'mama sam the': 'mama sam', 'buffalo traffic': 'buffalo traffic jam'};
function actKey(name){
  var s = (name||'').toString();
  try { s = s.normalize('NFKD').replace(/[̀-ͯ]/g, ''); } catch (_) {}
  s = s.toLowerCase().replace(/[‘’']/g, '');
  s = s.replace(/\s+(?:&|and)\s+(?:the|her|his|their)\s+.*$/, '').replace(/\s+(?:&|and)\s+friends$/, '');
  s = s.replace(/^the\s+/, '');
  s = s.replace(/[^0-9a-z]+/g, ' ').trim();
  return OLD_KEYS.hasOwnProperty(s) ? OLD_KEYS[s] : s;
}
function actSlug(name){ return actKey(name).replace(/\s+/g, '-'); }

// ---- Moderator edits (Dec 11 2026, Nick: "a way to edit as administrator") --
// {actKey: {name: "Shown as", hidden: true}} from Supabase band_edits.
// A rename to a name another act already uses merges the two. Applied inside
// billActs, so band pages, follows, alerts and the build all agree.
var EDITS = {}, LEARNED = [];
// Every edit teaches (Dec 11 2026, Nick: "each edit I make or point out
// should give your naming logic more info"). A rename that only trims the
// end of a name ("Steve Wilkinson & Grant Cumpston" -> "Steve Wilkinson",
// "X opening" -> "X") marks what was trimmed -- a sideman, a role -- and it
// is trimmed from every other bill too ("Jodi Stevens & Grant Cumpston").
function setEdits(map){
  EDITS = map || {}; LEARNED = [];
  var have = {};
  for (var k in EDITS) {
    var e = EDITS[k]; if (!e || e.hidden || !e.name || /\s\+\s/.test(e.name)) continue;
    var nk = actKey(e.name);
    if (!nk || k === nk || k.indexOf(nk + ' ') !== 0) continue;
    var tail = k.slice(nk.length).trim();
    if (!tail || have[tail]) continue;
    have[tail] = 1;
    LEARNED.push({tail: tail, re: new RegExp('[\\s,+&/-]*(?:(?:and|with|w/|feat\\.?)\\s+)?' + tail.split(' ').join('[^0-9a-z]+') + '[\\s!.]*$', 'i')});
  }
}
function getEdits(){ return EDITS; }
function learnedTrim(n){
  var k = actKey(n);
  for (var j = 0; j < LEARNED.length; j++) {
    var t = LEARNED[j].tail;
    if (k.length > t.length + 1 && k.slice(-t.length - 1) === ' ' + t) {
      var m = n.replace(LEARNED[j].re, '');
      if (m && m !== n && actKey(m)) return m;
    }
  }
  return n;
}
// One band billed several ways ("Mama Sam & Friends", "Mama Sam & The Jam"):
// the name it goes by (Dec 30 2026, Nick). A moderator edit still wins.
var FULL_NAMES = {'mama sam': 'Mama Sam & the Jam'};
function applyEdits(names){
  var out = [], seen = {};
  for (var i = 0; i < (names || []).length; i++) {
    var n = names[i], k = actKey(n), hops = 0, gone = false;
    if (!EDITS[k]) { n = learnedTrim(n); k = actKey(n); }
    while (EDITS[k] && hops++ < 5) {
      var e = EDITS[k];
      if (e.hidden) { gone = true; break; }
      if (!e.name || actKey(e.name) === k || /\s\+\s/.test(e.name)) { if (e.name) n = e.name; break; }
      n = e.name; k = actKey(n);
    }
    if (gone) continue;
    if (!EDITS[k] && FULL_NAMES.hasOwnProperty(k)) n = FULL_NAMES[k];
    // A name with " + " splits one billed name into separate bands
    // (Dec 11 2026: "Willy Vlautin & Wonderly" -> "Willy Vlautin + Wonderly").
    var each = /\s\+\s/.test(n) ? n.split(/\s+\+\s+/) : [n];
    for (var q = 0; q < each.length; q++) {
      var nq = each[q].trim(), kq = actKey(nq);
      if (!kq || seen[kq]) continue;
      seen[kq] = 1; out.push(nq);
    }
  }
  return out;
}

var __api = {deriveArtist:deriveArtist, buildLinks:buildLinks,
             youtubeEmbedUrl:youtubeEmbedUrl, sampleFor:sampleFor,
             billActs:billActs, actKey:actKey, actSlug:actSlug, isBandName:isBandName,
             setEdits:setEdits, getEdits:getEdits, applyEdits:applyEdits};
if (typeof module!=='undefined' && module.exports){
  module.exports = __api;                 // Node / future bundler import
} else if (typeof window!=='undefined'){
  window.deriveArtist = deriveArtist;     // browser globals for sampler/index.html
  window.buildLinks = buildLinks;
  window.youtubeEmbedUrl = youtubeEmbedUrl;
  window.sampleFor = sampleFor;
  window.ArtistResolver = __api;
}
