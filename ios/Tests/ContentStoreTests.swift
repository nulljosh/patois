import XCTest
@testable import Lingo_iOS

final class ContentStoreTests: XCTestCase {
    // ponytail: decode straight from the repo's content/ dir instead of wiring a test-bundle
    // resource copy — keeps the test target trivial since there's only one consumer.
    private var resourcesDir: URL {
        URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent() // Tests/
            .deletingLastPathComponent() // ios/
            .appendingPathComponent("Sources/Resources/content")
    }

    func testCatalogDecodes() throws {
        let url = resourcesDir.appendingPathComponent("catalog.json")
        let data = try Data(contentsOf: url)
        let catalog = try JSONDecoder().decode(Catalog.self, from: data)
        XCTAssertFalse(catalog.categories.isEmpty)
        XCTAssertNotNil(catalog.categories["school"], "expected a school category")
    }

    func testCoursePackDecodes() throws {
        let url = resourcesDir.appendingPathComponent("courses/anatomy12.json")
        let data = try Data(contentsOf: url)
        let pack = try JSONDecoder().decode(CoursePack.self, from: data)
        XCTAssertFalse(pack.units.isEmpty)
    }

    // Regression: the Swift Exercise model used to omit `words` and `audio`, so word-bank
    // exercises decoded with no bank and listening exercises with no audio to play.
    func testExerciseKeepsWordBankAndAudio() throws {
        let url = resourcesDir.appendingPathComponent("courses/spanish.json")
        let pack = try JSONDecoder().decode(CoursePack.self, from: try Data(contentsOf: url))
        let exercises = pack.units.flatMap { $0.lessons.flatMap(\.exercises) }

        let sentence = try XCTUnwrap(exercises.first { $0.type == "sentence" })
        XCTAssertFalse(sentence.words?.isEmpty ?? true, "sentence exercise decoded without a word bank")

        let listening = try XCTUnwrap(exercises.first { $0.type == "listening" })
        XCTAssertFalse(listening.audio?.isEmpty ?? true, "listening exercise decoded without audio")

        let match = try XCTUnwrap(exercises.first { $0.type == "match" })
        XCTAssertEqual(match.pairs?.first?.count, 2)

        XCTAssertEqual(pack.lang, "es-ES", "pack language is needed to pick a TTS voice")
    }

    // Loads from the app bundle, so it also fails if content/teach stops being bundled.
    func testSpanishTeachesBeforeItsQuiz() throws {
        let store = ContentStore()
        let subjects = try XCTUnwrap(store.catalog).categories.values.flatMap(\.subjects)
        let spanish = try XCTUnwrap(store.loadCourse(try XCTUnwrap(subjects.first { $0.id == "spanish" })))
        let greetings = try XCTUnwrap(spanish.units.first?.lessons.first)
        XCTAssertEqual(greetings.teach?.points?.first?.term, "Hola")
        XCTAssertNotNil(greetings.teach?.recap)
        XCTAssertNotNil(greetings.exercises.first?.explain)

        // A course with no written lessons still loads.
        let french = try XCTUnwrap(store.loadCourse(try XCTUnwrap(subjects.first { $0.id == "french" })))
        XCTAssertNil(french.units.first?.lessons.first?.teach)
    }

    func testMasterclassNotesDecode() throws {
        let url = resourcesDir.appendingPathComponent("notes/precalc12_masterclass.json")
        let data = try Data(contentsOf: url)
        let notes = try JSONDecoder().decode(Notes.self, from: data)
        XCTAssertFalse(notes.sections.isEmpty)
    }

    private func store(pro: Bool, streak: Int, daysAgo: Int) -> ContentStore {
        UserDefaults.standard.removeObject(forKey: "lingo.progress")
        let fmt = DateFormatter(); fmt.dateFormat = "yyyy-MM-dd"
        let store = ContentStore()
        store.isPro = pro
        store.progress = LingoProgress()
        store.progress.streak = streak
        store.progress.lastPlayed = fmt.string(from: Calendar.current.date(byAdding: .day, value: -daysAgo, to: Date())!)
        return store
    }

    func testProKeepsEveryHeart() {
        for pro in [false, true] {
            let store = store(pro: pro, streak: 0, daysAgo: 0)
            for i in 0..<6 { store.recordAnswer(correct: false, exerciseId: "e\(i)", lessonId: "l") }
            XCTAssertEqual(store.progress.hearts, pro ? 5 : 0)
            XCTAssertEqual(store.lessonPassed(correct: 6, total: 10), pro)
        }
    }

    func testProForgivesOneMissedDayOnly() {
        for (pro, daysAgo, streak) in [(false, 1, 9), (false, 2, 1), (true, 2, 9), (true, 3, 1)] {
            let store = store(pro: pro, streak: 8, daysAgo: daysAgo)
            store.completeLesson("spanish", "l1")
            XCTAssertEqual(store.progress.streak, streak, "pro \(pro), last played \(daysAgo) days ago")
        }
    }
}
