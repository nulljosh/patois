import Foundation
import WatchConnectivity

/// The last snapshot the iPhone sent, kept for when the phone is away.
final class PhoneStore: NSObject, ObservableObject, WCSessionDelegate, @unchecked Sendable {
    @Published var snapshot: WatchSnapshot?

    override init() {
        super.init()
        // Screenshots and the landing page: sample progress, no phone needed.
        if ProcessInfo.processInfo.arguments.contains("-demo") {
            snapshot = WatchSnapshot(streak: 12, xp: 840, hearts: 5, due: 3, cards: [
                .init(question: "How do you say \"good morning\"?", answer: "Bonjour"),
                .init(question: "How do you say \"thank you\"?", answer: "Merci"),
            ])
            return
        }
        if let data = UserDefaults.standard.data(forKey: "snapshot") {
            snapshot = try? JSONDecoder().decode(WatchSnapshot.self, from: data)
        }
        WCSession.default.delegate = self
        WCSession.default.activate()
    }

    private func take(_ context: [String: Any]) {
        guard let data = context["snapshot"] as? Data, let new = try? JSONDecoder().decode(WatchSnapshot.self, from: data) else { return }
        UserDefaults.standard.set(data, forKey: "snapshot")
        DispatchQueue.main.async { self.snapshot = new }
    }

    func session(_ session: WCSession, didReceiveApplicationContext applicationContext: [String: Any]) {
        take(applicationContext)
    }

    func session(_ session: WCSession, activationDidCompleteWith activationState: WCSessionActivationState, error: Error?) {
        take(session.receivedApplicationContext)
    }
}
