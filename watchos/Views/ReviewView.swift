import SwiftUI
import WatchKit

/// Flashcards from the questions missed on the phone. Tap to see the answer, tap again for the next one.
struct ReviewView: View {
    let cards: [WatchSnapshot.Card]
    @State private var index = 0
    @State private var shown = false

    var body: some View {
        if cards.isEmpty {
            Text("Questions you miss show up here as cards.")
                .multilineTextAlignment(.center)
                .foregroundStyle(.secondary)
                .padding()
        } else {
            let card = cards[index % cards.count]
            VStack(spacing: 8) {
                Text(card.question)
                    .font(.headline)
                    .multilineTextAlignment(.center)
                    .minimumScaleFactor(0.6)
                Text(shown ? card.answer : "Tap for the answer")
                    .font(shown ? .title3 : .caption2)
                    .foregroundStyle(shown ? Color.green : Color.secondary)
                    .multilineTextAlignment(.center)
                    .minimumScaleFactor(0.6)
            }
            .padding()
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .contentShape(Rectangle())
            .onTapGesture {
                if shown { index += 1 }
                shown.toggle()
                WKInterfaceDevice.current().play(.click)
            }
            .accessibilityElement(children: .combine)
            .accessibilityAddTraits(.isButton)
        }
    }
}
