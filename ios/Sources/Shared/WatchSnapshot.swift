import Foundation

/// What the watch shows. The phone sends it, so the watch needs no account.
struct WatchSnapshot: Codable {
    struct Card: Codable, Hashable {
        let question: String
        let answer: String
    }

    var streak = 0
    var xp = 0
    var hearts = 5
    var due = 0
    var cards: [Card] = []
}
