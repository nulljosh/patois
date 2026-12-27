import SwiftUI

struct CatalogView: View {
    static func shotLesson(in course: CoursePack) -> Lesson? {
        let lessons = course.units.flatMap(\.lessons)
        guard let type = UserDefaults.standard.string(forKey: "shotExercise") else { return lessons.first }
        return lessons.first { $0.exercises.contains { $0.type == type } }
    }

    var store: ContentStore
    var auth: AuthStore
    /// The one category listed below the tabs. Web parity: `selectedCategory` in js/lingo-app.js.
    @State private var selectedCategory = "languages"
    #if os(macOS)
    @State private var showingSettings = false
    #endif
    #if os(iOS)
    @State private var selectedSubject: Subject?
    #endif

    /// Deliberate order, matching the web app's default of `languages` first
    /// (js/lingo-app.js). Alphabetical sorting put `books` at the top, so a language
    /// app opened as a list of book summaries -- which is also what a reviewer saw.
    private static let categoryOrder = [
        "languages", "school", "math", "science", "programming", "computer_science", "engineering", "skills", "computers", "books",
    ]

    /// Short tab names, matching app/index.html. The catalog titles are headings such as "Choose a language".
    private static let tabNames = [
        "languages": "Languages", "school": "School", "math": "Math", "science": "Science",
        "programming": "Programming", "computer_science": "Computer Science",
        "engineering": "Engineering", "skills": "Skills",
    ]

    private func orderedCategoryKeys(_ catalog: Catalog) -> [String] {
        let known = CatalogView.categoryOrder.filter { catalog.categories[$0] != nil }
        let rest = catalog.categories.keys.filter { !CatalogView.categoryOrder.contains($0) }.sorted()
        return known + rest
    }

    /// Courses with a finished lesson, listed first. Web parity: `renderJumpBack` in js/lingo-app.js.
    private func startedSubjects(_ catalog: Catalog) -> [Subject] {
        let started = Set(store.progress.completedLessonIds.compactMap { $0.split(separator: ":").first.map(String.init) })
        return orderedCategoryKeys(catalog).flatMap { catalog.categories[$0]!.subjects }
            .filter { started.contains($0.id) }
    }

    var body: some View {
        #if os(iOS)
        // NavigationSplitView collapses to a plain stack on iPhone's compact width, so
        // this is a no-op there. On iPad it gives the catalog a persistent sidebar
        // instead of a full-width list with nothing beside it.
        NavigationSplitView {
            catalogList
                .navigationTitle("Patois")
                // No big app title on Home (Joshua, 2026-10-25): the list starts at the top, Settings is a tab.
                .toolbar(.hidden, for: .navigationBar)
                // Store screenshots: `-shotSubject spanish` opens that course on launch.
                .onChange(of: store.catalog != nil, initial: true) { _, ready in
                    guard ready, selectedSubject == nil, let id = UserDefaults.standard.string(forKey: "shotSubject") else { return }
                    selectedSubject = store.catalog?.categories.values.flatMap(\.subjects).first { $0.id == id }
                }
        } detail: {
            // The detail column needs its own stack. Without it, the course and lesson links push onto the
            // same stack as the sidebar selection, so Back jumped to the main list and left it unselectable.
            NavigationStack {
                if let selectedSubject {
                    if selectedSubject.notesPath != nil {
                        NotesView(store: store, subject: selectedSubject)
                    } else if UserDefaults.standard.bool(forKey: "shotLesson"), let course = store.loadCourse(selectedSubject),
                              let first = Self.shotLesson(in: course) {
                        // Store screenshots: `-shotLesson YES` with `-shotSubject` opens that course's first lesson,
                        // or with `-shotExercise match` the first lesson that has one, at that exercise.
                        LessonView(store: store, subjectId: selectedSubject.id, lesson: first, lang: course.lang)
                    } else {
                        UnitsView(store: store, subject: selectedSubject)
                    }
                } else {
                    ContentUnavailableView("Select a Subject", systemImage: "book.closed")
                }
            }
        }
        #else
        // Same two tabs as the iPhone, along the bottom of the window. The bar sits on the catalog's
        // root list, so an open course or lesson has the whole window and switching tabs never loses it.
        if showingSettings {
            NavigationStack { SettingsView(auth: auth, store: store) }
                .safeAreaInset(edge: .bottom, spacing: 0) { MacTabBar(showingSettings: $showingSettings) }
        } else {
            NavigationStack {
                catalogList
                    .navigationTitle("Patois")
                    .listStyle(.inset)
                    .safeAreaInset(edge: .bottom, spacing: 0) { MacTabBar(showingSettings: $showingSettings) }
            }
        }
        #endif
    }

    @ViewBuilder
    private var catalogList: some View {
        if let catalog = store.catalog {
            #if os(iOS)
            List(selection: $selectedSubject) {
                let started = startedSubjects(catalog)
                if !started.isEmpty {
                    Section("Jump back in") {
                        ForEach(started) { subject in
                            SubjectRow(subject: subject)
                                .tag(subject)
                        }
                    }
                }
                Section {
                    categoryTabs(catalog)
                        .selectionDisabled()
                }
                if let category = catalog.categories[selectedCategory] {
                    Section(category.title) {
                        ForEach(category.subjects) { subject in
                            SubjectRow(subject: subject)
                                .tag(subject)
                        }
                    }
                }
            }
            #else
            List {
                let started = startedSubjects(catalog)
                if !started.isEmpty {
                    Section("Jump back in") {
                        ForEach(started) { subjectLink($0) }
                    }
                }
                Section {
                    categoryTabs(catalog)
                }
                if let category = catalog.categories[selectedCategory] {
                    Section(category.title) {
                        ForEach(category.subjects) { subjectLink($0) }
                    }
                }
            }
            #endif
        } else {
            Text("Couldn't load catalog.")
        }
    }

    /// A row of category buttons, so Home shows one short list instead of every course at once.
    private func categoryTabs(_ catalog: Catalog) -> some View {
        ScrollView(.horizontal) {
            HStack(spacing: 8) {
                ForEach(orderedCategoryKeys(catalog), id: \.self) { key in
                    let on = key == selectedCategory
                    // The pill is the button's own label: padding put on from outside would not take a tap.
                    Button { selectedCategory = key } label: {
                        Text(Self.tabNames[key] ?? catalog.categories[key]!.title)
                            .font(.subheadline.weight(.medium))
                            .foregroundStyle(on ? Color.white : Color.primary)
                            .padding(.horizontal, 12)
                            .padding(.vertical, 8)
                            .background(on ? Color(hex: "2E6FC2") : Color.secondary.opacity(0.12), in: Capsule())
                            .frame(minHeight: 44)
                            .contentShape(Rectangle())
                    }
                        .buttonStyle(.plain)
                        .accessibilityAddTraits(on ? .isSelected : [])
                }
            }
        }
        // A mouse with no sideways scroll needs the bar to reach the last tabs.
        #if os(macOS)
        .scrollIndicators(.visible)
        .padding(.bottom, 4)
        #else
        .scrollIndicators(.hidden)
        #endif
        .listRowInsets(EdgeInsets(top: 4, leading: 8, bottom: 4, trailing: 8))
        .listRowBackground(Color.clear)
        .listRowSeparator(.hidden)
    }

    #if os(macOS)
    private func subjectLink(_ subject: Subject) -> some View {
        NavigationLink {
            if subject.notesPath != nil {
                NotesView(store: store, subject: subject)
            } else {
                UnitsView(store: store, subject: subject)
            }
        } label: {
            SubjectRow(subject: subject)
        }
    }
    #endif
}

#if os(macOS)
/// Learn and Settings along the bottom of the Mac window, in place of the old gear in the toolbar.
private struct MacTabBar: View {
    @Binding var showingSettings: Bool

    var body: some View {
        HStack(spacing: 8) {
            tab("Learn", "book.fill", on: !showingSettings) { showingSettings = false }
                .keyboardShortcut("1")
            tab("Settings", "gearshape", on: showingSettings) { showingSettings = true }
                .keyboardShortcut(",")
                .accessibilityIdentifier("settingsButton")
        }
        .padding(.vertical, 6)
        .frame(maxWidth: .infinity)
        .background(.bar)
        .overlay(alignment: .top) { Divider() }
    }

    private func tab(_ title: String, _ icon: String, on: Bool, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            VStack(spacing: 2) {
                Image(systemName: icon).font(.system(size: 17))
                Text(title).font(.caption)
            }
            .frame(width: 96, height: 44)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .foregroundStyle(on ? AnyShapeStyle(.tint) : AnyShapeStyle(.secondary))
        .accessibilityAddTraits(on ? .isSelected : [])
    }
}
#endif

/// Bottom tab bar wrapping Catalog + Settings on iOS. The Mac draws its own (MacTabBar above).
struct RootTabView: View {
    var store: ContentStore
    var auth: AuthStore

    var body: some View {
        TabView {
            CatalogView(store: store, auth: auth)
                .tabItem { Label("Learn", systemImage: "book.fill") }
            NavigationStack {
                SettingsView(auth: auth, store: store)
            }
            .tabItem { Label("Settings", systemImage: "gearshape") }
        }
    }
}

private struct SubjectRow: View {
    let subject: Subject

    // ponytail: Mac rows carry their own metrics — the iOS sizes read cramped and
    // touch-targeted in a desktop window. Tune here, not by forking the whole view.
    #if os(macOS)
    private static let iconSize: CGFloat = 26
    private static let iconTextGap: CGFloat = 10
    private static let rowPadding: CGFloat = 7
    private static let titleFont: Font = .system(.footnote, weight: .medium)
    private static let subtitleFont: Font = .system(size: 11)
    #else
    private static let iconSize: CGFloat = 32
    private static let iconTextGap: CGFloat = 12
    private static let rowPadding: CGFloat = 2
    private static let titleFont: Font = .body.weight(.medium)
    private static let subtitleFont: Font = .caption
    #endif

    var body: some View {
        HStack(spacing: Self.iconTextGap) {
            icon
            VStack(alignment: .leading, spacing: 2) {
                Text(subject.name)
                    .font(Self.titleFont)
                Text(subject.level.capitalized)
                    .font(Self.subtitleFont)
                    .foregroundStyle(.secondary)
            }
        }
        .padding(.vertical, Self.rowPadding)
    }

    private var icon: some View {
        Group {
            // Languages show their code (ES, FR): most of them shared the same globe. Web parity: subjectIcon.
            if let code = subject.lang?.split(separator: "-").first {
                Text(code.uppercased())
                    .font(.system(size: Self.iconSize * 0.4, weight: .bold))
                    .accessibilityHidden(true)
            } else {
                Image(systemName: sfSymbol(for: subject.icon))
                    .font(.system(size: Self.iconSize * 0.5))
            }
        }
        .foregroundStyle(.white)
        .frame(width: Self.iconSize, height: Self.iconSize)
        .background(Color(hex: "5B9BD5"))
        .clipShape(RoundedRectangle(cornerRadius: Self.iconSize * 0.25, style: .continuous))
    }

    private func sfSymbol(for faIcon: String) -> String {
        let key = faIcon.components(separatedBy: " ").last?.replacingOccurrences(of: "fa-", with: "") ?? ""
        let map: [String: String] = [
            "book": "book.fill", "book-open": "book",
            "chalkboard-user": "graduationcap.fill",
            "atom": "staroflife.fill", "chess": "crown.fill",
            "computer": "desktopcomputer", "database": "cylinder.fill",
            "dna": "staroflife.fill", "draw-polygon": "pentagon.fill",
            "earth-africa": "globe.europe.africa.fill",
            "earth-americas": "globe.americas.fill",
            "earth-asia": "globe.asia.australia.fill",
            "earth-europe": "globe.europe.africa.fill",
            "flask": "flask.fill", "globe": "globe",
            "guitar": "guitars", "heart-pulse": "waveform.path.ecg",
            "infinity": "infinity", "landmark": "building.columns.fill",
            "language": "character.bubble.fill", "microchip": "cpu.fill",
            "music": "music.note", "chart-bar": "chart.bar.fill",
            "pizza-slice": "fork.knife", "plus": "plus.circle.fill",
            "puzzle-piece": "puzzlepiece.fill",
            "satellite": "antenna.radiowaves.left.and.right",
            "superscript": "x.squareroot", "table-cells": "tablecells.fill",
            "wave-square": "waveform", "golang": "chevron.left.forwardslash.chevron.right",
            "java": "curlybraces", "js": "curlybraces",
            "python": "curlybraces", "rust": "curlybraces",
        ]
        return map[key] ?? "book.fill"
    }
}
