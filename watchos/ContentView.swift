import SwiftUI

struct ContentView: View {
    @StateObject private var phone = PhoneStore()

    var body: some View {
        TabView {
            StreakView(snapshot: phone.snapshot)
            ReviewView(cards: phone.snapshot?.cards ?? [])
        }
        .tabViewStyle(.verticalPage)
    }
}
