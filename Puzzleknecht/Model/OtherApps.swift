import Foundation

/// Weitere Apps desselben Entwicklers, unaufdringlich in den Einstellungen.
struct OtherApp: Identifiable, Sendable {
    let id: String
    let name: String
    let subtitle: LocalizedStringResource
    /// Bildsatz im Asset-Katalog
    let icon: String
    /// App-Store-Kennung (Zahl hinter „id“); ohne Kennung und ohne `page` erscheint die App nicht
    let appStoreID: String?
    /// Projektseite für Apps, die es nicht im App Store gibt
    var page: String?

    var url: URL? { (appStoreID.map { "https://apps.apple.com/app/id\($0)" } ?? page).flatMap(URL.init(string:)) }

    static let all: [OtherApp] = [
        OtherApp(id: "wortuhr", name: "Wortuhr", subtitle: "Die Uhrzeit in Worten, für iPhone, iPad und Mac",
                 icon: "AppWortuhr", appStoreID: "6826591590"),
        OtherApp(id: "creepsmash", name: "CreepSmash", subtitle: "Tower Defense für 1 bis 4 Spieler",
                 icon: "AppCreepSmash", appStoreID: "6825708987"),
        OtherApp(id: "appmeister", name: "Appmeister", subtitle: "Updates für alle Apps auf dem Mac",
                 icon: "AppAppmeister", appStoreID: nil, page: "https://github.com/Diavolezza/Appmeister"),
    ]

    static var available: [OtherApp] { all.filter { $0.url != nil } }
}
