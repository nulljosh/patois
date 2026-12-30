import SwiftUI

struct StreakView: View {
    let snapshot: WatchSnapshot?

    var body: some View {
        if let snapshot {
            VStack(spacing: 6) {
                Text("\(snapshot.streak)")
                    .font(.system(size: 46, weight: .bold, design: .rounded))
                    .foregroundStyle(.orange)
                Text("day streak")
                    .font(.caption2)
                    .foregroundStyle(.secondary)
                HStack(spacing: 18) {
                    Label("\(snapshot.xp)", systemImage: "bolt.fill").foregroundStyle(.yellow)
                    Label("\(snapshot.hearts)", systemImage: "heart.fill").foregroundStyle(.red)
                }
                .font(.headline)
                Text(snapshot.due > 0 ? "\(snapshot.due) reviews due" : "All caught up")
                    .font(.caption2)
                    .foregroundStyle(.secondary)
            }
        } else {
            Text("Open Patois on your iPhone to see your streak here.")
                .multilineTextAlignment(.center)
                .foregroundStyle(.secondary)
                .padding()
        }
    }
}
