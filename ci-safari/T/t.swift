import XCTest
final class T: XCTestCase {
  let s = XCUIApplication(bundleIdentifier: "com.apple.mobilesafari")
  func shot(_ n: String){ try? XCUIScreen.main.screenshot().pngRepresentation.write(to: URL(fileURLWithPath: "/tmp/out/\(n).png")) }
  func note(_ m: String){ var r = URLRequest(url: URL(string: "http://localhost:8123/__log")!); r.httpMethod = "POST"; r.httpBody = ("== " + m).data(using: .utf8); let g = DispatchSemaphore(value: 0); URLSession.shared.dataTask(with: r){ _,_,_ in g.signal() }.resume(); _ = g.wait(timeout: .now() + 3) }
  func flick(_ a: Double, _ b: Double, _ v: XCUIGestureVelocity){ let w = s.windows.firstMatch; w.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: a)).press(forDuration: 0.01, thenDragTo: w.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: b)), withVelocity: v, thenHoldForDuration: 0) }
  func tapAt(_ y: Double){ s.windows.firstMatch.coordinate(withNormalizedOffset: CGVector(dx: 0.3, dy: 0)).withOffset(CGVector(dx: 0, dy: y)).tap() }
  func field() -> XCUIElement { let w = s.webViews.firstMatch; for q in [w.searchFields, w.textFields] { for i in 0..<q.count { let e = q.element(boundBy: i); if e.exists && e.isHittable { return e } } }; return w.textFields.firstMatch }
  func type(_ t: String, _ n: String){ let f = field(); note("tap field \(f.frame)"); f.tap(); sleep(2); shot(n + "1-focus"); note("typing"); for c in t { s.typeText(String(c)); usleep(250000) }; sleep(2); shot(n + "2-typed"); note("typed") }
  func testFlick(){
    s.activate(); sleep(3); note("top"); shot("a-top")
    for i in 1...3 { note("flick \(i)"); flick(0.65, 0.4, .fast); sleep(2); if i < 3 { shot("b\(i)") } }
    s.buttons["Close"].firstMatch.exists ? s.buttons["Close"].firstMatch.tap() : ()
    for i in 1...2 { note("down \(i)"); flick(0.45, 0.7, .fast); sleep(2) }
    shot("c-back")
    note("search in header"); type("resol", "d")
    let r = s.webViews.firstMatch.links.containing(NSPredicate(format: "label CONTAINS[c] 'Resolectrics'")).firstMatch
    note("row \(r.exists)"); if r.exists { r.tap(); sleep(4); shot("e-picked"); note("picked") }
    s.terminate(); sleep(1); s.open(URL(string: "http://localhost:8123/losangeles/?noapp=1")!); sleep(16); note("search at top"); type("loud", "f")
    s.typeText("\n"); sleep(3); shot("g-enter"); note("entered")
  }
  func tapShow(_ port: Int, _ n: String){
    s.terminate(); sleep(1); s.open(URL(string: "http://localhost:\(port)/?noapp=1")!); sleep(16)
    for (k, deep) in [3, 5].enumerated() {
      for _ in 1...deep { flick(0.65, 0.4, .fast); usleep(1300000) }
      sleep(1); note("\(n) tap show \(k)"); s.windows.firstMatch.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.45)).tap(); sleep(4); shot("\(n)\(k)-open"); note("\(n) opened")
      s.buttons["BackButton"].firstMatch.exists ? s.buttons["BackButton"].firstMatch.tap() : s.windows.firstMatch.coordinate(withNormalizedOffset: CGVector(dx: 0.0, dy: 0.5)).press(forDuration: 0.05, thenDragTo: s.windows.firstMatch.coordinate(withNormalizedOffset: CGVector(dx: 0.9, dy: 0.5))); sleep(4); note("\(n) back"); shot("\(n)\(k)-back")
    }
  }
  func testOld(){ tapShow(8124, "old") }
  func testNew(){ tapShow(8123, "new") }
}
