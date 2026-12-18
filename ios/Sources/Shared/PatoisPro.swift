import StoreKit
import SwiftUI

/// Patois Pro: unlimited hearts, and a missed day never breaks the streak. Every lesson stays free.
/// Bought here through the App Store, no account needed. Signed in, the purchase also goes to the server so it
/// works on the web, and Pro bought on the web works here.
enum PatoisPro {
    static let ids = ["com.nulljosh.lingo.pro.yearly", "com.nulljosh.lingo.pro.monthly"]
    private static let webKey = "lingo.pro.web"

    /// Asks StoreKit (works offline), then the server when signed in. Offline keeps the server's last answer.
    static func check() async -> Bool {
        let session = await AuthStore.currentSession()
        var owned = false
        for await result in StoreKit.Transaction.currentEntitlements {
            guard case .verified(let tx) = result, ids.contains(tx.productID), tx.revocationDate == nil else { continue }
            owned = true
            if let session {
                _ = try? await Backend.call("POST", "/pro/patois/apple", body: ["jws": result.jwsRepresentation], token: session.accessToken)
            }
        }
        guard let session else {
            UserDefaults.standard.removeObject(forKey: webKey)
            return owned
        }
        struct Status: Decodable { let pro: Bool }
        if let data = try? await Backend.call("GET", "/pro/patois", token: session.accessToken),
           let status = try? JSONDecoder().decode(Status.self, from: data) {
            UserDefaults.standard.set(status.pro, forKey: webKey)
        }
        return owned || UserDefaults.standard.bool(forKey: webKey)
    }
}

extension View {
    /// Keeps `store.isPro` right: at launch, when the account changes, and on renewals and Ask to Buy approvals.
    func tracksPro(_ store: ContentStore, auth: AuthStore) -> some View {
        task(id: auth.session?.user.id) {
            store.isPro = await PatoisPro.check()
            for await update in StoreKit.Transaction.updates {
                if case .verified(let tx) = update { await tx.finish() }
                store.isPro = await PatoisPro.check()
            }
        }
    }
}

/// Apple draws the plans, the trial line, Restore and the terms.
struct PatoisProView: View {
    var store: ContentStore
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        SubscriptionStoreView(productIDs: PatoisPro.ids) {
            VStack(spacing: 12) {
                Image("Mascot").resizable().scaledToFit().frame(width: 120, height: 120).accessibilityHidden(true)
                Text("Patois Pro").font(.largeTitle.bold())
                Text("Unlimited hearts, and a missed day never breaks your streak. Every lesson is free either way.")
                    .multilineTextAlignment(.center)
                    .foregroundStyle(.secondary)
            }
            .padding(24)
        }
        .subscriptionStoreControlStyle(.picker)
        .subscriptionStoreButtonLabel(.multiline)
        .subscriptionStorePolicyDestination(url: URL(string: "https://patois.jaybulb.com/privacy.html")!, for: .privacyPolicy)
        .subscriptionStorePolicyDestination(url: URL(string: "https://www.apple.com/legal/internet-services/itunes/dev/stdeula/")!, for: .termsOfService)
        .storeButton(.visible, for: .restorePurchases)
        .storeButton(.visible, for: .cancellation)
        .tint(Color(hex: "5B9BD5"))
        .onInAppPurchaseCompletion { _, result in
            guard case .success(.success(let purchase)) = result, case .verified(let tx) = purchase else { return }
            await tx.finish()
            store.isPro = true
            dismiss()
            store.isPro = await PatoisPro.check()
        }
        #if os(macOS)
        .frame(width: 460, height: 620)
        #endif
    }
}

/// The Settings row: what Pro is, or that you have it.
struct PatoisProSection: View {
    var store: ContentStore
    @State private var showingPlans = false

    var body: some View {
        Section {
            if store.isPro {
                Label("You have Patois Pro", systemImage: "checkmark.seal.fill")
            } else {
                Button("Get Patois Pro") { showingPlans = true }
                    .accessibilityIdentifier("settingsPro")
                    .sheet(isPresented: $showingPlans) { PatoisProView(store: store) }   // on the button: on the Section it closes itself
            }
        } footer: {
            Text("Unlimited hearts, and a missed day never breaks your streak. Every lesson is free either way.")
        }
    }
}
