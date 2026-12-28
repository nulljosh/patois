import StoreKitTest
import XCTest

/// Buys Patois Pro in the real app from Apple's local test store: no card, no Apple ID, nothing charged.
/// The plans come from Patois.storekit, so keep its price and trial the same as App Store Connect.
@MainActor
final class PaywallTests: XCTestCase {
    private var store: SKTestSession!
    private let app = XCUIApplication()

    override func setUp() async throws {
        continueAfterFailure = false
        store = try SKTestSession(configurationFileNamed: "Patois")
        store.resetToDefaultState()
        store.clearTransactions()
        store.disableDialogs = true
    }

    /// The picture is also the App Review image.
    func testPaywallShowsPlansTrialAndRestore() {
        open("UITEST_PAYWALL")
        let screen = waitFor("14.99")
        sleep(4)   // the plans fade in
        picture("paywall")
        for (what, pattern) in [("yearly price", "14\\.99"), ("title", "Patois Pro"), ("monthly price", "[^0-9]1\\.99"), ("3-day trial", "(3|three)[ -]?days?"), ("restore", "restore")] {
            XCTAssertNotNil(screen.range(of: pattern, options: [.regularExpression, .caseInsensitive]), "\(what) missing from: \(screen)")
        }
    }

    /// Locked, buy, unlocked, still unlocked after a restart, locked again once the plan runs out.
    func testBuyUnlocksAndExpiryLocks() throws {
        openSettings()
        waitFor("Get Patois Pro")
        app.buttons["settingsPro"].tap()
        waitFor("Try It Free")
        app.buttons.matching(NSPredicate(format: "label BEGINSWITH 'Try It Free'")).firstMatch.tap()
        waitFor("You have Patois Pro")
        picture("bought")
        XCTAssertEqual(store.allTransactions().map(\.productIdentifier), ["com.nulljosh.lingo.pro.yearly"])

        openSettings()
        waitFor("You have Patois Pro")

        try store.expireSubscription(productIdentifier: "com.nulljosh.lingo.pro.yearly")
        openSettings()
        waitFor("Get Patois Pro")
        picture("expired")
    }

    /// Not about paying: Home lists one category at a time, and tapping anywhere on a tab's pill switches it.
    func testHomeTabsSwitchTheList() {
        open("UITEST_HOME")
        XCTAssertFalse(waitFor("Spanish").contains("Arithmetic"), "Home should open on languages alone")
        picture("home-languages")
        app.buttons["Math"].firstMatch.coordinate(withNormalizedOffset: CGVector(dx: 0.08, dy: 0.5)).tap()
        XCTAssertFalse(waitFor("Arithmetic").contains("Spanish"), "Math should replace the languages")
        picture("home-math")
    }

    /// Not about paying: after an answer, the right or wrong banner sits under Continue and never over it.
    /// A wrong chess move is the tallest case: a board, four moves, then the answer and why.
    func testAnswerBannerStaysClearOfContinue() {
        open("UITEST_HOME", "-shotSubject", "chess", "-shotLesson", "YES", "-shotExercise", "chess")
        waitFor("Find the best move")
        app.buttons["Qxd4"].firstMatch.tap()
        app.buttons["Check"].firstMatch.tap()
        waitFor("Incorrect")
        picture("lesson-answer")
        let button = app.buttons["Continue"].firstMatch, banner = app.staticTexts["Incorrect"].firstMatch
        XCTAssertTrue(button.isHittable, "Continue cannot be tapped")
        XCTAssertLessThanOrEqual(button.frame.maxY, banner.frame.minY, "the banner covers Continue")
        XCTAssertLessThanOrEqual(banner.frame.maxY, app.frame.maxY, "the banner runs off the screen")
    }

    /// Not about paying: takes the three App Store screenshots, in light mode. CI's iPhone 17 Pro Max is the
    /// 6.9-inch size, and the pictures land in the run's "shots" download.
    func testStoreScreenshots() {
        XCUIDevice.shared.appearance = .light
        open("UITEST_HOME")
        waitFor("Spanish")
        picture("store-01-home")
        open("UITEST_HOME", "-shotSubject", "spanish")
        waitFor("Courtesy")
        picture("store-02-course")
        open("UITEST_HOME", "-shotSubject", "spanish", "-shotLesson", "YES", "-shotExercise", "match")
        waitFor("Tap the matching pairs")
        picture("store-03-lesson")
    }

    private func open(_ arguments: String...) {
        app.terminate()
        app.launchArguments = arguments + ["-suppressWhatsNew", "YES"]
        app.launch()
    }

    private func openSettings() {
        open("UITEST_SETTINGS")
        let settings = app.tabBars.buttons["Settings"]
        XCTAssertTrue(settings.waitForExistence(timeout: 60), "no Settings tab")
        settings.tap()
    }

    /// One whole snapshot every few seconds: a live query times out on a slow CI simulator.
    @discardableResult
    private func waitFor(_ text: String, file: StaticString = #filePath, line: UInt = #line) -> String {
        var screen = ""
        for _ in 0..<40 {  // the store can show Loading for over a minute on GitHub's Intel Macs
            sleep(3)
            if let now = try? app.snapshot() { screen = labels(in: now).joined(separator: " | ") }
            if screen.contains(text) { return screen }
        }
        picture("missing")
        XCTFail("\(text) missing from: \(screen)", file: file, line: line)
        return screen
    }

    private func picture(_ name: String) {
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        shot.name = name
        shot.lifetime = .keepAlways
        add(shot)
    }

    private func labels(in element: XCUIElementSnapshot) -> [String] {
        (element.label.isEmpty ? [] : [element.label]) + element.children.flatMap { labels(in: $0) }
    }
}
