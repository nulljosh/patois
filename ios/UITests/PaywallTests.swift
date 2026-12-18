import XCTest

/// The Patois Pro screen with the plans from App Store Connect; the picture is also the App Review image.
@MainActor
final class PaywallTests: XCTestCase {
    func testPaywallShowsPlansTrialAndRestore() throws {
        let app = XCUIApplication()
        app.launchArguments += ["UITEST_PAYWALL", "-suppressWhatsNew", "YES"]
        app.launch()
        let price = app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS '14.99'")).firstMatch
        let loaded = price.waitForExistence(timeout: 60)
        sleep(4)   // the sheet fades its plans in

        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        shot.name = "paywall"
        shot.lifetime = .keepAlways
        add(shot)
        let screen = labels(in: try app.snapshot()).joined(separator: " | ")
        XCTAssertTrue(loaded, "yearly price missing from: \(screen)")
        for (what, pattern) in [("title", "Patois Pro"), ("monthly price", "[^0-9]1\\.99"), ("3-day trial", "(3|three)[ -]?days?"), ("restore", "restore")] {
            XCTAssertNotNil(screen.range(of: pattern, options: [.regularExpression, .caseInsensitive]), "\(what) missing from: \(screen)")
        }
    }

    private func labels(in element: XCUIElementSnapshot) -> [String] {
        (element.label.isEmpty ? [] : [element.label]) + element.children.flatMap { labels(in: $0) }
    }
}
