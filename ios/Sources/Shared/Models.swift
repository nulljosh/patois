import Foundation

struct Catalog: Decodable {
    let categories: [String: Category]
}

struct Category: Decodable {
    let title: String
    let subjects: [Subject]
}

struct Subject: Decodable, Identifiable, Hashable {
    let id: String
    let name: String
    let icon: String
    let level: String
    let packPath: String?
    let notesPath: String?
    /// BCP-47 tag, only on languages. Its first part is the letters on the catalog tile.
    let lang: String?
}

struct Notes: Decodable {
    let id: String
    let name: String
    let sections: [NotesSection]
}

struct NotesSection: Decodable, Identifiable {
    let id: String
    let title: String
    let unitTag: String
    let blocks: [NotesBlock]
}

struct NotesBlock: Decodable, Identifiable {
    let type: String
    let text: String?
    let title: String?
    let items: [String]?
    let ordered: Bool?
    let steps: [String]?
    let headers: [String]?
    let rows: [[String]]?
    let modules: [NotesModule]?
    let cards: [NotesFlashcard]?

    var id: String { (title ?? text ?? UUID().uuidString) + type }
}

struct NotesModule: Decodable, Identifiable {
    let title: String
    let items: [String]
    var id: String { title }
}

struct NotesFlashcard: Decodable, Identifiable {
    let q: String
    let a: String
    var id: String { q }
}

struct CoursePack: Decodable {
    let id: String
    let name: String
    let category: String
    let level: String
    /// BCP-47 tag the web app uses to pick a TTS voice. Optional: non-language packs omit it.
    let lang: String?
    var units: [Unit]

    /// Web parity: `applyTeach` in js/lingo-app.js. Adds the written lessons to their course.
    func taught(by overlay: TeachOverlay) -> CoursePack {
        var pack = self
        for u in pack.units.indices {
            if let tip = overlay.units?[pack.units[u].id]?.tip { pack.units[u].tip = tip }
            for l in pack.units[u].lessons.indices {
                pack.units[u].lessons[l].teach = overlay.lessons[pack.units[u].lessons[l].id]
                for e in pack.units[u].lessons[l].exercises.indices {
                    let exercise = pack.units[u].lessons[l].exercises[e]
                    if exercise.explain == nil {
                        pack.units[u].lessons[l].exercises[e].explain = overlay.explain?[exercise.id]
                    }
                }
            }
        }
        return pack
    }
}

/// content/teach/<course>.json: what each lesson teaches before its quiz.
struct TeachOverlay: Decodable {
    let units: [String: UnitTeach]?
    let lessons: [String: Teach]
    /// The "why" per exercise id.
    let explain: [String: String]?
}

struct UnitTeach: Decodable {
    let tip: String?
}

struct Teach: Decodable {
    let intro: String?
    let points: [TeachPoint]?
    let tip: String?
    let recap: String?
}

struct TeachPoint: Decodable {
    let term: String
    let meaning: String
    let example: String?
    let example_en: String?
    let note: String?
    /// False when the term should not be read aloud.
    let say: Bool?
}

struct Unit: Decodable, Identifiable {
    let id: String
    let title: String
    /// Grammar note for this unit. Only written for languages where it can be stated
    /// accurately, so most units have none and simply show the phrases.
    var tip: String?
    /// Three `[english, target]` phrases drawn from this unit, shown before its lessons.
    let preview: [[String]]?
    var lessons: [Lesson]
}

struct Lesson: Decodable, Identifiable {
    let id: String
    let title: String
    var exercises: [Exercise]
    /// The written lesson, from content/teach. Most courses have none yet.
    var teach: Teach? = nil
}

struct Exercise: Decodable, Identifiable {
    let type: String
    let question: String
    let answer: String
    let choices: [String]?
    /// Word bank for `sentence`. Dropping this silently rendered a bare text field.
    let words: [String]?
    /// Text spoken aloud for `listening`. Dropping this made the exercise unanswerable.
    let audio: String?
    /// Pairs for `match`, as [prompt, answer].
    let pairs: [[String]]?
    /// Position for a `chess` exercise, drawn above its choices.
    let fen: String?
    /// The "why" behind the answer, shown either way. Optional: most exercises have none.
    var explain: String?
    let id: String
}

struct LingoProfile: Decodable {
    var display_name: String?
    var avatar_id: String?
}

/// SM-2 card, field-for-field the shape the web app writes to `lingo_progress.srs`
/// (see `updateSrs` in js/lingo-app.js) so progress syncs both ways.
struct SrsCard: Codable {
    var easiness: Double = 2.5
    var interval: Int = 1
    var repetitions: Int = 0
    var nextReview: String = ""
}

struct LingoProgress: Codable {
    var xp: Int = 0
    var streak: Int = 0
    var hearts: Int = 5
    var completedLessonIds: Set<String> = []
    var lastPlayed: String = ""
    var srs: [String: SrsCard] = [:]
}

struct DBProgress: Codable {
    var id: String
    var xp: Int
    var streak: Int
    var hearts: Int
    var completed_subjects: [String]
    var trophy_ids: [String]
    var lessons_completed: [String: Bool]
    var last_played: String?
    var srs: [String: SrsCard]
    var updated_at: String
}
