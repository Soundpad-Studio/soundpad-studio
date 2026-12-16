import SwiftUI
import AppKit
import Combine
import MediaPlayer
import UniformTypeIdentifiers

struct AudioDeviceItem: Codable, Identifiable, Hashable {
    let index: Int
    let name: String
    let channels: Int
    var id: Int { index }

    init(index: Int = 0, name: String = "", channels: Int = 2) {
        self.index = index
        self.name = name
        self.channels = channels
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        index = try c.decodeIfPresent(Int.self, forKey: .index) ?? 0
        name = try c.decodeIfPresent(String.self, forKey: .name) ?? "Device"
        channels = try c.decodeIfPresent(Int.self, forKey: .channels) ?? 2
    }
}

struct DeviceList: Codable {
    let inputs: [AudioDeviceItem]
    let outputs: [AudioDeviceItem]

    init(inputs: [AudioDeviceItem] = [], outputs: [AudioDeviceItem] = []) {
        self.inputs = inputs
        self.outputs = outputs
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        inputs = try c.decodeIfPresent([AudioDeviceItem].self, forKey: .inputs) ?? []
        outputs = try c.decodeIfPresent([AudioDeviceItem].self, forKey: .outputs) ?? []
    }
}

struct AudioLevels: Codable {
    let ear: Double
    let send: Double
    let music: Double

    init(ear: Double = 0, send: Double = 0, music: Double = 0) {
        self.ear = ear
        self.send = send
        self.music = music
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        ear = try c.decodeIfPresent(Double.self, forKey: .ear) ?? 0.0
        send = try c.decodeIfPresent(Double.self, forKey: .send) ?? 0.0
        music = try c.decodeIfPresent(Double.self, forKey: .music) ?? 0.0
    }
}

struct TrackItem: Codable, Identifiable, Hashable {
    let id: String
    let uri: String?
    let title: String
    let artist: String
    let duration: Double
    let art: String
    let url: String

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        let decodedTitle = try c.decodeIfPresent(String.self, forKey: .title) ?? ""
        title = decodedTitle
        id = try c.decodeIfPresent(String.self, forKey: .id) ?? decodedTitle
        uri = try c.decodeIfPresent(String.self, forKey: .uri)
        artist = try c.decodeIfPresent(String.self, forKey: .artist) ?? ""
        duration = try c.decodeIfPresent(Double.self, forKey: .duration) ?? 0.0
        art = try c.decodeIfPresent(String.self, forKey: .art) ?? ""
        url = try c.decodeIfPresent(String.self, forKey: .url) ?? ""
    }
}

struct ActivePlaylistInfo: Codable {
    let id: String?
    let name: String?
    let art: String?
    let count: Int?
}

struct UpdateInfo: Codable {
    let current: String
    let latest: String
    let update_available: Bool
    let release_url: String
    let checking: Bool
    let updating: Bool
    let message: String

    init(current: String = "1.7.1", latest: String = "1.7.1", update_available: Bool = false, release_url: String = "https://github.com/Soundpad-Studio/soundpad-studio/releases/latest", checking: Bool = false, updating: Bool = false, message: String = "") {
        self.current = current
        self.latest = latest
        self.update_available = update_available
        self.release_url = release_url
        self.checking = checking
        self.updating = updating
        self.message = message
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        current = (try? c.decodeIfPresent(String.self, forKey: .current)) ?? "1.7.1"
        latest = (try? c.decodeIfPresent(String.self, forKey: .latest)) ?? current
        update_available = (try? c.decodeIfPresent(Bool.self, forKey: .update_available)) ?? false
        release_url = (try? c.decodeIfPresent(String.self, forKey: .release_url)) ?? "https://github.com/Soundpad-Studio/soundpad-studio/releases/latest"
        checking = (try? c.decodeIfPresent(Bool.self, forKey: .checking)) ?? false
        updating = (try? c.decodeIfPresent(Bool.self, forKey: .updating)) ?? false
        message = (try? c.decodeIfPresent(String.self, forKey: .message)) ?? ""
    }
}

struct PlaylistItem: Codable, Identifiable, Hashable {
    let id: String
    let name: String
    let owner: String?
    let count: Int
    let art: String

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        let decodedName = try c.decodeIfPresent(String.self, forKey: .name) ?? "Playlist"
        name = decodedName
        id = try c.decodeIfPresent(String.self, forKey: .id) ?? decodedName
        owner = try c.decodeIfPresent(String.self, forKey: .owner)
        count = try c.decodeIfPresent(Int.self, forKey: .count) ?? 0
        art = try c.decodeIfPresent(String.self, forKey: .art) ?? ""
    }
}

struct StudioState: Codable {
    let devices: DeviceList
    var version: String
    var update_info: UpdateInfo
    var mic_device: Int
    var bh_device: Int
    var out_device: Int
    var send_device: Int
    var send_enabled: Bool
    var mic_gain: Double
    var bh_gain: Double
    var pad_gain: Double
    var pad_pitch: Double
    var music_gain: Double
    var dc_music_gain: Double
    var live_follow: Bool
    var autoplay_next: Bool
    var shuffle_mode: Bool
    var noise_gate: Double?
    var limiter_enabled: Bool?
    var engine_logs: String?
    var spotify_configured: Bool
    var virtual_cable_found: Bool
    var spotify_client_id_hint: String
    var spotify_redirect_uri: String
    var sheekbot_configured: Bool
    var sheekbot_token_hint: String
    var sheekbot_base_url: String
    var sheekbot_status: String
    var sheekbot_enabled: Bool
    var sheekbot_fx_duration: Double
    var view_mode: String
    var active_playlist: ActivePlaylistInfo?
    var overlap: Bool
    var loops: [String: Bool]
    var hotkeys: [String: String]
    var labels: [String: String]
    var pad_images: [String: String]
    var stop_hotkey: String
    var mic_fx_preset: String
    var mic_reverb: Double
    var mic_pitch_semi: Double
    var mic_drive: Double
    var mic_robot: Double
    var mic_bitcrush: Double
    var mic_echo: Double
    var mic_chorus: Double
    var mic_autotune: Double
    var mic_monitor: Bool
    var music_fx_preset: String
    var music_pitch_semi: Double
    var music_reverb: Double
    var music_bass: Double
    var music_lowpass: Double
    var music_8d: Double
    var deck_b_gain: Double
    var deck_b_pitch_semi: Double
    var deck_b_mode: String
    var crossfader: Double
    var deck_a_ear: Bool
    var deck_a_send: Bool
    var deck_b_ear: Bool
    var deck_b_send: Bool
    var deck_a_cue: Double
    var deck_b_cue: Double
    var deck_b_title: String
    var deck_b_artist: String
    var deck_b_art: String
    var deck_b_duration: Double
    var deck_b_pos: Double
    var deck_b_paused: Bool
    var deck_b_status: String
    var recording_active: Bool
    var recording_seconds: Double
    var recording_format: String
    var recording_status: String
    var last_recording_path: String
    var video_export_active: Bool
    var video_export_progress: Double
    var video_export_status: String
    var last_video_path: String
    var automix_active: Bool
    var automix_status: String
    var config_backup: String
    var changelog_md: String
    var has_pedalboard: Bool
    var sounds: [String]
    var durations: [String: Double]
    var playing: [String]
    var playing_progress: [String: Double]
    var status: String
    var music_status: String
    var current_track: String
    var current_artist: String
    var current_art: String
    var current_duration: Double
    var current_pos: Double
    var music_paused: Bool
    var active_list_title: String
    var search_results: [TrackItem]
    var queue: [TrackItem]
    var playlists: [PlaylistItem]
    var levels: AudioLevels

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        devices = (try? c.decodeIfPresent(DeviceList.self, forKey: .devices)) ?? DeviceList()
        version = (try? c.decodeIfPresent(String.self, forKey: .version)) ?? "1.7.1"
        update_info = (try? c.decodeIfPresent(UpdateInfo.self, forKey: .update_info)) ?? UpdateInfo()
        mic_device = (try? c.decodeIfPresent(Int.self, forKey: .mic_device)) ?? 7
        bh_device = (try? c.decodeIfPresent(Int.self, forKey: .bh_device)) ?? 6
        out_device = (try? c.decodeIfPresent(Int.self, forKey: .out_device)) ?? 1
        send_device = (try? c.decodeIfPresent(Int.self, forKey: .send_device)) ?? 5
        send_enabled = (try? c.decodeIfPresent(Bool.self, forKey: .send_enabled)) ?? true
        mic_gain = (try? c.decodeIfPresent(Double.self, forKey: .mic_gain)) ?? 0.85
        bh_gain = (try? c.decodeIfPresent(Double.self, forKey: .bh_gain)) ?? 0.85
        pad_gain = (try? c.decodeIfPresent(Double.self, forKey: .pad_gain)) ?? 1.0
        pad_pitch = (try? c.decodeIfPresent(Double.self, forKey: .pad_pitch)) ?? 1.0
        music_gain = (try? c.decodeIfPresent(Double.self, forKey: .music_gain)) ?? 0.75
        dc_music_gain = (try? c.decodeIfPresent(Double.self, forKey: .dc_music_gain)) ?? 0.75
        live_follow = (try? c.decodeIfPresent(Bool.self, forKey: .live_follow)) ?? false
        autoplay_next = (try? c.decodeIfPresent(Bool.self, forKey: .autoplay_next)) ?? true
        shuffle_mode = (try? c.decodeIfPresent(Bool.self, forKey: .shuffle_mode)) ?? false
        noise_gate = try? c.decodeIfPresent(Double.self, forKey: .noise_gate)
        limiter_enabled = try? c.decodeIfPresent(Bool.self, forKey: .limiter_enabled)
        engine_logs = try? c.decodeIfPresent(String.self, forKey: .engine_logs)
        spotify_configured = (try? c.decodeIfPresent(Bool.self, forKey: .spotify_configured)) ?? false
        virtual_cable_found = (try? c.decodeIfPresent(Bool.self, forKey: .virtual_cable_found)) ?? false
        spotify_client_id_hint = (try? c.decodeIfPresent(String.self, forKey: .spotify_client_id_hint)) ?? ""
        spotify_redirect_uri = (try? c.decodeIfPresent(String.self, forKey: .spotify_redirect_uri)) ?? "http://127.0.0.1:8888/callback"
        sheekbot_configured = (try? c.decodeIfPresent(Bool.self, forKey: .sheekbot_configured)) ?? false
        sheekbot_token_hint = (try? c.decodeIfPresent(String.self, forKey: .sheekbot_token_hint)) ?? ""
        sheekbot_base_url = (try? c.decodeIfPresent(String.self, forKey: .sheekbot_base_url)) ?? "https://sheekbot.com"
        sheekbot_status = (try? c.decodeIfPresent(String.self, forKey: .sheekbot_status)) ?? ""
        sheekbot_enabled = (try? c.decodeIfPresent(Bool.self, forKey: .sheekbot_enabled)) ?? false
        sheekbot_fx_duration = (try? c.decodeIfPresent(Double.self, forKey: .sheekbot_fx_duration)) ?? 15.0
        view_mode = (try? c.decodeIfPresent(String.self, forKey: .view_mode)) ?? "tracks"
        active_playlist = try? c.decodeIfPresent(ActivePlaylistInfo.self, forKey: .active_playlist)
        overlap = (try? c.decodeIfPresent(Bool.self, forKey: .overlap)) ?? true
        loops = (try? c.decodeIfPresent([String: Bool].self, forKey: .loops)) ?? [:]
        hotkeys = (try? c.decodeIfPresent([String: String].self, forKey: .hotkeys)) ?? [:]
        labels = (try? c.decodeIfPresent([String: String].self, forKey: .labels)) ?? [:]
        pad_images = (try? c.decodeIfPresent([String: String].self, forKey: .pad_images)) ?? [:]
        stop_hotkey = (try? c.decodeIfPresent(String.self, forKey: .stop_hotkey)) ?? ""
        mic_fx_preset = (try? c.decodeIfPresent(String.self, forKey: .mic_fx_preset)) ?? "clean"
        mic_reverb = (try? c.decodeIfPresent(Double.self, forKey: .mic_reverb)) ?? 0.0
        mic_pitch_semi = (try? c.decodeIfPresent(Double.self, forKey: .mic_pitch_semi)) ?? 0.0
        mic_drive = (try? c.decodeIfPresent(Double.self, forKey: .mic_drive)) ?? 0.0
        mic_robot = (try? c.decodeIfPresent(Double.self, forKey: .mic_robot)) ?? 0.0
        mic_bitcrush = (try? c.decodeIfPresent(Double.self, forKey: .mic_bitcrush)) ?? 0.0
        mic_echo = (try? c.decodeIfPresent(Double.self, forKey: .mic_echo)) ?? 0.0
        mic_chorus = (try? c.decodeIfPresent(Double.self, forKey: .mic_chorus)) ?? 0.0
        mic_autotune = (try? c.decodeIfPresent(Double.self, forKey: .mic_autotune)) ?? 0.0
        mic_monitor = (try? c.decodeIfPresent(Bool.self, forKey: .mic_monitor)) ?? false
        music_fx_preset = (try? c.decodeIfPresent(String.self, forKey: .music_fx_preset)) ?? "clean"
        music_pitch_semi = (try? c.decodeIfPresent(Double.self, forKey: .music_pitch_semi)) ?? 0.0
        music_reverb = (try? c.decodeIfPresent(Double.self, forKey: .music_reverb)) ?? 0.0
        music_bass = (try? c.decodeIfPresent(Double.self, forKey: .music_bass)) ?? 0.0
        music_lowpass = (try? c.decodeIfPresent(Double.self, forKey: .music_lowpass)) ?? 0.0
        music_8d = (try? c.decodeIfPresent(Double.self, forKey: .music_8d)) ?? 0.0
        deck_b_gain = (try? c.decodeIfPresent(Double.self, forKey: .deck_b_gain)) ?? 0.85
        deck_b_pitch_semi = (try? c.decodeIfPresent(Double.self, forKey: .deck_b_pitch_semi)) ?? 0.0
        deck_b_mode = (try? c.decodeIfPresent(String.self, forKey: .deck_b_mode)) ?? "full"
        crossfader = (try? c.decodeIfPresent(Double.self, forKey: .crossfader)) ?? 0.5
        deck_a_ear = (try? c.decodeIfPresent(Bool.self, forKey: .deck_a_ear)) ?? true
        deck_a_send = (try? c.decodeIfPresent(Bool.self, forKey: .deck_a_send)) ?? true
        deck_b_ear = (try? c.decodeIfPresent(Bool.self, forKey: .deck_b_ear)) ?? true
        deck_b_send = (try? c.decodeIfPresent(Bool.self, forKey: .deck_b_send)) ?? false
        deck_a_cue = (try? c.decodeIfPresent(Double.self, forKey: .deck_a_cue)) ?? 0.0
        deck_b_cue = (try? c.decodeIfPresent(Double.self, forKey: .deck_b_cue)) ?? 0.0
        deck_b_title = (try? c.decodeIfPresent(String.self, forKey: .deck_b_title)) ?? ""
        deck_b_artist = (try? c.decodeIfPresent(String.self, forKey: .deck_b_artist)) ?? ""
        deck_b_art = (try? c.decodeIfPresent(String.self, forKey: .deck_b_art)) ?? ""
        deck_b_duration = (try? c.decodeIfPresent(Double.self, forKey: .deck_b_duration)) ?? 0.0
        deck_b_pos = (try? c.decodeIfPresent(Double.self, forKey: .deck_b_pos)) ?? 0.0
        deck_b_paused = (try? c.decodeIfPresent(Bool.self, forKey: .deck_b_paused)) ?? false
        deck_b_status = (try? c.decodeIfPresent(String.self, forKey: .deck_b_status)) ?? "Ready"
        recording_active = (try? c.decodeIfPresent(Bool.self, forKey: .recording_active)) ?? false
        recording_seconds = (try? c.decodeIfPresent(Double.self, forKey: .recording_seconds)) ?? 0.0
        recording_format = (try? c.decodeIfPresent(String.self, forKey: .recording_format)) ?? "wav"
        recording_status = (try? c.decodeIfPresent(String.self, forKey: .recording_status)) ?? ""
        last_recording_path = (try? c.decodeIfPresent(String.self, forKey: .last_recording_path)) ?? ""
        video_export_active = (try? c.decodeIfPresent(Bool.self, forKey: .video_export_active)) ?? false
        video_export_progress = (try? c.decodeIfPresent(Double.self, forKey: .video_export_progress)) ?? 0.0
        video_export_status = (try? c.decodeIfPresent(String.self, forKey: .video_export_status)) ?? ""
        last_video_path = (try? c.decodeIfPresent(String.self, forKey: .last_video_path)) ?? ""
        automix_active = (try? c.decodeIfPresent(Bool.self, forKey: .automix_active)) ?? false
        automix_status = (try? c.decodeIfPresent(String.self, forKey: .automix_status)) ?? ""
        config_backup = (try? c.decodeIfPresent(String.self, forKey: .config_backup)) ?? ""
        changelog_md = (try? c.decodeIfPresent(String.self, forKey: .changelog_md)) ?? ""
        has_pedalboard = (try? c.decodeIfPresent(Bool.self, forKey: .has_pedalboard)) ?? false
        sounds = (try? c.decodeIfPresent([String].self, forKey: .sounds)) ?? []
        durations = (try? c.decodeIfPresent([String: Double].self, forKey: .durations)) ?? [:]
        playing = (try? c.decodeIfPresent([String].self, forKey: .playing)) ?? []
        playing_progress = (try? c.decodeIfPresent([String: Double].self, forKey: .playing_progress)) ?? [:]
        status = (try? c.decodeIfPresent(String.self, forKey: .status)) ?? "Active"
        music_status = (try? c.decodeIfPresent(String.self, forKey: .music_status)) ?? "Ready"
        current_track = (try? c.decodeIfPresent(String.self, forKey: .current_track)) ?? ""
        current_artist = (try? c.decodeIfPresent(String.self, forKey: .current_artist)) ?? ""
        current_art = (try? c.decodeIfPresent(String.self, forKey: .current_art)) ?? ""
        current_duration = (try? c.decodeIfPresent(Double.self, forKey: .current_duration)) ?? 0.0
        current_pos = (try? c.decodeIfPresent(Double.self, forKey: .current_pos)) ?? 0.0
        music_paused = (try? c.decodeIfPresent(Bool.self, forKey: .music_paused)) ?? false
        active_list_title = (try? c.decodeIfPresent(String.self, forKey: .active_list_title)) ?? "Search / List"
        search_results = (try? c.decodeIfPresent([TrackItem].self, forKey: .search_results)) ?? []
        queue = (try? c.decodeIfPresent([TrackItem].self, forKey: .queue)) ?? []
        playlists = (try? c.decodeIfPresent([PlaylistItem].self, forKey: .playlists)) ?? []
        levels = (try? c.decodeIfPresent(AudioLevels.self, forKey: .levels)) ?? AudioLevels()
    }
}

// SOUNDPAD_PORT yalnızca test için: çalışan stüdyoya dokunmadan ikinci bir motor açar.
let enginePort = Int(ProcessInfo.processInfo.environment["SOUNDPAD_PORT"] ?? "") ?? 18492

/// Motorun aranacağı klasörler: uygulamanın yanı, build.sh'ın yazdığı kurulum klasörü, ~/soundpad.
func engineCandidateDirs() -> [String] {
    var app = Bundle.main.bundleURL
    // İndirilen uygulamayı macOS rastgele salt okunur bir yoldan açar (App Translocation); gerçek yerini sor.
    typealias OriginalPath = @convention(c) (CFURL, UnsafeMutablePointer<Unmanaged<CFError>?>?) -> Unmanaged<CFURL>?
    if let lib = dlopen("/System/Library/Frameworks/Security.framework/Security", RTLD_LAZY),
       let sym = dlsym(lib, "SecTranslocateCreateOriginalPathForURL"),
       let real = unsafeBitCast(sym, to: OriginalPath.self)(app as CFURL, nil) {
        app = real.takeRetainedValue() as URL
    }
    let installed = Bundle.main.object(forInfoDictionaryKey: "SoundpadEngineDir") as? String
    let home = FileManager.default.homeDirectoryForCurrentUser.path
    var dirs: [String] = []
    for dir in [app.deletingLastPathComponent().path, installed ?? "", home + "/soundpad"] where !dir.isEmpty && !dirs.contains(dir) {
        dirs.append(dir)
    }
    return dirs
}

final class StudioStore: ObservableObject {
    @Published var state: StudioState?
    @Published var soundSearch: String = ""
    @Published var musicQuery: String = ""
    @Published var listFilterQuery: String = ""
    @Published var showSettings: Bool = false
    @Published var showPatchNotes: Bool = false
    @Published var deckBQuery: String = ""
    @Published var deckBGain: Double = 0.85
    @Published var deckBPitchSemi: Double = 0.0
    @Published var crossfader: Double = 0.5
    @Published var deckBSeekDraft: Double = 0.0
    @Published var deckATimeJump: String = ""
    @Published var deckBTimeJump: String = ""
    @Published var isDeckADropTargeted: Bool = false
    @Published var isDeckBDropTargeted: Bool = false
    @Published var isMixMode: Bool = false
    @Published var recordFormat: String = "mp3"
    @Published var videoAspect: String = "vertical"
    @Published var recordIncludeMic: Bool = false
    @Published var smartMixA: String = ""
    @Published var smartMixB: String = ""
    @Published var smartMixFade: String = "6"
    @Published var settingsTab: String = "audio"
    @Published var sheekbotTokenDraft: String = ""
    @Published var sheekbotBaseURLDraft: String = "https://sheekbot.com"
    @Published var deckAFlipped: Bool = false
    @Published var deckACoinSpinDeg: Double = 0.0
    @Published var deckBFlipped: Bool = false
    @Published var mainTab: String = "music"
    @Published var showLibraryDrawer: Bool = false
    @Published var overlayCopied: Bool = false
    @Published var overlayPos: String = "tl"
    @Published var overlayX: Double = 22.0
    @Published var overlayY: Double = 82.0
    @Published var overlayResW: String = "1920"
    @Published var overlayResH: String = "1080"
    @Published var overlayScale: Double = 1.0
    @Published var overlayLayout: String = "card"
    @Published var overlayAccent: String = "auto"
    @Published var overlayTheme: String = "glass"
    @Published var overlayFont: String = "system"
    @Published var overlayAlpha: Double = 0.78
    @Published var overlayRadius: Double = 22.0
    @Published var overlayShowVinyl: Bool = true
    @Published var overlayShowSpec: Bool = true
    @Published var overlayShowProg: Bool = true
    @Published var overlayBounce: Bool = true
    @Published var overlayAlwaysShow: Bool = false
    @Published var overlayElNp: Bool = true
    @Published var overlayElFx: Bool = true
    @Published var overlayElPad: Bool = false
    @Published var overlayElVis: Bool = false
    @Published var overlayFxX: Double = 18.0
    @Published var overlayFxY: Double = 14.0
    @Published var overlayPadX: Double = 80.0
    @Published var overlayPadY: Double = 16.0
    @Published var overlayVisX: Double = 50.0
    @Published var overlayVisY: Double = 90.0
    @Published var overlaySelectedEl: String = "np"
    @Published var overlayShowStyleBar: Bool = false

    func buildOverlayURL(previewDark: Bool = false) -> String {
        var qs: [String] = [
            String(format: "x=%.1f", overlayX),
            String(format: "y=%.1f", overlayY),
        ]
        if !overlayElNp { qs.append("np=0") }
        if overlayElFx {
            qs.append("fx=1")
            qs.append(String(format: "fx_x=%.1f", overlayFxX))
            qs.append(String(format: "fx_y=%.1f", overlayFxY))
        }
        if overlayElPad {
            qs.append("pad=1")
            qs.append(String(format: "pad_x=%.1f", overlayPadX))
            qs.append(String(format: "pad_y=%.1f", overlayPadY))
        }
        if overlayElVis {
            qs.append("vis=1")
            qs.append(String(format: "vis_x=%.1f", overlayVisX))
            qs.append(String(format: "vis_y=%.1f", overlayVisY))
        }
        if abs(overlayScale - 1.0) > 0.04 { qs.append(String(format: "scale=%.2f", overlayScale)) }
        if overlayLayout != "card" { qs.append("layout=\(overlayLayout)") }
        if overlayAccent != "auto" { qs.append("accent=\(overlayAccent)") }
        if overlayTheme != "glass" { qs.append("theme=\(overlayTheme)") }
        if overlayFont != "system" { qs.append("font=\(overlayFont)") }
        if abs(overlayAlpha - 0.78) > 0.03 { qs.append(String(format: "alpha=%.2f", overlayAlpha)) }
        if abs(overlayRadius - 22.0) > 0.5 { qs.append("radius=\(Int(round(overlayRadius)))") }
        if !overlayShowVinyl { qs.append("vinyl=0") }
        if !overlayShowSpec { qs.append("spec=0") }
        if !overlayShowProg { qs.append("prog=0") }
        if !overlayBounce { qs.append("bounce=0") }
        if overlayAlwaysShow || previewDark { qs.append("always=1") }
        if previewDark { qs.append("bg=dark") }
        return "http://127.0.0.1:\(enginePort)/overlay?\(qs.joined(separator: "&"))"
    }

    func parseTimestamp(_ raw: String) -> Double? {
        let s = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !s.isEmpty else { return nil }
        if s.contains(":") {
            let parts = s.split(separator: ":").compactMap { Double($0) }
            if parts.count == 2 { return max(0, parts[0] * 60 + parts[1]) }
            if parts.count == 3 { return max(0, parts[0] * 3600 + parts[1] * 60 + parts[2]) }
            return nil
        }
        return Double(s).map { max(0, $0) }
    }

    func handleTrackDrop(_ providers: [NSItemProvider], endpoint: String) -> Bool {
        guard let provider = providers.first(where: { $0.canLoadObject(ofClass: NSString.self) }) else { return false }
        _ = provider.loadObject(ofClass: NSString.self) { [weak self] obj, _ in
            guard let self = self,
                  let str = obj as? String,
                  let data = str.data(using: .utf8),
                  let dict = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return }
            DispatchQueue.main.async {
                self.post(endpoint, payload: dict)
            }
        }
        return true
    }
    @AppStorage("app_lang") var appLang: String = "en"
    func tr(_ en: String, _ tr: String) -> String { appLang == "tr" ? tr : en }
    func trPreset(_ id: String, _ fallback: String) -> String {
        if appLang == "tr" { return fallback }
        switch id {
        case "clean": return "Clean"
        case "studio_reverb", "reverb": return "Studio Reverb"
        case "hamam": return "Bath Echo"
        case "radio": return "Police Radio"
        case "toaster": return "Toaster"
        case "robot": return "Robot"
        case "deep": return "Deep Voice"
        case "chipmunk": return "Chipmunk"
        case "demon": return "Demon"
        case "helium": return "Helium"
        case "cave": return "Cave"
        case "megaphone": return "Megaphone"
        case "alien": return "Alien"
        case "stadium": return "Stadium"
        case "darth_vader": return "Darth Vader"
        case "ghost": return "Ghost"
        case "telephone": return "Telephone"
        case "giant": return "Giant / Titan"
        case "cyberpunk": return "Cyberpunk"
        case "podcast": return "Podcast Pro"
        case "autotune": return "Auto-Tune"
        default: return fallback
        }
    }
    func trMusicPreset(_ id: String, _ fallback: String) -> String {
        if appLang == "tr" { return fallback }
        switch id {
        case "clean": return "Clean"
        case "slowed_reverb": return "Slowed + Reverb"
        case "nightcore": return "Nightcore"
        case "bass_boost": return "Bass Boost"
        case "underwater": return "Underwater"
        case "8d_audio": return "8D Audio"
        case "lofi_radio": return "Lo-Fi Radio"
        case "concert": return "Concert Hall"
        case "vaporwave": return "Vaporwave"
        case "club_outside": return "Outside Club"
        case "phaser_trip": return "Psychedelic"
        case "earrape_bass": return "Mega Bass"
        case "telephone_music": return "Vintage Phone"
        case "cathedral": return "Cathedral"
        default: return fallback
        }
    }
    func trStatus(_ raw: String) -> String {
        if appLang == "tr" { return raw }
        return raw
            .replacingOccurrences(of: "Aktif", with: "Active")
            .replacingOccurrences(of: "Kulak:", with: "Out:")
            .replacingOccurrences(of: "Gönder:", with: "Send:")
            .replacingOccurrences(of: "Kapalı", with: "Off")
            .replacingOccurrences(of: "Çalıyor • ", with: "Playing • ")
            .replacingOccurrences(of: "Arama / Liste", with: "Search / List")
            .replacingOccurrences(of: "Spotify Arama:", with: "Spotify Search:")
            .replacingOccurrences(of: "Arama:", with: "Search:")
            .replacingOccurrences(of: "ARAMA:", with: "SEARCH:")
            .replacingOccurrences(of: "Spotify Beğenilen Şarkılar", with: "Spotify Liked Songs")
            .replacingOccurrences(of: "Beğenilenler yüklendi", with: "Liked songs loaded")
            .replacingOccurrences(of: "playlist listelendi", with: "playlists loaded")
            .replacingOccurrences(of: "şarkı bulundu", with: "tracks found")
            .replacingOccurrences(of: "parça", with: "tracks")
            .replacingOccurrences(of: "Açılıyor:", with: "Opening:")
            .replacingOccurrences(of: "Spotify bağlı değil", with: "Spotify not connected")
            .replacingOccurrences(of: "Spotify duraklatıldı", with: "Spotify paused")
            .replacingOccurrences(of: "Playlist hatası", with: "Playlist error")
            .replacingOccurrences(of: "Ses akışı bulunamadı", with: "Audio stream not found")
            .replacingOccurrences(of: "Sıraya eklendi", with: "Added to queue")
            .replacingOccurrences(of: "Yeniden bağlanıyor:", with: "Reconnecting:")
            .replacingOccurrences(of: "Çıkış cihazı yeniden algılanıyor...", with: "Detecting audio output...")
            .replacingOccurrences(of: "SSE Canlı Bağlı", with: "SSE Live Connected")
            .replacingOccurrences(of: "SSE Canlı •", with: "SSE Live •")
            .replacingOccurrences(of: "SSE bağlanıyor...", with: "SSE connecting...")
            .replacingOccurrences(of: "Başka bağlantı devraldı (replaced)", with: "Replaced by another connection")
            .replacingOccurrences(of: "Geçersiz veya iptal edilmiş app token", with: "Invalid or revoked app token")
            .replacingOccurrences(of: "Bağlı değil", with: "Not connected")
            .replacingOccurrences(of: "Hazır", with: "Ready")
            .replacingOccurrences(of: "Kaydedildi:", with: "Saved:")
            .replacingOccurrences(of: "Kaydediliyor", with: "Recording")
            .replacingOccurrences(of: "MP3 dönüştürülüyor...", with: "Encoding MP3...")
            .replacingOccurrences(of: "Kayıt hatası:", with: "Recording error:")
            .replacingOccurrences(of: "Akıllı Mix Tamamlandı!", with: "Smart Mix Complete!")
            .replacingOccurrences(of: "Akıllı Mix:", with: "Smart Mix:")
            .replacingOccurrences(of: "Akıllı Mix için hem Deck A hem Deck B'de şarkı olmalı!", with: "Load tracks on both Deck A and Deck B for Smart Mix!")
            .replacingOccurrences(of: "Yumuşak Geçiş", with: "Smooth Fade")
            .replacingOccurrences(of: "Hazırlanıyor:", with: "Preparing:")
            .replacingOccurrences(of: "sonra Deck B giriyor...", with: "until Deck B drops...")
            .replacingOccurrences(of: "Auto-Mix durdu: listedeki hiçbir şarkı açılamadı.", with: "Auto-Mix stopped: no track in the list could be opened.")
            .replacingOccurrences(of: "Auto-Mix için listede en az 2 şarkı olmalı.", with: "Load at least 2 tracks for Auto-DJ.")
            .replacingOccurrences(of: "Bağlı değil", with: "Not connected")
            .replacingOccurrences(of: "Bağlandı (OK)", with: "Connected (OK)")
            .replacingOccurrences(of: "Geçersiz veya iptal edilmiş app token", with: "Invalid or revoked app token")
            .replacingOccurrences(of: "Endpoint henüz canlı değil", with: "Endpoint not live yet")
            .replacingOccurrences(of: "Bağlantı hatası:", with: "Connection error:")
    }
    func trUpdateMsg(_ raw: String) -> String {
        if appLang != "tr" { return raw }
        return raw
            .replacingOccurrences(of: "Up to date", with: "Güncel")
            .replacingOccurrences(of: "Update available:", with: "Yeni sürüm mevcut:")
            .replacingOccurrences(of: "Pulling latest code from GitHub...", with: "GitHub'dan son kod çekiliyor...")
            .replacingOccurrences(of: "Installing Python packages...", with: "Python paketleri kuruluyor...")
            .replacingOccurrences(of: "Update rolled back: Python packages could not be installed.", with: "Güncelleme geri alındı: Python paketleri kurulamadı.")
            .replacingOccurrences(of: "Recompiling macOS app...", with: "macOS uygulaması yeniden derleniyor...")
            .replacingOccurrences(of: "Updated! Restarting engine...", with: "Güncellendi! Motor yeniden başlatılıyor...")
            .replacingOccurrences(of: "Open GitHub Releases to download latest ZIP.", with: "Son ZIP paketini indirmek için GitHub Releases sayfasını açın.")
            .replacingOccurrences(of: "Check failed:", with: "Kontrol hatası:")
    }
    @Published var engineConnected: Bool = false
    @Published var isSearchingMusic: Bool = false

    @Published var micGain: Double = 0.85
    @Published var earMusicGain: Double = 0.75
    @Published var dcMusicGain: Double = 0.75
    @Published var bhGain: Double = 0.85
    @Published var padGain: Double = 1.0
    @Published var padPitch: Double = 1.0
    @Published var micReverb: Double = 0.0
    @Published var micPitchSemi: Double = 0.0
    @Published var micDrive: Double = 0.0
    @Published var micRobot: Double = 0.0
    @Published var micBitcrush: Double = 0.0
    @Published var micEcho: Double = 0.0
    @Published var micChorus: Double = 0.0
    @Published var micAutotune: Double = 0.0
    @Published var musicPitchSemi: Double = 0.0
    @Published var musicReverb: Double = 0.0
    @Published var musicBass: Double = 0.0
    @Published var musicLowpass: Double = 0.0
    @Published var music8D: Double = 0.0
    @Published var seekDraft: Double = 0.0
    @Published var hotkeyDrafts: [String: String] = [:]
    @Published var editingClipName: String? = nil
    @Published var confirmingDeleteOf: String? = nil
    @Published var clipNameDraft: String = ""
    @Published var capturingHotkeyFor: String? = nil
    @Published var capturingStopHotkey: Bool = false
    @Published var spotifyClientIdDraft: String = ""
    @Published var spotifyClientSecretDraft: String = ""
    @Published var spotifyRedirectDraft: String = "http://127.0.0.1:8888/callback"

    private let baseURL = URL(string: "http://127.0.0.1:\(enginePort)")!
    @Published var engineProblem: String? = nil
    private var timer: Timer?
    private var isDraggingSlider = false
    private var isSeeking = false
    private var lastArtworkURL: String = ""
    private var cachedArtwork: MPMediaItemArtwork?

    init() {
        setupRemoteCommands()
        ensureEngineRunning()
        startPolling()
    }

    func setupRemoteCommands() {
        let cc = MPRemoteCommandCenter.shared()

        cc.togglePlayPauseCommand.isEnabled = true
        cc.togglePlayPauseCommand.addTarget { [weak self] _ in
            guard let self = self else { return .commandFailed }
            if let st = self.state, st.current_track.isEmpty, !st.search_results.isEmpty {
                self.post("next_track", payload: ["step": 1])
            } else {
                self.post("toggle_pause")
            }
            return .success
        }

        cc.playCommand.isEnabled = true
        cc.playCommand.addTarget { [weak self] _ in
            guard let self = self else { return .commandFailed }
            if let st = self.state, st.current_track.isEmpty, !st.search_results.isEmpty {
                self.post("next_track", payload: ["step": 1])
            } else {
                self.post("toggle_pause", payload: ["paused": false])
            }
            return .success
        }

        cc.pauseCommand.isEnabled = true
        cc.pauseCommand.addTarget { [weak self] _ in
            guard let self = self else { return .commandFailed }
            self.post("toggle_pause", payload: ["paused": true])
            return .success
        }

        cc.stopCommand.isEnabled = true
        cc.stopCommand.addTarget { [weak self] _ in
            guard let self = self else { return .commandFailed }
            self.post("stop_music")
            return .success
        }

        cc.nextTrackCommand.isEnabled = true
        cc.nextTrackCommand.addTarget { [weak self] _ in
            guard let self = self else { return .commandFailed }
            withAnimation(.spring(response: 1.35, dampingFraction: 0.82)) {
                self.deckACoinSpinDeg += 360.0
            }
            self.post("next_track", payload: ["step": 1])
            return .success
        }

        cc.previousTrackCommand.isEnabled = true
        cc.previousTrackCommand.addTarget { [weak self] _ in
            guard let self = self else { return .commandFailed }
            withAnimation(.spring(response: 1.35, dampingFraction: 0.82)) {
                self.deckACoinSpinDeg -= 360.0
            }
            self.post("next_track", payload: ["step": -1])
            return .success
        }

        cc.changePlaybackPositionCommand.isEnabled = true
        cc.changePlaybackPositionCommand.addTarget { [weak self] event in
            guard let self = self,
                  let posEvent = event as? MPChangePlaybackPositionCommandEvent else {
                return .commandFailed
            }
            self.post("seek_music", payload: ["seconds": posEvent.positionTime])
            return .success
        }
    }

    func updateNowPlaying(_ st: StudioState) {
        let center = MPNowPlayingInfoCenter.default()
        guard !st.current_track.isEmpty else {
            center.playbackState = .stopped
            center.nowPlayingInfo = nil
            return
        }

        if st.current_art != lastArtworkURL {
            lastArtworkURL = st.current_art
            cachedArtwork = nil
            if let url = URL(string: st.current_art), !st.current_art.isEmpty {
                URLSession.shared.dataTask(with: url) { [weak self] data, _, _ in
                    guard let self = self, let data = data, let img = NSImage(data: data) else { return }
                    let art = MPMediaItemArtwork(boundsSize: img.size) { _ in img }
                    DispatchQueue.main.async {
                        if self.lastArtworkURL == st.current_art {
                            self.cachedArtwork = art
                        }
                    }
                }.resume()
            }
        }

        var info: [String: Any] = [
            MPMediaItemPropertyTitle: st.current_track,
            MPMediaItemPropertyArtist: st.current_artist.isEmpty ? "byk1lla Soundpad Studio" : st.current_artist,
            MPNowPlayingInfoPropertyElapsedPlaybackTime: st.current_pos,
            MPNowPlayingInfoPropertyPlaybackRate: st.music_paused ? 0.0 : 1.0,
            MPNowPlayingInfoPropertyDefaultPlaybackRate: 1.0,
            MPNowPlayingInfoPropertyMediaType: MPNowPlayingInfoMediaType.audio.rawValue,
        ]
        if st.current_duration > 0 {
            info[MPMediaItemPropertyPlaybackDuration] = st.current_duration
        }
        if let art = cachedArtwork {
            info[MPMediaItemPropertyArtwork] = art
        }
        center.nowPlayingInfo = info
        center.playbackState = st.music_paused ? .paused : .playing
    }

    func setDragging(_ dragging: Bool) {
        isDraggingSlider = dragging
    }

    func setSeeking(_ seeking: Bool) {
        isSeeking = seeking
    }

    func ensureEngineRunning() {
        var req = URLRequest(url: baseURL.appendingPathComponent("state"))
        req.timeoutInterval = 0.5
        URLSession.shared.dataTask(with: req) { _, resp, _ in
            let ok = (resp as? HTTPURLResponse)?.statusCode == 200
            if !ok { self.startEngine() }
        }.resume()
    }

    private func startEngine() {
        let dirs = engineCandidateDirs()
        let fm = FileManager.default
        let found = dirs.filter { fm.fileExists(atPath: $0 + "/engine_server.py") }
        guard let dir = found.first(where: { fm.isExecutableFile(atPath: $0 + "/.venv/bin/python3") }) else {
            let problem: String
            if let dir = found.first {
                problem = tr("The audio engine is here but its Python packages are not installed yet:\n\(dir)\n\nOpen Terminal and run:\ncd \"\(dir)\" && bash install_macos.sh",
                             "Ses motoru burada ama Python paketleri henüz kurulmamış:\n\(dir)\n\nTerminal'i açıp şunu çalıştır:\ncd \"\(dir)\" && bash install_macos.sh")
            } else {
                let list = dirs.joined(separator: "\n")
                problem = tr("The audio engine (engine_server.py) was not found. Looked in:\n\(list)\n\nUnzip the whole download and keep this app in that folder, then run install_macos.sh from Terminal and open the app again.",
                             "Ses motoru (engine_server.py) bulunamadı. Bakılan yerler:\n\(list)\n\nİndirdiğin zip'in tamamını aç, uygulamayı o klasörün içinde bırak, Terminal'den install_macos.sh'ı çalıştırıp uygulamayı yeniden aç.")
            }
            DispatchQueue.main.async { self.engineProblem = problem }
            return
        }
        let log = enginePort == 18492 ? "/tmp/byk1lla_engine.log" : "/tmp/byk1lla_engine-\(enginePort).log"
        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: "/bin/zsh")
        proc.arguments = ["-lc", "cd \"$1\" && nohup .venv/bin/python3 engine_server.py >\"$2\" 2>&1 &", "zsh", dir, log]
        do { try proc.run() } catch {
            DispatchQueue.main.async {
                self.engineProblem = self.tr("The audio engine could not be started: ", "Ses motoru başlatılamadı: ") + error.localizedDescription
            }
        }
    }

    private var isFetchingState: Bool = false
    private var cachedAPIToken: String = ""
    private var lastSettingsPostTS: TimeInterval = 0

    func startPolling() {
        timer?.invalidate()
        timer = Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { [weak self] _ in
            self?.fetchState()
        }
    }

    func fetchState() {
        if isFetchingState { return }
        isFetchingState = true
        URLSession.shared.dataTask(with: baseURL.appendingPathComponent("state")) { [weak self] data, _, _ in
            guard let self = self else { return }
            defer { DispatchQueue.main.async { self.isFetchingState = false } }
            guard let data = data, let decoded = try? JSONDecoder().decode(StudioState.self, from: data) else {
                DispatchQueue.main.async { self.engineConnected = false }
                return
            }
            DispatchQueue.main.async {
                self.engineConnected = true
                if self.isDraggingSlider || self.isSeeking { return }
                self.state = decoded
                self.updateNowPlaying(decoded)
                if !self.isSeeking {
                    self.seekDraft = decoded.current_pos
                    self.deckBSeekDraft = decoded.deck_b_pos
                }
                if !self.isDraggingSlider {
                    if abs(self.deckBGain - decoded.deck_b_gain) > 0.03 { self.deckBGain = decoded.deck_b_gain }
                    if abs(self.deckBPitchSemi - decoded.deck_b_pitch_semi) > 0.2 { self.deckBPitchSemi = decoded.deck_b_pitch_semi }
                    if abs(self.crossfader - decoded.crossfader) > 0.02 { self.crossfader = decoded.crossfader }
                    if abs(self.micGain - decoded.mic_gain) > 0.03 { self.micGain = decoded.mic_gain }
                    if abs(self.earMusicGain - decoded.music_gain) > 0.03 { self.earMusicGain = decoded.music_gain }
                    if abs(self.dcMusicGain - decoded.dc_music_gain) > 0.03 { self.dcMusicGain = decoded.dc_music_gain }
                    if abs(self.bhGain - decoded.bh_gain) > 0.03 { self.bhGain = decoded.bh_gain }
                    if abs(self.padGain - decoded.pad_gain) > 0.03 { self.padGain = decoded.pad_gain }
                    if abs(self.padPitch - decoded.pad_pitch) > 0.02 { self.padPitch = decoded.pad_pitch }
                    if abs(self.micReverb - decoded.mic_reverb) > 0.03 { self.micReverb = decoded.mic_reverb }
                    if abs(self.micPitchSemi - decoded.mic_pitch_semi) > 0.2 { self.micPitchSemi = decoded.mic_pitch_semi }
                    if abs(self.micDrive - decoded.mic_drive) > 0.03 { self.micDrive = decoded.mic_drive }
                    if abs(self.micRobot - decoded.mic_robot) > 0.03 { self.micRobot = decoded.mic_robot }
                    if abs(self.micBitcrush - decoded.mic_bitcrush) > 0.03 { self.micBitcrush = decoded.mic_bitcrush }
                    if abs(self.micEcho - decoded.mic_echo) > 0.03 { self.micEcho = decoded.mic_echo }
                    if abs(self.micChorus - decoded.mic_chorus) > 0.03 { self.micChorus = decoded.mic_chorus }
                    if abs(self.micAutotune - decoded.mic_autotune) > 0.03 { self.micAutotune = decoded.mic_autotune }
                    if abs(self.musicPitchSemi - decoded.music_pitch_semi) > 0.2 { self.musicPitchSemi = decoded.music_pitch_semi }
                    if abs(self.musicReverb - decoded.music_reverb) > 0.03 { self.musicReverb = decoded.music_reverb }
                    if abs(self.musicBass - decoded.music_bass) > 0.03 { self.musicBass = decoded.music_bass }
                    if abs(self.musicLowpass - decoded.music_lowpass) > 0.03 { self.musicLowpass = decoded.music_lowpass }
                    if abs(self.music8D - decoded.music_8d) > 0.03 { self.music8D = decoded.music_8d }
                }
            }
        }.resume()
    }

    private func loadAPIToken() -> String {
        if !cachedAPIToken.isEmpty { return cachedAPIToken }
        let home = FileManager.default.homeDirectoryForCurrentUser.path
        let path = "\(home)/.byk1lla_api_token"
        cachedAPIToken = (try? String(contentsOfFile: path, encoding: .utf8))?.trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
        return cachedAPIToken
    }

    func post(_ endpoint: String, payload: [String: Any] = [:], completion: (() -> Void)? = nil) {
        if endpoint == "settings" && isDraggingSlider {
            let now = Date().timeIntervalSinceReferenceDate
            if now - lastSettingsPostTS < 0.075 { return }
            lastSettingsPostTS = now
        }
        var req = URLRequest(url: baseURL.appendingPathComponent(endpoint))
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        let tok = loadAPIToken()
        if !tok.isEmpty {
            req.setValue(tok, forHTTPHeaderField: "X-Studio-Token")
        }
        req.httpBody = try? JSONSerialization.data(withJSONObject: payload)
        URLSession.shared.dataTask(with: req) { [weak self] data, _, _ in
            DispatchQueue.main.async { completion?() }
            guard let self = self, let data = data,
                  let decoded = try? JSONDecoder().decode(StudioState.self, from: data) else { return }
            DispatchQueue.main.async {
                self.engineConnected = true
                if self.isDraggingSlider && endpoint == "settings" { return }
                self.state = decoded
                self.updateNowPlaying(decoded)
            }
        }.resume()
    }

    func searchMusicNow() {
        let q = musicQuery.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !q.isEmpty else { return }
        isSearchingMusic = true
        post("search", payload: ["query": q]) { [weak self] in
            self?.isSearchingMusic = false
        }
    }

    func loadLikedTracks() {
        listFilterQuery = ""
        isSearchingMusic = true
        post("spotify_liked") { [weak self] in
            self?.isSearchingMusic = false
        }
    }

    func loadPlaylists() {
        listFilterQuery = ""
        isSearchingMusic = true
        post("spotify_playlists") { [weak self] in
            self?.isSearchingMusic = false
        }
    }

    func openFilePicker() {
        let panel = NSOpenPanel()
        panel.allowsMultipleSelection = true
        panel.canChooseDirectories = false
        panel.allowedContentTypes = [.audio, .mpeg4Movie, .movie, .mp3, .wav]
        if panel.runModal() == .OK {
            let paths = panel.urls.map { $0.path }
            post("import", payload: ["paths": paths])
        }
    }
}

func formatTime(_ sec: Double) -> String {
    let total = max(0, Int(sec))
    return String(format: "%d:%02d", total / 60, total % 60)
}

struct LevelMeterBar: View {
    let title: String
    let value: Double
    let tint: Color

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Text(title)
                    .font(.caption2.weight(.semibold))
                    .foregroundColor(.secondary)
                Spacer()
                Text("\(min(100, Int(value * 260)))%")
                    .font(.caption2.monospacedDigit())
                    .foregroundColor(tint)
            }
            GeometryReader { geo in
                ZStack(alignment: .leading) {
                    Capsule().fill(Color.white.opacity(0.08))
                    Capsule()
                        .fill(LinearGradient(colors: [tint.opacity(0.75), tint], startPoint: .leading, endPoint: .trailing))
                        .frame(width: max(4, min(geo.size.width, geo.size.width * CGFloat(value * 2.6))))
                        .animation(.easeOut(duration: 0.14), value: value)
                }
            }
            .frame(height: 6)
        }
    }
}

struct GainCard: View {
    let icon: String
    let title: String
    let subtitle: String
    let accent: Color
    @Binding var value: Double
    let onEditing: (Bool) -> Void
    let onCommit: (Double) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(spacing: 8) {
                Image(systemName: icon)
                    .font(.system(size: 14, weight: .semibold))
                    .foregroundColor(accent)
                    .frame(width: 28, height: 28)
                    .background(accent.opacity(0.15))
                    .cornerRadius(8)
                VStack(alignment: .leading, spacing: 1) {
                    Text(title).font(.system(size: 12, weight: .semibold))
                    Text(subtitle).font(.system(size: 10)).foregroundColor(.secondary)
                }
                Spacer()
                Text("\(Int(round(value * 100)))%")
                    .font(.system(size: 13, weight: .bold, design: .rounded).monospacedDigit())
                    .foregroundColor(accent)
            }
            Slider(value: $value, in: 0...1.5, step: 0.02) { editing in
                onEditing(editing)
                onCommit(value)
            }
            .tint(accent)
            .onChange(of: value) { _, newVal in
                onCommit(newVal)
            }
        }
        .padding(12)
        .background(Color.white.opacity(0.05))
        .cornerRadius(14)
        .overlay(RoundedRectangle(cornerRadius: 14).stroke(Color.white.opacity(0.08), lineWidth: 1))
    }
}

struct SoundCardView: View {
    let fname: String
    let customLabel: String
    let duration: Double
    let progress: Double
    let isPlaying: Bool
    let isLoop: Bool
    let savedHotkey: String
    @ObservedObject var store: StudioStore

    var cleanName: String {
        (fname as NSString).deletingPathExtension
    }

    var displayName: String {
        customLabel.isEmpty ? cleanName : customLabel
    }

    private func commitRename() {
        store.post("rename", payload: ["filename": fname, "label": store.clipNameDraft.trimmingCharacters(in: .whitespacesAndNewlines)])
        store.editingClipName = nil
    }

    var body: some View {
        let isEditingName = (store.editingClipName == fname)
        let isCapturingKey = (store.capturingHotkeyFor == fname)

        return VStack(alignment: .leading, spacing: 10) {
            if isEditingName {
                HStack(spacing: 6) {
                    TextField(store.tr("Clip name...", "Klip adı..."), text: $store.clipNameDraft)
                        .textFieldStyle(.roundedBorder)
                        .font(.system(size: 12))
                        .onSubmit { commitRename() }

                    Button(action: { commitRename() }) {
                        Image(systemName: "checkmark")
                            .font(.caption.weight(.bold))
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(.green)
                    .controlSize(.small)

                    Button(action: { store.editingClipName = nil }) {
                        Image(systemName: "xmark")
                            .font(.caption.weight(.bold))
                    }
                    .buttonStyle(.bordered)
                    .controlSize(.small)
                }
            } else {
                HStack(spacing: 8) {
                    Button(action: {
                        store.post("play", payload: ["filename": fname])
                    }) {
                        HStack(spacing: 8) {
                            ZStack {
                                Circle()
                                    .fill(isPlaying ? Color.white.opacity(0.22) : Color.blue.opacity(0.25))
                                    .frame(width: 28, height: 28)
                                Image(systemName: isPlaying ? "waveform" : "play.fill")
                                    .font(.system(size: 12, weight: .bold))
                            }
                            VStack(alignment: .leading, spacing: 1) {
                                Text(displayName)
                                    .font(.system(size: 13, weight: .semibold))
                                    .lineLimit(1)
                                Text(duration > 0 ? formatTime(duration) : store.tr("Sound Clip", "Ses Efekti"))
                                    .font(.system(size: 10, design: .monospaced))
                                    .opacity(0.8)
                            }
                            Spacer()
                        }
                        .padding(.vertical, 4)
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(isPlaying ? .green : .blue)

                    Button(action: {
                        store.clipNameDraft = displayName
                        store.editingClipName = fname
                    }) {
                        Image(systemName: "pencil")
                            .frame(width: 16, height: 26)
                    }
                    .buttonStyle(.bordered)
                    .help(store.tr("Rename clip", "İsmi düzenle"))

                    let hasImg = !(store.state?.pad_images[fname] ?? "").isEmpty
                    Button(action: {
                        let panel = NSOpenPanel()
                        panel.allowedContentTypes = [.png, .jpeg, .gif, .webP]
                        panel.allowsMultipleSelection = false
                        panel.canChooseDirectories = false
                        if panel.runModal() == .OK, let u = panel.url {
                            store.post("set_pad_image", payload: ["name": fname, "image": u.path])
                        }
                    }) {
                        Image(systemName: hasImg ? "photo.fill" : "photo")
                            .frame(width: 16, height: 26)
                    }
                    .buttonStyle(.bordered)
                    .tint(hasImg ? .orange : nil)
                    .help(store.tr("Set alert photo/GIF for Stream Overlay", "Yayın bildirimi için fotoğraf/GIF seç"))

                    Button(action: {
                        store.post("stop_sound", payload: ["filename": fname])
                    }) {
                        Image(systemName: "stop.fill")
                            .frame(width: 18, height: 26)
                    }
                    .buttonStyle(.bordered)
                    .tint(.red)
                }
            }

            GeometryReader { geo in
                ZStack(alignment: .leading) {
                    Capsule().fill(Color.white.opacity(0.08))
                    Capsule()
                        .fill(isPlaying ? Color.green : Color.blue.opacity(0.35))
                        .frame(width: isPlaying ? max(6, geo.size.width * CGFloat(progress)) : 0)
                        .animation(.linear(duration: 0.2), value: progress)
                }
            }
            .frame(height: 4)

            HStack(spacing: 6) {
                Toggle("Loop", isOn: Binding(
                    get: { isLoop },
                    set: { store.post("loop", payload: ["filename": fname, "enabled": $0]) }
                ))
                .toggleStyle(.checkbox)
                .font(.caption)

                Spacer()

                HStack(spacing: 4) {
                    if isCapturingKey {
                        Button(action: { store.capturingHotkeyFor = nil }) {
                            HStack(spacing: 4) {
                                Image(systemName: "keyboard.badge.ellipsis")
                                Text(store.tr("Press key...", "Tuşa bas..."))
                            }
                            .font(.caption2.weight(.bold))
                        }
                        .buttonStyle(.borderedProminent)
                        .tint(.orange)
                        .controlSize(.small)
                    } else {
                        Button(action: {
                            store.editingClipName = nil
                            store.capturingHotkeyFor = fname
                        }) {
                            HStack(spacing: 4) {
                                Image(systemName: "keyboard")
                                Text(savedHotkey.isEmpty
                                     ? store.tr("Set Key", "Tuş Ata")
                                     : savedHotkey.uppercased())
                            }
                            .font(.caption2.weight(.semibold).monospaced())
                        }
                        .buttonStyle(.bordered)
                        .tint(savedHotkey.isEmpty ? .secondary : .cyan)
                        .controlSize(.small)

                        if !savedHotkey.isEmpty {
                            Button(action: {
                                store.post("hotkey", payload: ["filename": fname, "hotkey": ""])
                            }) {
                                Image(systemName: "xmark.circle.fill")
                                    .font(.caption2)
                                    .foregroundColor(.secondary)
                            }
                            .buttonStyle(.plain)
                            .help(store.tr("Clear hotkey", "Tuşu kaldır"))
                        }
                    }
                }

                Button(action: { store.confirmingDeleteOf = fname }) {
                    Image(systemName: "trash")
                        .font(.caption2)
                        .foregroundColor(.red.opacity(0.85))
                }
                .buttonStyle(.plain)
                .padding(.leading, 4)
                .confirmationDialog(
                    store.tr("Delete this clip permanently?", "Bu klip kalıcı olarak silinsin mi?"),
                    isPresented: Binding(get: { store.confirmingDeleteOf == fname }, set: { if !$0 { store.confirmingDeleteOf = nil } })
                ) {
                    Button(store.tr("Delete", "Sil"), role: .destructive) {
                        store.post("delete", payload: ["filename": fname])
                    }
                    Button(store.tr("Cancel", "Vazgeç"), role: .cancel) {}
                } message: {
                    Text(store.tr("The file is removed from disk: ", "Dosya diskten kaldırılır: ") + fname)
                }
            }
        }
        .padding(12)
        .background(
            LinearGradient(
                colors: isPlaying
                    ? [Color.green.opacity(0.14), Color.white.opacity(0.04)]
                    : [Color.white.opacity(0.06), Color.white.opacity(0.03)],
                startPoint: .topLeading,
                endPoint: .bottomTrailing
            )
        )
        .cornerRadius(14)
        .overlay(
            RoundedRectangle(cornerRadius: 14)
                .stroke(isPlaying ? Color.green.opacity(0.75) : Color.white.opacity(0.09), lineWidth: isPlaying ? 1.5 : 1)
        )
    }
}

struct SpotifyLogoView: View {
    var size: CGFloat = 18
    var body: some View {
        Canvas { ctx, s in
            let r = min(s.width, s.height) * 0.5
            let cx = s.width * 0.5
            let cy = s.height * 0.5
            ctx.fill(Path(ellipseIn: CGRect(x: cx - r, y: cy - r, width: r * 2, height: r * 2)),
                     with: .color(Color(red: 0.114, green: 0.725, blue: 0.329)))
            // Three iconic curved sound waves
            for (yOff, widthMul, lw) in [(-0.22, 0.56, 0.125), (0.04, 0.48, 0.11), (0.28, 0.38, 0.095)] {
                var p = Path()
                let y = cy + r * CGFloat(yOff)
                let hw = r * CGFloat(widthMul)
                p.move(to: CGPoint(x: cx - hw, y: y + r * 0.06))
                p.addQuadCurve(to: CGPoint(x: cx + hw, y: y + r * 0.10), control: CGPoint(x: cx, y: y - r * 0.14))
                ctx.stroke(p, with: .color(.black.opacity(0.92)), style: StrokeStyle(lineWidth: r * CGFloat(lw), lineCap: .round))
            }
        }
        .frame(width: size, height: size)
    }
}

struct DiscordLogoView: View {
    var size: CGFloat = 22
    var body: some View {
        Canvas { ctx, s in
            let w = s.width
            let h = s.height
            // Rounded Blurple badge (#5865F2)
            let bg = Path(roundedRect: CGRect(x: 0, y: 0, width: w, height: h), cornerRadius: w * 0.28)
            ctx.fill(bg, with: .color(Color(red: 0.345, green: 0.396, blue: 0.949)))
            // Iconic Clyde controller/visor silhouette
            var bodyPath = Path()
            bodyPath.move(to: CGPoint(x: w * 0.25, y: h * 0.32))
            bodyPath.addQuadCurve(to: CGPoint(x: w * 0.42, y: h * 0.26), control: CGPoint(x: w * 0.33, y: h * 0.27))
            bodyPath.addLine(to: CGPoint(x: w * 0.44, y: h * 0.31))
            bodyPath.addQuadCurve(to: CGPoint(x: w * 0.56, y: h * 0.31), control: CGPoint(x: w * 0.50, y: h * 0.29))
            bodyPath.addLine(to: CGPoint(x: w * 0.58, y: h * 0.26))
            bodyPath.addQuadCurve(to: CGPoint(x: w * 0.75, y: h * 0.32), control: CGPoint(x: w * 0.67, y: h * 0.27))
            bodyPath.addQuadCurve(to: CGPoint(x: w * 0.80, y: h * 0.67), control: CGPoint(x: w * 0.82, y: h * 0.50))
            bodyPath.addQuadCurve(to: CGPoint(x: w * 0.62, y: h * 0.74), control: CGPoint(x: w * 0.72, y: h * 0.73))
            bodyPath.addLine(to: CGPoint(x: w * 0.58, y: h * 0.67))
            bodyPath.addQuadCurve(to: CGPoint(x: w * 0.42, y: h * 0.67), control: CGPoint(x: w * 0.50, y: h * 0.70))
            bodyPath.addLine(to: CGPoint(x: w * 0.38, y: h * 0.74))
            bodyPath.addQuadCurve(to: CGPoint(x: w * 0.20, y: h * 0.67), control: CGPoint(x: w * 0.28, y: h * 0.73))
            bodyPath.addQuadCurve(to: CGPoint(x: w * 0.25, y: h * 0.32), control: CGPoint(x: w * 0.18, y: h * 0.50))
            bodyPath.closeSubpath()
            ctx.fill(bodyPath, with: .color(.white))
            // Two eyes
            let er = w * 0.068
            ctx.fill(Path(ellipseIn: CGRect(x: w * 0.38 - er, y: h * 0.52 - er, width: er * 2, height: er * 2)),
                     with: .color(Color(red: 0.345, green: 0.396, blue: 0.949)))
            ctx.fill(Path(ellipseIn: CGRect(x: w * 0.62 - er, y: h * 0.52 - er, width: er * 2, height: er * 2)),
                     with: .color(Color(red: 0.345, green: 0.396, blue: 0.949)))
        }
        .frame(width: size, height: size)
    }
}

final class KnobWheelController {
    static let shared = KnobWheelController()
    var activeHandler: ((CGFloat) -> Void)? = nil
    private var installed = false

    func installIfNeeded() {
        guard !installed else { return }
        installed = true
        NSEvent.addLocalMonitorForEvents(matching: .scrollWheel) { [weak self] event in
            if let handler = self?.activeHandler {
                let dy: CGFloat = event.hasPreciseScrollingDeltas ? (event.scrollingDeltaY * 0.14) : (event.scrollingDeltaY * 1.35)
                if abs(dy) > 0.001 {
                    DispatchQueue.main.async { handler(dy) }
                    return nil
                }
            }
            return event
        }
    }
}

struct RotaryKnob: View {
    let title: String
    let valueText: String
    let tint: Color
    @Binding var value: Double
    let range: ClosedRange<Double>
    let defaultValue: Double
    let onCommit: (Double) -> Void
    let onDragState: (Bool) -> Void

    private final class Anchor { var startVal: Double? = nil }
    private let anchor = Anchor()

    private var norm: Double {
        let span = max(0.0001, range.upperBound - range.lowerBound)
        return max(0.0, min(1.0, (value - range.lowerBound) / span))
    }

    var body: some View {
        VStack(spacing: 3) {
            ZStack {
                Circle()
                    .fill(Color.black.opacity(0.60))
                    .frame(width: 52, height: 52)
                    .overlay(Circle().stroke(Color.white.opacity(0.10), lineWidth: 1.2))

                Circle()
                    .trim(from: 0.0, to: 0.75)
                    .stroke(Color.white.opacity(0.12), style: StrokeStyle(lineWidth: 4.5, lineCap: .round))
                    .frame(width: 44, height: 44)
                    .rotationEffect(.degrees(135))

                Circle()
                    .trim(from: 0.0, to: CGFloat(norm * 0.75))
                    .stroke(tint, style: StrokeStyle(lineWidth: 4.5, lineCap: .round))
                    .frame(width: 44, height: 44)
                    .rotationEffect(.degrees(135))

                Circle()
                    .fill(
                        RadialGradient(
                            colors: [Color(white: 0.28), Color(white: 0.11)],
                            center: .topLeading,
                            startRadius: 2,
                            endRadius: 22
                        )
                    )
                    .frame(width: 32, height: 32)
                    .overlay(Circle().stroke(Color.white.opacity(0.16), lineWidth: 1))

                RoundedRectangle(cornerRadius: 1.5)
                    .fill(tint)
                    .frame(width: 3, height: 11)
                    .offset(y: -8)
                    .rotationEffect(.degrees(-135 + norm * 270))
            }
            .contentShape(Circle())
            .onHover { hovering in
                if hovering {
                    NSCursor.openHand.set()
                    KnobWheelController.shared.installIfNeeded()
                    KnobWheelController.shared.activeHandler = { dy in
                        let span = range.upperBound - range.lowerBound
                        let step = Double(dy) * 0.025 * span
                        let next = max(range.lowerBound, min(range.upperBound, value + step))
                        value = next
                        onCommit(next)
                    }
                } else {
                    KnobWheelController.shared.activeHandler = nil
                    if anchor.startVal == nil {
                        NSCursor.arrow.set()
                    }
                }
            }
            .gesture(
                DragGesture(minimumDistance: 1)
                    .onChanged { g in
                        if anchor.startVal == nil {
                            anchor.startVal = value
                            onDragState(true)
                            NSCursor.closedHand.set()
                        }
                        let span = range.upperBound - range.lowerBound
                        let delta = Double(-g.translation.height) / 110.0 * span
                        let next = max(range.lowerBound, min(range.upperBound, (anchor.startVal ?? value) + delta))
                        value = next
                        onCommit(next)
                    }
                    .onEnded { _ in
                        anchor.startVal = nil
                        onDragState(false)
                        NSCursor.openHand.set()
                        onCommit(value)
                    }
            )
            .onTapGesture(count: 2) {
                value = defaultValue
                onCommit(defaultValue)
            }

            Text(title)
                .font(.system(size: 9, weight: .bold))
                .foregroundColor(.secondary)
                .lineLimit(1)
            Text(valueText)
                .font(.system(size: 9, weight: .bold, design: .monospaced))
                .foregroundColor(tint)
                .lineLimit(1)
        }
        .frame(width: 66)
    }
}

struct DeckWaveformBackView: View {
    let title: String
    @Binding var position: Double
    let duration: Double
    let cuePoint: Double
    let tint: Color
    let hintText: String
    let backLabel: String
    let onDragState: (Bool) -> Void
    let onSeek: (Double) -> Void
    let onFlipBack: () -> Void

    private final class ScrubBox { var lastSeekTS: TimeInterval = 0 }
    private let scrub = ScrubBox()

    private var bars: [CGFloat] {
        var seed: UInt64 = 5381
        for u in (title.isEmpty ? "SoundpadStudio" : title).utf8 {
            seed = ((seed << 5) &+ seed) &+ UInt64(u)
        }
        var out: [CGFloat] = []
        out.reserveCapacity(128)
        for i in 0..<128 {
            seed = seed &* 6364136223846793005 &+ 1442695040888963407
            let r = Double((seed >> 33) & 0xFFFF) / 65535.0
            let phrase = 0.45 + 0.55 * abs(sin(Double(i) * 0.085 + 0.4))
            let beat = (i % 8 == 0) ? 1.0 : ((i % 4 == 0) ? 0.82 : 0.62)
            let detail = 0.32 + 0.68 * r
            out.append(CGFloat(max(0.10, min(1.0, phrase * beat * detail))))
        }
        return out
    }

    private func fmt(_ sec: Double) -> String {
        let s = max(0, Int(sec.rounded()))
        return String(format: "%d:%02d", s / 60, s % 60)
    }

    var body: some View {
        let progress = duration > 0 ? max(0.0, min(1.0, position / duration)) : 0.0
        let cueFrac = duration > 0 ? max(0.0, min(1.0, cuePoint / duration)) : 0.0
        let vals = bars

        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Label(title.isEmpty ? "DJ Waveform" : title, systemImage: "waveform")
                    .font(.system(size: 12, weight: .bold))
                    .foregroundColor(tint)
                    .lineLimit(1)
                Spacer()
                Text("\(fmt(position)) / \(fmt(duration))")
                    .font(.system(size: 12, weight: .bold, design: .monospaced))
                    .foregroundColor(.primary)
            }

            GeometryReader { geo in
                let w = max(1, geo.size.width)
                let h = max(1, geo.size.height)
                ZStack(alignment: .leading) {
                    Canvas { ctx, size in
                        let midY = size.height * 0.5
                        var axis = Path()
                        axis.move(to: CGPoint(x: 0, y: midY))
                        axis.addLine(to: CGPoint(x: size.width, y: midY))
                        ctx.stroke(axis, with: .color(.white.opacity(0.12)), lineWidth: 0.8)

                        let n = vals.count
                        let step = size.width / CGFloat(max(1, n))
                        let barW = max(1.1, step * 0.56)
                        for idx in 0..<n {
                            let x = CGFloat(idx) * step
                            let frac = Double(idx) / Double(max(1, n - 1))
                            if idx % 16 == 0 && idx > 0 {
                                var grid = Path()
                                grid.move(to: CGPoint(x: x, y: 0))
                                grid.addLine(to: CGPoint(x: x, y: size.height))
                                ctx.stroke(grid, with: .color(.white.opacity(0.08)), lineWidth: 0.7)
                            }
                            let amp = vals[idx] * (size.height * 0.46)
                            let rect = CGRect(x: x, y: midY - amp, width: barW, height: max(2.5, amp * 2.0))
                            let isPlayed = frac <= progress
                            ctx.fill(Path(roundedRect: rect, cornerRadius: 0.9), with: .color(isPlayed ? tint : .white.opacity(0.24)))
                            let coreAmp = amp * 0.46
                            let coreRect = CGRect(x: x, y: midY - coreAmp, width: barW, height: max(1.4, coreAmp * 2.0))
                            ctx.fill(Path(roundedRect: coreRect, cornerRadius: 0.7), with: .color(isPlayed ? .white.opacity(0.60) : .white.opacity(0.12)))
                        }
                    }

                    // CUE marker (orange)
                    if cuePoint > 0.2 && duration > 0 {
                        Rectangle()
                            .fill(Color.orange)
                            .frame(width: 2.0, height: h)
                            .offset(x: CGFloat(cueFrac) * w)
                    }

                    // Live playhead needle (white glow)
                    Rectangle()
                        .fill(Color.white)
                        .frame(width: 2.5, height: h)
                        .shadow(color: tint.opacity(0.95), radius: 5)
                        .offset(x: CGFloat(progress) * (w - 3))
                }
                .contentShape(Rectangle())
                .onHover { inside in
                    if inside { NSCursor.openHand.set() } else { NSCursor.arrow.set() }
                }
                .gesture(
                    DragGesture(minimumDistance: 0)
                        .onChanged { g in
                            guard duration > 0 else { return }
                            onDragState(true)
                            NSCursor.closedHand.set()
                            let ratio = max(0.0, min(1.0, Double(g.location.x / w)))
                            let targetSec = ratio * duration
                            position = targetSec
                            let now = Date().timeIntervalSinceReferenceDate
                            if now - scrub.lastSeekTS > 0.35 {
                                scrub.lastSeekTS = now
                                onSeek(targetSec)
                            }
                        }
                        .onEnded { g in
                            onDragState(false)
                            NSCursor.openHand.set()
                            guard duration > 0 else { return }
                            let ratio = max(0.0, min(1.0, Double(g.location.x / w)))
                            let targetSec = ratio * duration
                            position = targetSec
                            onSeek(targetSec)
                        }
                )
            }
            .frame(height: 118)

            HStack {
                Text("↔ \(hintText)")
                    .font(.system(size: 10, weight: .semibold))
                    .foregroundColor(.secondary)
                Spacer()
                Button(action: onFlipBack) {
                    Label(backLabel, systemImage: "arrow.uturn.backward")
                        .font(.system(size: 10, weight: .bold))
                }
                .buttonStyle(.bordered)
                .controlSize(.mini)
            }
        }
        .padding(12)
        .frame(height: 196)
        .background(Color.black.opacity(0.46))
        .cornerRadius(14)
        .overlay(RoundedRectangle(cornerRadius: 14).stroke(tint.opacity(0.50), lineWidth: 1.4))
        .onTapGesture(count: 2) {
            onFlipBack()
        }
    }
}

struct ContentView: View {
    @ObservedObject var store: StudioStore

    private let micPresets: [(id: String, label: String, icon: String)] = [
        ("clean", "Temiz", "mic.fill"),
        ("studio_reverb", "Stüdyo Reverb", "waveform.path.ecg"),
        ("hamam", "Hamam Yankısı", "building.columns.fill"),
        ("radio", "Polis Telsizi", "antenna.radiowaves.left.and.right"),
        ("megaphone", "Megafon", "megaphone.fill"),
        ("toaster", "Tost Makinesi", "cpu"),
        ("robot", "Robot", "desktopcomputer"),
        ("alien", "Uzaylı", "sparkles"),
        ("deep", "Kalın Ses", "arrow.down.circle.fill"),
        ("demon", "Şeytan", "flame.fill"),
        ("chipmunk", "Sincap", "arrow.up.circle.fill"),
        ("helium", "Helyum", "balloon.fill"),
        ("cave", "Mağara", "mountain.2.fill"),
        ("stadium", "Stadyum", "sportscourt.fill"),
        ("darth_vader", "Darth Vader", "theatermasks.fill"),
        ("ghost", "Hayalet", "cloud.fog.fill"),
        ("telephone", "Eski Telefon", "phone.fill"),
        ("giant", "Dev / Titan", "figure.stand"),
        ("cyberpunk", "Cyberpunk", "bolt.horizontal.fill"),
        ("podcast", "Yayıncı Pro", "mic.badge.plus"),
        ("autotune", "Auto-Tune", "tuningfork"),
    ]

    private let musicPresets: [(id: String, label: String, icon: String)] = [
        ("clean", "Temiz", "music.note"),
        ("slowed_reverb", "Slowed + Reverb", "moon.stars.fill"),
        ("nightcore", "Nightcore", "bolt.fill"),
        ("bass_boost", "Bass Boost", "hifispeaker.fill"),
        ("underwater", "Su Altı", "drop.fill"),
        ("8d_audio", "8D Audio", "headphones"),
        ("lofi_radio", "Lo-Fi Radyo", "radio.fill"),
        ("concert", "Konser Salonu", "music.mic"),
        ("vaporwave", "Vaporwave", "sunset.fill"),
        ("club_outside", "Kulüp Dışı", "door.left.hand.closed"),
        ("phaser_trip", "Psychedelic", "hurricane"),
        ("earrape_bass", "Mega Bass", "speaker.wave.3.fill"),
        ("telephone_music", "Eski Telefon", "phone.fill"),
        ("cathedral", "Katedral", "building.columns.fill"),
    ]

    var body: some View {
        ZStack {
            LinearGradient(
                colors: [Color(red: 0.05, green: 0.07, blue: 0.11), Color(red: 0.08, green: 0.10, blue: 0.16)],
                startPoint: .topLeading,
                endPoint: .bottomTrailing
            )
            .ignoresSafeArea()

            VStack(spacing: 14) {
                headerBar

                if let st = store.state {
                    if !st.config_backup.isEmpty {
                        Text(store.tr("⚠ config.json could not be read, default settings are loaded. Your old file is kept as: ",
                                      "⚠ config.json okunamadı, varsayılan ayarlar yüklendi. Eski dosyanın adı: ") + st.config_backup)
                            .font(.system(size: 12, weight: .semibold))
                            .foregroundColor(.yellow)
                            .textSelection(.enabled)
                    }

                    // MAIN 3-TAB STUDIO NAVIGATION BAR
                    mainStudioTabBar(st)

                    ScrollView {
                        VStack(spacing: 14) {
                            if store.mainTab == "music" {
                                musicPlayerDeck(st)
                                musicFxSection(st)
                            } else if store.mainTab == "mic" {
                                micStudioRack(st)
                                mixerGrid(st)
                                routingPanel(st)
                            } else if store.mainTab == "streamer" {
                                streamerElementsView(st)
                            } else {
                                soundboardLaunchpad(st)
                            }
                        }
                        .padding(.bottom, 16)
                    }
                } else {
                    Spacer()
                    if let problem = store.engineProblem {
                        Image(systemName: "exclamationmark.triangle.fill").font(.system(size: 34)).foregroundColor(.yellow)
                        Text(problem)
                            .font(.system(size: 14, weight: .medium))
                            .foregroundColor(.white)
                            .textSelection(.enabled)
                            .frame(maxWidth: 720)
                    } else {
                        ProgressView(store.tr("Connecting to audio engine...", "Ses motoruna bağlanılıyor..."))
                            .controlSize(.large)
                    }
                    Spacer()
                }
            }
            .padding(18)
        }
        .frame(minWidth: 1060, minHeight: 820)
        .sheet(isPresented: $store.showSettings) {
            if let st = store.state {
                SettingsSheetView(store: store, st: st)
                    .preferredColorScheme(.dark)
            }
        }
        .sheet(isPresented: $store.showPatchNotes) {
            PatchNotesSheetView(store: store)
                .preferredColorScheme(.dark)
        }
        .onAppear {
            NSEvent.addLocalMonitorForEvents(matching: .keyDown) { event in
                if store.capturingStopHotkey {
                    if event.keyCode == 53 {
                        store.capturingStopHotkey = false
                        return nil
                    }
                    if event.keyCode == 51 || event.keyCode == 117 {
                        store.post("settings", payload: ["stop_hotkey": ""])
                        store.capturingStopHotkey = false
                        return nil
                    }
                    if let chars = event.charactersIgnoringModifiers?.trimmingCharacters(in: .whitespacesAndNewlines).lowercased(),
                       !chars.isEmpty {
                        store.post("settings", payload: ["stop_hotkey": String(chars.prefix(1))])
                        store.capturingStopHotkey = false
                        return nil
                    }
                    return nil
                }
                if let targetFile = store.capturingHotkeyFor {
                    if event.keyCode == 53 {
                        store.capturingHotkeyFor = nil
                        return nil
                    }
                    if event.keyCode == 51 || event.keyCode == 117 {
                        store.post("hotkey", payload: ["filename": targetFile, "hotkey": ""])
                        store.capturingHotkeyFor = nil
                        return nil
                    }
                    if let chars = event.charactersIgnoringModifiers?.trimmingCharacters(in: .whitespacesAndNewlines).lowercased(),
                       !chars.isEmpty {
                        store.post("hotkey", payload: ["filename": targetFile, "hotkey": String(chars.prefix(1))])
                        store.capturingHotkeyFor = nil
                        return nil
                    }
                    return nil
                }
                if let responder = NSApp.keyWindow?.firstResponder, responder is NSTextView {
                    return event
                }
                if event.keyCode == 53 {
                    store.post("stop_all")
                    return nil
                }
                if let chars = event.charactersIgnoringModifiers?.lowercased(), !chars.isEmpty {
                    if let stopHk = store.state?.stop_hotkey.lowercased(), !stopHk.isEmpty, chars == stopHk {
                        store.post("stop_all")
                        return nil
                    }
                    if let hotkeys = store.state?.hotkeys,
                       let matched = hotkeys.first(where: { $0.value.lowercased() == chars })?.key {
                        store.post("play", payload: ["filename": matched])
                        return nil
                    }
                }
                return event
            }
        }
    }

    private var headerBar: some View {
        HStack(spacing: 12) {
            ZStack {
                RoundedRectangle(cornerRadius: 12)
                    .fill(LinearGradient(colors: [.green, .mint], startPoint: .topLeading, endPoint: .bottomTrailing))
                    .frame(width: 40, height: 40)
                Image(systemName: "waveform")
                    .font(.system(size: 20, weight: .bold))
                    .foregroundColor(.black)
            }

            VStack(alignment: .leading, spacing: 2) {
                HStack(spacing: 6) {
                    Text("byk1lla Soundpad Studio")
                        .font(.system(size: 18, weight: .bold, design: .rounded))
                    Button(action: { store.showPatchNotes = true }) {
                        Text("v\(store.state?.version ?? "1.7.1") • \(store.tr("Notes", "Notlar"))")
                            .font(.system(size: 10, weight: .bold, design: .monospaced))
                            .padding(.horizontal, 7)
                            .padding(.vertical, 2)
                            .background(Color.white.opacity(0.10))
                            .foregroundColor(.cyan)
                            .cornerRadius(6)
                    }
                    .buttonStyle(.plain)
                    .help(store.tr("View Patch Notes", "Yama Notlarını Gör"))
                    if let upd = store.state?.update_info, upd.update_available {
                        Button(action: { store.showSettings = true }) {
                            Text("↑ v\(upd.latest)")
                                .font(.system(size: 10, weight: .bold))
                                .padding(.horizontal, 7)
                                .padding(.vertical, 2)
                                .background(Color.green.opacity(0.24))
                                .foregroundColor(.green)
                                .cornerRadius(99)
                        }
                        .buttonStyle(.plain)
                    }
                }
                HStack(spacing: 6) {
                    Circle()
                        .fill(store.engineConnected ? Color.green : Color.orange)
                        .frame(width: 7, height: 7)
                    Text(store.trStatus(store.state?.status ?? store.tr("Starting engine...", "Motor başlatılıyor...")))
                        .font(.caption)
                        .foregroundColor(.secondary)
                }
            }

            Spacer()

            if let st = store.state {
                Toggle(store.tr("Overlap", "Üst üste çal"), isOn: Binding(
                    get: { st.overlap },
                    set: { store.post("settings", payload: ["overlap": $0]) }
                ))
                .toggleStyle(.switch)
                .controlSize(.small)
            }

            Button(action: { store.openFilePicker() }) {
                Label(store.tr("Add Audio / MP4", "Ses / MP4 Ekle"), systemImage: "plus.circle.fill")
            }
            .buttonStyle(.borderedProminent)
            .tint(.blue)

            Picker("", selection: $store.appLang) { Text("EN").tag("en"); Text("TR").tag("tr") }.pickerStyle(.segmented).frame(width: 84)
            Button(action: { store.showPatchNotes = true }) {
                Label(store.tr("What's New", "Yama Notları"), systemImage: "sparkles.rectangle.stack.fill")
                    .font(.caption.weight(.semibold))
            }
            .buttonStyle(.bordered)
            .tint(.cyan)
            .help(store.tr("View Patch Notes", "Yama Notlarını Gör"))

            Button(action: {
                if let url = URL(string: "https://github.com/Soundpad-Studio/soundpad-studio/issues/new/choose") {
                    NSWorkspace.shared.open(url)
                }
            }) {
                Image(systemName: "exclamationmark.bubble.fill")
                    .font(.system(size: 13, weight: .semibold))
            }
            .buttonStyle(.bordered)
            .help(store.tr("Give Feedback / Report a Bug (GitHub Issues)", "Geri Bildirim / Hata Bildir (GitHub Issues)"))

            Button(action: { store.showSettings = true }) {
                Image(systemName: "gearshape.fill")
                    .font(.system(size: 13, weight: .semibold))
            }
            .buttonStyle(.bordered)
            .help(store.tr("Settings", "Ayarlar"))

            let stopKeyLabel: String = {
                let hk = (store.state?.stop_hotkey ?? "").uppercased()
                return hk.isEmpty ? "Esc" : "Esc / \(hk)"
            }()
            Button(action: { store.post("stop_all") }) {
                Label(store.tr("Mute All (\(stopKeyLabel))", "Sustur (\(stopKeyLabel))"), systemImage: "stop.fill")
            }
            .buttonStyle(.borderedProminent)
            .tint(.red)
        }
        .padding(14)
        .background(Color.white.opacity(0.05))
        .cornerRadius(16)
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.white.opacity(0.09), lineWidth: 1))
    }

    private func overlayPreviewNowPlaying(_ st: StudioState, accent: Color) -> some View {
        let lvl = min(1.0, max(st.levels.music, st.levels.ear) * 2.5)
        let titleTxt = st.current_track.isEmpty ? store.tr("Song title", "Şarkı adı") : st.current_track
        let artistTxt = st.current_artist.isEmpty ? store.tr("Artist", "Sanatçı") : st.current_artist
        let dur = max(1.0, st.current_duration)
        let pct = st.current_duration > 0 ? min(1.0, max(0.0, st.current_pos / dur)) : 0.42
        let cardDesign: Font.Design = {
            switch store.overlayFont {
            case "mono": return .monospaced
            case "rounded": return .rounded
            case "serif": return .serif
            default: return .default
            }
        }()
        let cardAlpha = store.overlayTheme == "solid" ? 0.98 : store.overlayAlpha
        let cardCorner = CGFloat(max(4.0, store.overlayRadius * 0.5))
        return HStack(spacing: 8) {
            ZStack(alignment: .leading) {
                if store.overlayShowVinyl {
                    Circle()
                        .fill(Color(red: 0.08, green: 0.09, blue: 0.12))
                        .frame(width: 38, height: 38)
                        .overlay(Circle().stroke(Color.white.opacity(0.22), lineWidth: 1))
                        .overlay(Circle().fill(accent).frame(width: 13, height: 13))
                        .overlay(Circle().fill(Color.black).frame(width: 3, height: 3))
                        .offset(x: 11)
                }
                Group {
                    if !st.current_art.isEmpty, let u = URL(string: st.current_art) {
                        AsyncImage(url: u) { img in
                            img.resizable().scaledToFill()
                        } placeholder: {
                            accent.opacity(0.35)
                        }
                    } else {
                        LinearGradient(colors: [accent.opacity(0.8), .black], startPoint: .topLeading, endPoint: .bottomTrailing)
                            .overlay(Image(systemName: "music.note").font(.system(size: 14, weight: .bold)).foregroundColor(.white))
                    }
                }
                .frame(width: 42, height: 42)
                .clipShape(RoundedRectangle(cornerRadius: 7))
                .overlay(RoundedRectangle(cornerRadius: 7).stroke(Color.white.opacity(0.24), lineWidth: 1))
                .shadow(color: .black.opacity(0.6), radius: 5, y: 2)
            }
            .frame(width: store.overlayShowVinyl ? 50 : 42, height: 42)
            .scaleEffect(store.overlayBounce ? (1.0 + CGFloat(lvl) * 0.07) : 1.0)

            VStack(alignment: .leading, spacing: 2) {
                HStack(spacing: 4) {
                    Text("DECK A")
                        .font(.system(size: 6, weight: .black))
                        .padding(.horizontal, 4)
                        .padding(.vertical, 1)
                        .background(accent.opacity(0.24))
                        .foregroundColor(.white)
                        .cornerRadius(4)
                    Spacer(minLength: 4)
                    Text("SOUNDPAD")
                        .font(.system(size: 6, weight: .bold))
                        .foregroundColor(.white.opacity(0.5))
                }
                Text(titleTxt)
                    .font(.system(size: 9, weight: .bold, design: cardDesign))
                    .foregroundColor(.white)
                    .lineLimit(1)
                Text(artistTxt)
                    .font(.system(size: 7, weight: .medium, design: cardDesign))
                    .foregroundColor(.white.opacity(0.75))
                    .lineLimit(1)

                if store.overlayShowSpec {
                    HStack(spacing: 1.5) {
                        ForEach(0..<14, id: \.self) { i in
                            let h = 3.0 + abs(sin(Double(i) * 0.7 + st.current_pos * 4.0)) * (4.0 + lvl * 6.0)
                            RoundedRectangle(cornerRadius: 1)
                                .fill(accent)
                                .frame(width: 2.5, height: CGFloat(h))
                        }
                    }
                    .frame(height: 10, alignment: .bottom)
                }

                if store.overlayShowProg {
                    ZStack(alignment: .leading) {
                        Capsule().fill(Color.white.opacity(0.16)).frame(height: 2.5)
                        Capsule().fill(accent).frame(width: CGFloat(105.0 * pct), height: 2.5)
                    }
                    .frame(width: 105)
                }
            }
            .frame(width: store.overlayLayout == "minimal" ? 86 : 110, alignment: .leading)
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 7)
        .background(
            Group {
                if store.overlayTheme == "gradient" {
                    LinearGradient(colors: [Color(red: 0.05, green: 0.06, blue: 0.12).opacity(cardAlpha), accent.opacity(0.32 * cardAlpha)], startPoint: .topLeading, endPoint: .bottomTrailing)
                } else {
                    Color(red: 0.05, green: 0.06, blue: 0.11).opacity(cardAlpha)
                }
            }
        )
        .cornerRadius(cardCorner)
        .overlay(
            RoundedRectangle(cornerRadius: cardCorner)
                .stroke(store.overlayTheme == "neon" ? accent : Color.white.opacity(0.18), lineWidth: store.overlayTheme == "neon" ? 1.5 : 1)
        )
        .shadow(color: store.overlayTheme == "neon" ? accent.opacity(0.45) : .black.opacity(0.65), radius: store.overlayTheme == "neon" ? 10 : 8, y: 4)
    }

    private func overlayLayerChip(id: String, icon: String, title: String, tint: Color, onRemove: @escaping () -> Void) -> some View {
        let selected = (store.overlaySelectedEl == id)
        return HStack(spacing: 5) {
            Button(action: { store.overlaySelectedEl = id }) {
                HStack(spacing: 4) {
                    Image(systemName: icon)
                        .font(.system(size: 10, weight: .bold))
                        .foregroundColor(tint)
                    Text(title)
                        .font(.system(size: 11, weight: .semibold))
                        .foregroundColor(.white)
                }
            }
            .buttonStyle(.plain)
            Button(action: onRemove) {
                Image(systemName: "xmark")
                    .font(.system(size: 9, weight: .black))
                    .foregroundColor(.white.opacity(0.72))
                    .padding(3)
                    .background(Color.white.opacity(0.12))
                    .clipShape(Circle())
            }
            .buttonStyle(.plain)
            .help(store.tr("Remove element", "Elementi kaldır"))
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 4)
        .background(selected ? tint.opacity(0.24) : Color.white.opacity(0.07))
        .cornerRadius(8)
        .overlay(RoundedRectangle(cornerRadius: 8).stroke(selected ? tint : Color.white.opacity(0.12), lineWidth: 1))
    }

    private func overlayRemoveBadge(onRemove: @escaping () -> Void) -> some View {
        Button(action: onRemove) {
            Image(systemName: "xmark.circle.fill")
                .font(.system(size: 16, weight: .bold))
                .foregroundColor(.white)
                .background(Circle().fill(Color.red))
        }
        .buttonStyle(.plain)
        .help(store.tr("Remove element", "Elementi kaldır"))
    }

    private func streamerElementsView(_ st: StudioState) -> some View {
        let overlayURL = store.buildOverlayURL(previewDark: false)
        let previewURL = store.buildOverlayURL(previewDark: true)
        let resW = max(320, Double(store.overlayResW) ?? 1920)
        let resH = max(240, Double(store.overlayResH) ?? 1080)
        let aspectRatio = max(0.45, min(2.4, resW / resH))
        let stageH: CGFloat = aspectRatio < 1.0 ? 440 : 390
        let stageW: CGFloat = min(740, stageH * CGFloat(aspectRatio))
        let ovAccentColor: Color = {
            switch store.overlayAccent {
            case "purple": return .purple
            case "cyan": return .cyan
            case "rose": return .pink
            case "amber": return .orange
            case "white": return .white
            default: return .green
            }
        }()
        let sbStatus = st.sheekbot_status
        let sbColor: Color = {
            if sbStatus.contains("SSE Canlı") || sbStatus.contains("Bağlandı") { return .green }
            if sbStatus.contains("401") || sbStatus.contains("403") || sbStatus.contains("Geçersiz") || sbStatus.contains("hatası") { return .red }
            if sbStatus.isEmpty || sbStatus == "Bağlı değil" { return .secondary }
            return .orange
        }()
        return VStack(spacing: 12) {
            // FULL-WIDTH STREAM CANVAS EDITOR
            VStack(spacing: 10) {
                // Clean Top Toolbar: + Add Element | Resolution | Style | Copy URL | Preview
                HStack(spacing: 8) {
                    Menu {
                        Button(action: { store.overlayElNp.toggle(); store.overlaySelectedEl = "np" }) {
                            Label(store.tr("Now Playing Card", "Çalan Şarkı Kartı"), systemImage: store.overlayElNp ? "checkmark.circle.fill" : "plus.circle")
                        }
                        Button(action: { store.overlayElFx.toggle(); store.overlaySelectedEl = "fx" }) {
                            Label(store.tr("Mic FX Badge", "Mikrofon FX Rozeti"), systemImage: store.overlayElFx ? "checkmark.circle.fill" : "plus.circle")
                        }
                        Button(action: { store.overlayElPad.toggle(); store.overlaySelectedEl = "pad" }) {
                            Label(store.tr("Soundpad Alert Popup", "Soundpad Ses Bildirimi"), systemImage: store.overlayElPad ? "checkmark.circle.fill" : "plus.circle")
                        }
                        Button(action: { store.overlayElVis.toggle(); store.overlaySelectedEl = "vis" }) {
                            Label(store.tr("Audio Visualizer Bar", "Ekolayzır Çubuğu"), systemImage: store.overlayElVis ? "checkmark.circle.fill" : "plus.circle")
                        }
                    } label: {
                        Label(store.tr("Add Element", "Element Ekle"), systemImage: "plus.circle.fill")
                            .font(.system(size: 12, weight: .bold))
                            .padding(.horizontal, 11)
                            .padding(.vertical, 6)
                            .background(LinearGradient(colors: [.purple, .indigo], startPoint: .leading, endPoint: .trailing))
                            .foregroundColor(.white)
                            .cornerRadius(9)
                    }
                    .menuStyle(.borderlessButton)
                    .fixedSize()

                    HStack(spacing: 4) {
                        TextField("1920", text: $store.overlayResW)
                            .textFieldStyle(.roundedBorder)
                            .font(.caption.monospaced())
                            .frame(width: 56)
                        Text("×").font(.caption.bold()).foregroundColor(.secondary)
                        TextField("1080", text: $store.overlayResH)
                            .textFieldStyle(.roundedBorder)
                            .font(.caption.monospaced())
                            .frame(width: 56)
                        Button("1080p") { store.overlayResW = "1920"; store.overlayResH = "1080" }.buttonStyle(.bordered).controlSize(.mini)
                        Button("9:16") { store.overlayResW = "1080"; store.overlayResH = "1920" }.buttonStyle(.bordered).controlSize(.mini)
                    }

                    Button(action: {
                        withAnimation(.easeInOut(duration: 0.2)) {
                            store.overlayShowStyleBar.toggle()
                        }
                    }) {
                        Label(store.tr("Style & Font", "Stil & Yazı"), systemImage: "paintbrush.fill")
                            .font(.system(size: 11, weight: .semibold))
                    }
                    .buttonStyle(.bordered)
                    .tint(store.overlayShowStyleBar ? .purple : nil)

                    Spacer()

                    Button(action: {
                        NSPasteboard.general.clearContents()
                        NSPasteboard.general.setString(overlayURL, forType: .string)
                        store.overlayCopied = true
                        DispatchQueue.main.asyncAfter(deadline: .now() + 2.0) {
                            store.overlayCopied = false
                        }
                    }) {
                        Label(
                            store.overlayCopied ? store.tr("Copied!", "Kopyalandı!") : store.tr("Copy OBS URL", "OBS URL Kopyala"),
                            systemImage: store.overlayCopied ? "checkmark.circle.fill" : "doc.on.doc.fill"
                        )
                        .font(.system(size: 11, weight: .bold))
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(store.overlayCopied ? .green : .purple)

                    Button(action: {
                        if let u = URL(string: previewURL) { NSWorkspace.shared.open(u) }
                    }) {
                        Label(store.tr("Preview", "Önizle"), systemImage: "safari.fill")
                            .font(.system(size: 11, weight: .bold))
                    }
                    .buttonStyle(.bordered)
                }

                // Active Elements Layer Bar (Select or Remove with ×)
                HStack(spacing: 6) {
                    Text(store.tr("ACTIVE LAYERS", "AKTİF ELEMENTLER"))
                        .font(.system(size: 10, weight: .bold))
                        .foregroundColor(.secondary)
                    if store.overlayElNp {
                        overlayLayerChip(id: "np", icon: "music.note", title: store.tr("Now Playing", "Şarkı Kartı"), tint: .green) {
                            store.overlayElNp = false
                        }
                    }
                    if store.overlayElFx {
                        overlayLayerChip(id: "fx", icon: "mic.fill", title: store.tr("Mic FX", "Mikrofon FX"), tint: .cyan) {
                            store.overlayElFx = false
                        }
                    }
                    if store.overlayElPad {
                        overlayLayerChip(id: "pad", icon: "speaker.wave.2.fill", title: "Soundpad", tint: .orange) {
                            store.overlayElPad = false
                        }
                    }
                    if store.overlayElVis {
                        overlayLayerChip(id: "vis", icon: "waveform", title: store.tr("Visualizer", "Ekolayzır"), tint: .purple) {
                            store.overlayElVis = false
                        }
                    }
                    if !store.overlayElNp && !store.overlayElFx && !store.overlayElPad && !store.overlayElVis {
                        Text(store.tr("Canvas is empty — click + Add Element", "Sahne boş — + Element Ekle ile ekle"))
                            .font(.caption2)
                            .foregroundColor(.secondary)
                    }
                    Spacer()
                    Button(action: {
                        store.overlayElNp = true
                        store.overlayX = 22.0; store.overlayY = 82.0
                        store.overlayFxX = 82.0; store.overlayFxY = 12.0
                        store.overlayPadX = 50.0; store.overlayPadY = 16.0
                        store.overlayVisX = 50.0; store.overlayVisY = 92.0
                        store.overlaySelectedEl = "np"
                    }) {
                        Label(store.tr("Reset Layout", "Sıfırla"), systemImage: "arrow.counterclockwise")
                            .font(.system(size: 10, weight: .semibold))
                    }
                    .buttonStyle(.plain)
                    .foregroundColor(.secondary)
                }
                .padding(.horizontal, 10)
                .padding(.vertical, 6)
                .background(Color.black.opacity(0.28))
                .cornerRadius(10)

                // BIG FULL-WIDTH INTERACTIVE STREAM SCREEN
                ZStack {
                    RoundedRectangle(cornerRadius: 16)
                        .fill(
                            LinearGradient(
                                colors: [Color(red: 0.05, green: 0.05, blue: 0.09), Color(red: 0.02, green: 0.02, blue: 0.05)],
                                startPoint: .topLeading,
                                endPoint: .bottomTrailing
                            )
                        )
                        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.purple.opacity(0.45), lineWidth: 1.5))

                    // Subtle Safe-Zone + Rule-of-Thirds Studio Grid
                    RoundedRectangle(cornerRadius: 10)
                        .stroke(Color.white.opacity(0.06), style: StrokeStyle(lineWidth: 1, dash: [4, 4]))
                        .padding(18)

                    Path { p in
                        p.move(to: CGPoint(x: stageW / 3, y: 0))
                        p.addLine(to: CGPoint(x: stageW / 3, y: stageH))
                        p.move(to: CGPoint(x: stageW * 2 / 3, y: 0))
                        p.addLine(to: CGPoint(x: stageW * 2 / 3, y: stageH))
                        p.move(to: CGPoint(x: 0, y: stageH / 3))
                        p.addLine(to: CGPoint(x: stageW, y: stageH / 3))
                        p.move(to: CGPoint(x: 0, y: stageH * 2 / 3))
                        p.addLine(to: CGPoint(x: stageW, y: stageH * 2 / 3))
                    }
                    .stroke(Color.white.opacity(0.05), style: StrokeStyle(lineWidth: 1, dash: [5, 5]))

                    // Bottom-right Resolution & Live Coordinate Watermark
                    VStack {
                        Spacer()
                        HStack {
                            Spacer()
                            Text("\(Int(resW)) × \(Int(resH))")
                                .font(.system(size: 10, weight: .bold, design: .monospaced))
                                .foregroundColor(.white.opacity(0.28))
                                .padding(.horizontal, 8)
                                .padding(.vertical, 4)
                                .background(Color.black.opacity(0.35))
                                .cornerRadius(6)
                                .padding(10)
                        }
                    }

                    // 1. Now Playing Card
                    if store.overlayElNp {
                        overlayPreviewNowPlaying(st, accent: ovAccentColor)
                            .scaleEffect(CGFloat(max(0.6, min(1.5, store.overlayScale))))
                            .overlay(
                                RoundedRectangle(cornerRadius: 12)
                                    .stroke(store.overlaySelectedEl == "np" ? Color.purple : Color.clear, lineWidth: 2)
                                    .scaleEffect(CGFloat(max(0.6, min(1.5, store.overlayScale))))
                            )
                            .overlay(alignment: .topTrailing) {
                                if store.overlaySelectedEl == "np" {
                                    overlayRemoveBadge { store.overlayElNp = false }
                                        .offset(x: 8, y: -8)
                                }
                            }
                            .position(x: stageW * CGFloat(store.overlayX / 100.0), y: stageH * CGFloat(store.overlayY / 100.0))
                            .contextMenu {
                                Button(role: .destructive) { store.overlayElNp = false } label: {
                                    Label(store.tr("Remove Element", "Elementi Kaldır"), systemImage: "trash")
                                }
                            }
                            .gesture(
                                DragGesture(minimumDistance: 0)
                                    .onChanged { g in
                                        store.overlaySelectedEl = "np"
                                        store.overlayX = max(10.0, min(90.0, Double(g.location.x / stageW) * 100.0))
                                        store.overlayY = max(10.0, min(90.0, Double(g.location.y / stageH) * 100.0))
                                    }
                            )
                    }

                    // 2. Mic FX Pill
                    if store.overlayElFx {
                        let fxLbl = st.mic_fx_preset == "clean" ? "ROBOT" : st.mic_fx_preset.uppercased()
                        HStack(spacing: 5) {
                            Text("🎙️").font(.system(size: 11))
                            Text("MIC FX: \(fxLbl)").font(.system(size: 11, weight: .black)).foregroundColor(.white)
                        }
                        .padding(.horizontal, 12)
                        .padding(.vertical, 6)
                        .background(Color(red: 0.04, green: 0.06, blue: 0.12).opacity(0.90))
                        .cornerRadius(99)
                        .overlay(RoundedRectangle(cornerRadius: 99).stroke(store.overlaySelectedEl == "fx" ? Color.purple : Color.cyan.opacity(0.8), lineWidth: 1.5))
                        .overlay(alignment: .topTrailing) {
                            if store.overlaySelectedEl == "fx" {
                                overlayRemoveBadge { store.overlayElFx = false }
                                    .offset(x: 6, y: -8)
                            }
                        }
                        .position(x: stageW * CGFloat(store.overlayFxX / 100.0), y: stageH * CGFloat(store.overlayFxY / 100.0))
                        .contextMenu {
                            Button(role: .destructive) { store.overlayElFx = false } label: {
                                Label(store.tr("Remove Element", "Elementi Kaldır"), systemImage: "trash")
                            }
                        }
                        .gesture(
                            DragGesture(minimumDistance: 0)
                                .onChanged { g in
                                    store.overlaySelectedEl = "fx"
                                    store.overlayFxX = max(8.0, min(92.0, Double(g.location.x / stageW) * 100.0))
                                    store.overlayFxY = max(6.0, min(94.0, Double(g.location.y / stageH) * 100.0))
                                }
                        )
                    }

                    // 3. Soundpad Alert Popup
                    if store.overlayElPad {
                        HStack(spacing: 6) {
                            Text("🔊").font(.system(size: 12))
                            Text("Air Horn").font(.system(size: 11, weight: .black)).foregroundColor(.white)
                        }
                        .padding(.horizontal, 12)
                        .padding(.vertical, 7)
                        .background(Color(red: 0.08, green: 0.05, blue: 0.14).opacity(0.92))
                        .cornerRadius(12)
                        .overlay(RoundedRectangle(cornerRadius: 12).stroke(store.overlaySelectedEl == "pad" ? Color.purple : Color.orange.opacity(0.8), lineWidth: 1.5))
                        .overlay(alignment: .topTrailing) {
                            if store.overlaySelectedEl == "pad" {
                                overlayRemoveBadge { store.overlayElPad = false }
                                    .offset(x: 6, y: -8)
                            }
                        }
                        .position(x: stageW * CGFloat(store.overlayPadX / 100.0), y: stageH * CGFloat(store.overlayPadY / 100.0))
                        .contextMenu {
                            Button(role: .destructive) { store.overlayElPad = false } label: {
                                Label(store.tr("Remove Element", "Elementi Kaldır"), systemImage: "trash")
                            }
                        }
                        .gesture(
                            DragGesture(minimumDistance: 0)
                                .onChanged { g in
                                    store.overlaySelectedEl = "pad"
                                    store.overlayPadX = max(8.0, min(92.0, Double(g.location.x / stageW) * 100.0))
                                    store.overlayPadY = max(6.0, min(94.0, Double(g.location.y / stageH) * 100.0))
                                }
                        )
                    }

                    // 4. Standalone Visualizer Strip
                    if store.overlayElVis {
                        HStack(spacing: 3) {
                            ForEach(0..<26, id: \.self) { i in
                                let h = 5.0 + abs(sin(Double(i) * 0.65 + st.current_pos * 5.0)) * 16.0
                                RoundedRectangle(cornerRadius: 2).fill(ovAccentColor).frame(width: 4, height: CGFloat(h))
                            }
                        }
                        .padding(.horizontal, 10)
                        .padding(.vertical, 6)
                        .frame(height: 28, alignment: .bottom)
                        .background(Color.black.opacity(0.70))
                        .cornerRadius(10)
                        .overlay(RoundedRectangle(cornerRadius: 10).stroke(store.overlaySelectedEl == "vis" ? Color.purple : Color.white.opacity(0.24), lineWidth: 1.5))
                        .overlay(alignment: .topTrailing) {
                            if store.overlaySelectedEl == "vis" {
                                overlayRemoveBadge { store.overlayElVis = false }
                                    .offset(x: 6, y: -8)
                            }
                        }
                        .position(x: stageW * CGFloat(store.overlayVisX / 100.0), y: stageH * CGFloat(store.overlayVisY / 100.0))
                        .contextMenu {
                            Button(role: .destructive) { store.overlayElVis = false } label: {
                                Label(store.tr("Remove Element", "Elementi Kaldır"), systemImage: "trash")
                            }
                        }
                        .gesture(
                            DragGesture(minimumDistance: 0)
                                .onChanged { g in
                                    store.overlaySelectedEl = "vis"
                                    store.overlayVisX = max(12.0, min(88.0, Double(g.location.x / stageW) * 100.0))
                                    store.overlayVisY = max(6.0, min(94.0, Double(g.location.y / stageH) * 100.0))
                                }
                        )
                    }
                }
                .frame(width: stageW, height: stageH)
                .clipped()

                // Collapsible Style & Font Drawer (only visible when user clicks Style & Font)
                if store.overlayShowStyleBar {
                    VStack(spacing: 8) {
                        HStack(spacing: 12) {
                            Picker(store.tr("Pattern", "Desen"), selection: $store.overlayTheme) {
                                Text("Glass").tag("glass")
                                Text("Cyber Neon").tag("neon")
                                Text("Gradient").tag("gradient")
                                Text("Dot Matrix").tag("dots")
                                Text("Stripes").tag("stripes")
                                Text("Matte").tag("solid")
                            }
                            .frame(width: 155)

                            Picker(store.tr("Font", "Yazı"), selection: $store.overlayFont) {
                                Text("Modern").tag("system")
                                Text("Mono").tag("mono")
                                Text("Rounded").tag("rounded")
                                Text("Serif").tag("serif")
                            }
                            .frame(width: 135)

                            Picker(store.tr("Color", "Renk"), selection: $store.overlayAccent) {
                                Text("Auto").tag("auto")
                                Text("Emerald").tag("green")
                                Text("Purple").tag("purple")
                                Text("Cyan").tag("cyan")
                                Text("Rose").tag("rose")
                                Text("Amber").tag("amber")
                                Text("White").tag("white")
                            }
                            .frame(width: 135)

                            HStack(spacing: 4) {
                                Text(store.tr("Scale", "Ölçek")).font(.caption2.bold()).foregroundColor(.secondary)
                                Slider(value: $store.overlayScale, in: 0.6...1.8, step: 0.05).frame(width: 90)
                            }
                        }

                        HStack(spacing: 14) {
                            HStack(spacing: 4) {
                                Text(store.tr("Alpha", "Saydam")).font(.caption2.bold()).foregroundColor(.secondary)
                                Slider(value: $store.overlayAlpha, in: 0.35...1.0, step: 0.05).frame(width: 85)
                            }
                            HStack(spacing: 4) {
                                Text(store.tr("Radius", "Köşe")).font(.caption2.bold()).foregroundColor(.secondary)
                                Slider(value: $store.overlayRadius, in: 6...28, step: 2).frame(width: 85)
                            }
                            Toggle(store.tr("Vinyl", "Vinil"), isOn: $store.overlayShowVinyl).toggleStyle(.checkbox)
                            Toggle(store.tr("Spectrum", "Spektrum"), isOn: $store.overlayShowSpec).toggleStyle(.checkbox)
                            Toggle(store.tr("Bounce", "Zıplama"), isOn: $store.overlayBounce).toggleStyle(.checkbox)
                            Toggle(store.tr("Always", "Hep Açık"), isOn: $store.overlayAlwaysShow).toggleStyle(.checkbox)
                        }
                        .font(.caption.weight(.semibold))
                    }
                    .padding(10)
                    .background(Color.black.opacity(0.32))
                    .cornerRadius(12)
                }
            }
            .padding(14)
            .background(Color.purple.opacity(0.07))
            .cornerRadius(16)
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.purple.opacity(0.28), lineWidth: 1))

            // 2. SheekBot Live Stream Triggers & Sound Library
            VStack(alignment: .leading, spacing: 10) {
                HStack {
                    Label("SHEEKBOT LIVE TRIGGERS (TWITCH / KICK / YOUTUBE)", systemImage: "antenna.radiowaves.left.and.right")
                        .font(.headline.bold())
                        .foregroundColor(.cyan)
                    Spacer()
                    HStack(spacing: 6) {
                        Circle().fill(sbColor).frame(width: 8, height: 8)
                        Text(sbStatus.isEmpty ? store.tr("Not connected", "Bağlı değil") : store.trStatus(sbStatus))
                            .font(.caption.weight(.bold))
                            .foregroundColor(sbColor)
                    }
                }

                Text(store.tr(
                    "Viewers can trigger !pad <sound> and !fx <preset> live via SheekBot SSE without opening any router ports.",
                    "İzleyicilerin port açmadan SheekBot SSE üzerinden canlı olarak !pad <ses> ve !fx <efekt> tetikleyebilir."
                ))
                .font(.caption)
                .foregroundColor(.secondary)

                HStack(spacing: 10) {
                    if st.sheekbot_configured {
                        Toggle(store.tr("Active", "Aktif"), isOn: Binding(
                            get: { st.sheekbot_enabled },
                            set: { store.post("sheekbot_config", payload: ["enabled": $0]) }
                        ))
                        .toggleStyle(.switch)
                        .fixedSize()

                        Button(action: { store.post("sheekbot_import_sounds") }) {
                            Label(store.tr("Import 72 Sounds", "72 Sesi İndir"), systemImage: "arrow.down.circle.fill")
                                .font(.system(size: 12, weight: .bold))
                        }
                        .buttonStyle(.borderedProminent)
                        .tint(.cyan)

                        Button(store.tr("Verify", "Doğrula")) {
                            store.post("sheekbot_test")
                        }
                        .buttonStyle(.bordered)
                    }

                    Spacer()

                    Button(action: {
                        store.settingsTab = "integrations"
                        store.showSettings = true
                    }) {
                        Label(store.tr("Token & Settings", "Token & Ayarlar"), systemImage: "gearshape.fill")
                            .font(.system(size: 12, weight: .semibold))
                    }
                    .buttonStyle(.bordered)
                }
            }
            .padding(16)
            .background(Color.cyan.opacity(0.07))
            .cornerRadius(16)
            .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.cyan.opacity(0.26), lineWidth: 1))
        }
    }

    private func mainStudioTabBar(_ st: StudioState) -> some View {
        let tabs: [(id: String, en: String, tr: String, icon: String, tint: Color, badge: String)] = [
            ("music", "Music & DJ", "Müzik & DJ", "music.note.list", .green, st.current_track.isEmpty ? "" : "●"),
            ("mic", "Mic Voice FX & Mixer", "Mikrofon FX & Mikser", "mic.badge.plus", .cyan, st.mic_fx_preset == "clean" ? "" : st.mic_fx_preset.uppercased()),
            ("soundboard", "Soundboard", "Soundboard", "square.grid.3x3.fill", .orange, "\(st.sounds.count)"),
            ("streamer", "Streamer Elements", "Streamer Elements", "tv.and.mediabox", .purple, st.sheekbot_enabled ? "LIVE" : "OBS"),
        ]
        return HStack(spacing: 10) {
            ForEach(tabs, id: \.id) { tab in
                let active = (store.mainTab == tab.id)
                Button(action: {
                    withAnimation(.spring(response: 0.30, dampingFraction: 0.82)) {
                        store.mainTab = tab.id
                    }
                }) {
                    HStack(spacing: 8) {
                        Image(systemName: tab.icon)
                            .font(.system(size: 14, weight: .bold))
                        Text(store.tr(tab.en, tab.tr))
                            .font(.system(size: 13, weight: .bold))
                        if !tab.badge.isEmpty {
                            Text(tab.badge)
                                .font(.system(size: 10, weight: .black, design: .monospaced))
                                .padding(.horizontal, 6)
                                .padding(.vertical, 2)
                                .background(active ? Color.black.opacity(0.28) : tab.tint.opacity(0.22))
                                .foregroundColor(active ? .white : tab.tint)
                                .cornerRadius(99)
                        }
                    }
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 10)
                    .background(active ? tab.tint.opacity(0.24) : Color.white.opacity(0.04))
                    .foregroundColor(active ? .white : .secondary)
                    .cornerRadius(12)
                    .overlay(
                        RoundedRectangle(cornerRadius: 12)
                            .stroke(active ? tab.tint : Color.white.opacity(0.08), lineWidth: active ? 1.6 : 1)
                    )
                }
                .buttonStyle(.plain)
                .onHover { inside in
                    if inside { NSCursor.pointingHand.set() } else { NSCursor.arrow.set() }
                }
            }
        }
    }

    private func micKnobRow() -> some View {
        HStack(spacing: 10) {
            Spacer(minLength: 0)
            RotaryKnob(
                title: "REVERB",
                valueText: "\(Int(store.micReverb * 100))%",
                tint: .cyan,
                value: $store.micReverb,
                range: 0...1,
                defaultValue: 0.0,
                onCommit: { store.post("settings", payload: ["mic_reverb": $0]) },
                onDragState: store.setDragging
            )
            RotaryKnob(
                title: "PITCH",
                valueText: String(format: "%+.1fst", store.micPitchSemi),
                tint: .purple,
                value: $store.micPitchSemi,
                range: -12...12,
                defaultValue: 0.0,
                onCommit: { store.post("settings", payload: ["mic_pitch_semi": $0]) },
                onDragState: store.setDragging
            )
            RotaryKnob(
                title: "RADIO/DRV",
                valueText: "\(Int(store.micDrive * 100))%",
                tint: .orange,
                value: $store.micDrive,
                range: 0...1,
                defaultValue: 0.0,
                onCommit: { store.post("settings", payload: ["mic_drive": $0]) },
                onDragState: store.setDragging
            )
            RotaryKnob(
                title: "ECHO",
                valueText: "\(Int(store.micEcho * 100))%",
                tint: .blue,
                value: $store.micEcho,
                range: 0...1,
                defaultValue: 0.0,
                onCommit: { store.post("settings", payload: ["mic_echo": $0]) },
                onDragState: store.setDragging
            )
            RotaryKnob(
                title: "CHORUS",
                valueText: "\(Int(store.micChorus * 100))%",
                tint: .mint,
                value: $store.micChorus,
                range: 0...1,
                defaultValue: 0.0,
                onCommit: { store.post("settings", payload: ["mic_chorus": $0]) },
                onDragState: store.setDragging
            )
            RotaryKnob(
                title: "ROBOT",
                valueText: "\(Int(store.micRobot * 100))%",
                tint: .pink,
                value: $store.micRobot,
                range: 0...1,
                defaultValue: 0.0,
                onCommit: { store.post("settings", payload: ["mic_robot": $0]) },
                onDragState: store.setDragging
            )
            RotaryKnob(
                title: "CRUSH",
                valueText: "\(Int(store.micBitcrush * 100))%",
                tint: .red,
                value: $store.micBitcrush,
                range: 0...1,
                defaultValue: 0.0,
                onCommit: { store.post("settings", payload: ["mic_bitcrush": $0]) },
                onDragState: store.setDragging
            )
            RotaryKnob(
                title: "TUNE",
                valueText: "\(Int(store.micAutotune * 100))%",
                tint: .cyan,
                value: $store.micAutotune,
                range: 0...1,
                defaultValue: 0.0,
                onCommit: { store.post("settings", payload: ["mic_autotune": $0]) },
                onDragState: store.setDragging
            )
            Spacer(minLength: 0)
        }
        .padding(.vertical, 12)
        .padding(.horizontal, 10)
        .background(Color.black.opacity(0.36))
        .cornerRadius(14)
        .overlay(RoundedRectangle(cornerRadius: 14).stroke(Color.cyan.opacity(0.28), lineWidth: 1))
    }

    private func micPresetPadButton(id: String, label: String, icon: String, isSelected: Bool) -> some View {
        let fg: Color = isSelected ? .black : .primary
        let iconFg: Color = isSelected ? .black : .cyan
        let bg: Color = isSelected ? Color.cyan : Color.white.opacity(0.06)
        let border: Color = isSelected ? Color.white.opacity(0.6) : Color.white.opacity(0.08)
        return Button(action: { store.post("mic_preset", payload: ["preset": id]) }) {
            HStack(spacing: 6) {
                Image(systemName: icon)
                    .font(.system(size: 13, weight: .bold))
                    .foregroundColor(iconFg)
                Text(store.trPreset(id, label))
                    .font(.system(size: 12, weight: .bold))
                    .lineLimit(1)
                Spacer(minLength: 0)
            }
            .padding(.horizontal, 10)
            .padding(.vertical, 10)
            .background(bg)
            .foregroundColor(fg)
            .cornerRadius(10)
            .overlay(RoundedRectangle(cornerRadius: 10).stroke(border, lineWidth: 1))
        }
        .buttonStyle(.plain)
        .onHover { inside in
            if inside { NSCursor.pointingHand.set() } else { NSCursor.arrow.set() }
        }
    }

    private func micStudioRack(_ st: StudioState) -> some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack(spacing: 12) {
                HStack(spacing: 8) {
                    Image(systemName: "waveform.and.mic")
                        .font(.title3)
                        .foregroundColor(.cyan)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(store.tr("PRO VOICE CHANGER & DSP RACK", "PRO MİKROFON SES EFEKT RACK'İ"))
                            .font(.system(size: 13, weight: .black, design: .rounded))
                            .foregroundColor(.white)
                        Text(store.tr("21 Studio Pedalboard Presets • Drag Knobs Up/Down • 2x Click to Reset", "21 Stüdyo Pedalboard Efekti • Knobları Yukarı/Aşağı Sürükle • 2x Tık Sıfırla"))
                            .font(.caption2)
                            .foregroundColor(.secondary)
                    }
                }
                Spacer()
                Toggle(store.tr("Hear Yourself (Monitor)", "Kendini Dinle (Monitor)"), isOn: Binding(
                    get: { st.mic_monitor },
                    set: { store.post("settings", payload: ["mic_monitor": $0]) }
                ))
                .toggleStyle(.switch)
                .controlSize(.small)

                Button(action: { store.post("mic_preset", payload: ["preset": "clean"]) }) {
                    Label(store.tr("Reset Clean", "Temizle"), systemImage: "arrow.counterclockwise")
                        .font(.caption.bold())
                }
                .buttonStyle(.bordered)
                .tint(.cyan)
                .controlSize(.small)
            }

            micKnobRow()

            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 8), count: 5), spacing: 8) {
                ForEach(micPresets, id: \.id) { preset in
                    micPresetPadButton(id: preset.id, label: preset.label, icon: preset.icon, isSelected: st.mic_fx_preset == preset.id)
                }
            }
        }
        .padding(16)
        .background(Color.white.opacity(0.05))
        .cornerRadius(16)
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.cyan.opacity(0.30), lineWidth: 1))
    }

    private func soundboardTopDeck(_ st: StudioState) -> some View {
        HStack(spacing: 14) {
            VStack(alignment: .leading, spacing: 4) {
                HStack(spacing: 8) {
                    Image(systemName: "square.grid.3x3.fill")
                        .font(.title3)
                        .foregroundColor(.orange)
                    Text("SOUNDBOARD LAUNCHPAD")
                        .font(.system(size: 14, weight: .black, design: .rounded))
                    Text("\(st.sounds.count)")
                        .font(.caption2.bold().monospaced())
                        .padding(.horizontal, 7)
                        .padding(.vertical, 2)
                        .background(Color.orange.opacity(0.24))
                        .foregroundColor(.orange)
                        .cornerRadius(99)
                }
                Text(store.tr("Click pad to play • Repeat within 3s to stop • Bind hotkeys with 1 click", "Çalmak için tıkla • 3 sn içinde tekrar basınca durur • Tek tıkla kısayol ata"))
                    .font(.caption2)
                    .foregroundColor(.secondary)

                HStack(spacing: 8) {
                    Button(action: { store.openFilePicker() }) {
                        Label(store.tr("Add Audio / MP4", "Ses / MP4 Ekle"), systemImage: "plus.circle.fill")
                            .font(.caption.bold())
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(.orange)
                    .controlSize(.regular)

                    Button(action: { store.post("stop_all") }) {
                        Label(store.tr("Stop All (Esc)", "Hepsini Durdur (Esc)"), systemImage: "stop.fill")
                            .font(.caption.bold())
                    }
                    .buttonStyle(.bordered)
                    .tint(.red)
                    .controlSize(.regular)

                    Toggle(store.tr("Overlap", "Üst Üste"), isOn: Binding(
                        get: { st.overlap },
                        set: { store.post("settings", payload: ["overlap": $0]) }
                    ))
                    .toggleStyle(.switch)
                    .controlSize(.small)
                }
                .padding(.top, 4)
            }

            Spacer()

            HStack(spacing: 10) {
                RotaryKnob(
                    title: store.tr("PAD VOL", "PAD SES"),
                    valueText: "\(Int(store.padGain * 100))%",
                    tint: .orange,
                    value: $store.padGain,
                    range: 0...1.5,
                    defaultValue: 1.0,
                    onCommit: { store.post("settings", payload: ["pad_gain": $0]) },
                    onDragState: store.setDragging
                )
                RotaryKnob(
                    title: store.tr("PAD PITCH", "PAD HIZ"),
                    valueText: String(format: "%.2fx", store.padPitch),
                    tint: .yellow,
                    value: $store.padPitch,
                    range: 0.7...1.4,
                    defaultValue: 1.0,
                    onCommit: { store.post("settings", payload: ["pad_pitch": $0]) },
                    onDragState: store.setDragging
                )
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .background(Color.black.opacity(0.35))
            .cornerRadius(12)
            .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.orange.opacity(0.30), lineWidth: 1))
        }
        .padding(14)
        .background(Color.orange.opacity(0.07))
        .cornerRadius(14)
        .overlay(RoundedRectangle(cornerRadius: 14).stroke(Color.orange.opacity(0.28), lineWidth: 1))
    }

    private func soundboardLaunchpad(_ st: StudioState) -> some View {
        let q = store.soundSearch.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        let filtered = st.sounds.filter { fn in
            if q.isEmpty { return true }
            let lbl = (st.labels[fn] ?? "").lowercased()
            return fn.lowercased().contains(q) || lbl.contains(q)
        }
        return VStack(alignment: .leading, spacing: 14) {
            soundboardTopDeck(st)

            HStack(spacing: 8) {
                Image(systemName: "magnifyingglass").foregroundColor(.orange)
                TextField(store.tr("Search sound clips by name or custom label...", "Efekt veya özel isim ara..."), text: $store.soundSearch)
                    .textFieldStyle(.plain)
                if !store.soundSearch.isEmpty {
                    Button(action: { store.soundSearch = "" }) {
                        Image(systemName: "xmark.circle.fill").foregroundColor(.secondary)
                    }
                    .buttonStyle(.plain)
                }
            }
            .padding(9)
            .background(Color.black.opacity(0.28))
            .cornerRadius(10)

            if filtered.isEmpty {
                VStack(spacing: 8) {
                    Image(systemName: "music.quarternote.3")
                        .font(.largeTitle)
                        .foregroundColor(.orange.opacity(0.6))
                    Text(store.tr("No clips found. Click 'Add Audio / MP4' to drop clips into your Launchpad.", "Efekt bulunamadı. 'Ses / MP4 Ekle' ile ses veya video klibi ekleyebilirsin."))
                        .font(.subheadline)
                        .foregroundColor(.secondary)
                }
                .frame(maxWidth: .infinity)
                .padding(.vertical, 36)
            } else {
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 255), spacing: 12)], spacing: 12) {
                    ForEach(filtered, id: \.self) { fname in
                        SoundCardView(
                            fname: fname,
                            customLabel: st.labels[fname] ?? "",
                            duration: st.durations[fname] ?? 0.0,
                            progress: st.playing_progress[fname] ?? 0.0,
                            isPlaying: st.playing.contains(fname),
                            isLoop: st.loops[fname] ?? false,
                            savedHotkey: st.hotkeys[fname] ?? "",
                            store: store
                        )
                    }
                }
            }
        }
        .padding(16)
        .background(Color.white.opacity(0.05))
        .cornerRadius(16)
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.orange.opacity(0.26), lineWidth: 1))
    }

    private func musicVolumeStrip() -> some View {
        let discordBlurple = Color(red: 0.345, green: 0.396, blue: 0.949)
        return HStack(spacing: 14) {
            HStack(spacing: 6) {
                Image(systemName: "headphones")
                    .font(.system(size: 13, weight: .bold))
                    .foregroundColor(.green)
                RotaryKnob(
                    title: store.tr("EAR VOL", "KULAKLIK"),
                    valueText: "\(Int(store.earMusicGain * 100))%",
                    tint: .green,
                    value: $store.earMusicGain,
                    range: 0...1.5,
                    defaultValue: 0.75,
                    onCommit: { store.post("settings", payload: ["music_gain": $0]) },
                    onDragState: store.setDragging
                )
            }

            Divider().frame(height: 52)

            HStack(spacing: 6) {
                DiscordLogoView(size: 26)
                RotaryKnob(
                    title: "DISCORD",
                    valueText: "\(Int(store.dcMusicGain * 100))%",
                    tint: discordBlurple,
                    value: $store.dcMusicGain,
                    range: 0...1.5,
                    defaultValue: 0.75,
                    onCommit: { store.post("settings", payload: ["dc_music_gain": $0]) },
                    onDragState: store.setDragging
                )
            }
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 6)
        .background(Color.black.opacity(0.32))
        .cornerRadius(12)
        .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.white.opacity(0.10), lineWidth: 1))
    }

    private func musicPlayerDeck(_ st: StudioState) -> some View {
        return VStack(spacing: 12) {
            // MODE SWITCHER: NORMAL PLAYBACK vs DJ MIX MODE
            HStack(spacing: 10) {
                HStack(spacing: 4) {
                    Button(action: {
                        withAnimation(.spring(response: 0.36, dampingFraction: 0.82)) {
                            store.isMixMode = false
                        }
                    }) {
                        Label(store.tr("Normal Mode", "Normal Çalma"), systemImage: "music.note")
                            .font(.system(size: 11, weight: .bold))
                            .padding(.horizontal, 12)
                            .padding(.vertical, 6)
                            .background(!store.isMixMode ? Color.green.opacity(0.88) : Color.clear)
                            .foregroundColor(!store.isMixMode ? .black : .secondary)
                            .cornerRadius(8)
                    }
                    .buttonStyle(.plain)

                    Button(action: {
                        withAnimation(.spring(response: 0.36, dampingFraction: 0.82)) {
                            store.isMixMode = true
                        }
                    }) {
                        Label(store.tr("DJ Mix Mode", "DJ Mix Modu"), systemImage: "dial.medium.fill")
                            .font(.system(size: 11, weight: .bold))
                            .padding(.horizontal, 12)
                            .padding(.vertical, 6)
                            .background(store.isMixMode ? Color.pink : Color.clear)
                            .foregroundColor(store.isMixMode ? .white : .secondary)
                            .cornerRadius(8)
                    }
                    .buttonStyle(.plain)
                }
                .padding(3)
                .background(Color.black.opacity(0.32))
                .cornerRadius(10)
                .overlay(RoundedRectangle(cornerRadius: 10).stroke(store.isMixMode ? Color.pink.opacity(0.45) : Color.white.opacity(0.08), lineWidth: 1))

                Spacer()

                musicVolumeStrip()
            }

            // COLLAPSIBLE SEARCH & LIBRARY DRAWER (BETWEEN TOP BAR & DECKS/MIXER)
            VStack(spacing: 8) {
                HStack(spacing: 8) {
                    Button(action: {
                        withAnimation(.spring(response: 0.30, dampingFraction: 0.84)) {
                            store.showLibraryDrawer.toggle()
                        }
                    }) {
                        HStack(spacing: 6) {
                            Image(systemName: store.showLibraryDrawer ? "chevron.down" : "chevron.right")
                                .font(.system(size: 11, weight: .bold))
                                .foregroundColor(.green)
                            Image(systemName: "magnifyingglass")
                                .foregroundColor(.green)
                            Text(store.tr("Search & Library Drawer", "Şarkı Ara & Kütüphane Çekmecesi"))
                                .font(.system(size: 12, weight: .bold))
                            if !st.search_results.isEmpty {
                                Text("\(st.search_results.count)")
                                    .font(.caption2.bold().monospaced())
                                    .padding(.horizontal, 6)
                                    .padding(.vertical, 1)
                                    .background(Color.green.opacity(0.22))
                                    .foregroundColor(.green)
                                    .cornerRadius(99)
                            }
                        }
                    }
                    .buttonStyle(.plain)
                    .onHover { inside in
                        if inside { NSCursor.pointingHand.set() } else { NSCursor.arrow.set() }
                    }

                    Spacer()

                    Button(action: {
                        withAnimation(.spring(response: 0.30, dampingFraction: 0.84)) { store.showLibraryDrawer = true }
                        store.loadLikedTracks()
                    }) {
                        HStack(spacing: 5) {
                            SpotifyLogoView(size: 14)
                            Text(store.tr("Liked Songs", "Beğenilenler"))
                                .font(.caption2.bold())
                        }
                    }
                    .buttonStyle(.bordered)
                    .controlSize(.small)

                    Button(action: {
                        withAnimation(.spring(response: 0.30, dampingFraction: 0.84)) { store.showLibraryDrawer = true }
                        store.loadPlaylists()
                    }) {
                        HStack(spacing: 5) {
                            SpotifyLogoView(size: 14)
                            Text(store.tr("My Playlists", "Playlistlerim"))
                                .font(.caption2.bold())
                        }
                    }
                    .buttonStyle(.bordered)
                    .controlSize(.small)
                }
                .padding(.horizontal, 12)
                .padding(.vertical, 8)
                .background(Color.black.opacity(0.30))
                .cornerRadius(10)
                .overlay(RoundedRectangle(cornerRadius: 10).stroke(store.showLibraryDrawer ? Color.green.opacity(0.38) : Color.white.opacity(0.08), lineWidth: 1))

                if store.showLibraryDrawer {
                HStack(spacing: 8) {
                    Image(systemName: "magnifyingglass")
                        .foregroundColor(.secondary)
                    TextField(store.tr("Search song, album or artist (Enter)...", "Şarkı, albüm veya sanatçı ara (Enter)..."), text: $store.musicQuery)
                        .textFieldStyle(.plain)
                        .onSubmit {
                            store.searchMusicNow()
                        }

                    if store.isSearchingMusic {
                        ProgressView().controlSize(.small)
                    }

                    Button(store.tr("Search", "Ara")) {
                        store.searchMusicNow()
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(.green)
                }
                .padding(10)
                .background(Color.black.opacity(0.28))
            .cornerRadius(10)

            if st.view_mode == "playlists" && !st.playlists.isEmpty {
                VStack(alignment: .leading, spacing: 8) {
                    Text(store.tr("YOUR PLAYLISTS (\(st.playlists.count)) — CLICK TO OPEN", "PLAYLISTLERİN (\(st.playlists.count)) — AÇMAK İÇİN TIKLA"))
                        .font(.system(size: 10, weight: .bold))
                        .foregroundColor(.secondary)

                    ScrollView(.vertical, showsIndicators: true) {
                        LazyVGrid(columns: [GridItem(.adaptive(minimum: 220), spacing: 10)], spacing: 10) {
                            ForEach(st.playlists) { pl in
                                Button(action: {
                                    store.listFilterQuery = ""
                                    store.post("spotify_playlist_tracks", payload: [
                                        "id": pl.id,
                                        "name": pl.name,
                                        "art": pl.art,
                                    ])
                                }) {
                                    HStack(spacing: 10) {
                                        Group {
                                            if let url = URL(string: pl.art), !pl.art.isEmpty {
                                                AsyncImage(url: url) { img in
                                                    img.resizable().scaledToFill()
                                                } placeholder: {
                                                    Color.white.opacity(0.1)
                                                }
                                            } else {
                                                ZStack {
                                                    Color.green.opacity(0.2)
                                                    Image(systemName: "music.note.list").foregroundColor(.green)
                                                }
                                            }
                                        }
                                        .frame(width: 48, height: 48)
                                        .cornerRadius(8)

                                        VStack(alignment: .leading, spacing: 3) {
                                            Text(pl.name)
                                                .font(.system(size: 13, weight: .bold))
                                                .foregroundColor(.primary)
                                                .lineLimit(1)
                                            Text(pl.count > 0 ? store.tr("\(pl.count) tracks", "\(pl.count) parça") : (pl.owner ?? "Playlist"))
                                                .font(.caption2)
                                                .foregroundColor(.secondary)
                                                .lineLimit(1)
                                        }

                                        Spacer(minLength: 4)

                                        Image(systemName: "chevron.right")
                                            .font(.caption.weight(.bold))
                                            .foregroundColor(.green)
                                    }
                                    .padding(8)
                                    .background(Color.white.opacity(0.06))
                                    .cornerRadius(12)
                                    .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.white.opacity(0.09), lineWidth: 1))
                                }
                                .buttonStyle(.plain)
                            }
                        }
                    }
                    .frame(maxHeight: 220)
                }
            } else if !st.search_results.isEmpty {
                let filteredTracks = st.search_results.filter {
                    store.listFilterQuery.isEmpty
                    || $0.title.localizedCaseInsensitiveContains(store.listFilterQuery)
                    || $0.artist.localizedCaseInsensitiveContains(store.listFilterQuery)
                }

                VStack(alignment: .leading, spacing: 8) {
                    HStack(spacing: 10) {
                        if st.view_mode == "playlist_detail" {
                            Button(action: {
                                store.listFilterQuery = ""
                                store.post("show_playlists")
                            }) {
                                Label(store.tr("Playlists", "Playlistler"), systemImage: "chevron.left")
                                    .font(.caption.weight(.semibold))
                            }
                            .buttonStyle(.bordered)
                            .controlSize(.small)

                            if let artStr = st.active_playlist?.art, let url = URL(string: artStr), !artStr.isEmpty {
                                AsyncImage(url: url) { img in
                                    img.resizable().scaledToFill()
                                } placeholder: {
                                    Color.white.opacity(0.1)
                                }
                                .frame(width: 28, height: 28)
                                .cornerRadius(6)
                            }
                        }

                        Text("\(store.trStatus(st.active_list_title).uppercased()) (\(filteredTracks.count)/\(st.search_results.count))")
                            .font(.system(size: 11, weight: .bold))
                            .foregroundColor(.green)
                            .lineLimit(1)

                        if let first = filteredTracks.first {
                            Button(action: {
                                store.post("play_track", payload: [
                                    "id": first.id,
                                    "uri": first.uri ?? "",
                                    "title": first.title,
                                    "artist": first.artist,
                                    "art": first.art,
                                    "duration": first.duration,
                                    "url": first.url,
                                ])
                            }) {
                                Label(store.tr("Play All", "Baştan Çal"), systemImage: "play.fill")
                                    .font(.caption2.weight(.bold))
                            }
                            .buttonStyle(.borderedProminent)
                            .tint(.green)
                            .controlSize(.small)

                            Button(action: {
                                if !st.automix_active {
                                    withAnimation(.spring(response: 0.36, dampingFraction: 0.82)) {
                                        store.isMixMode = true
                                    }
                                }
                                store.post("playlist_automix")
                            }) {
                                Label(
                                    st.automix_active
                                        ? store.tr("Stop Auto-Mix", "Auto-Mix Durdur")
                                        : store.tr("Auto-Mix Playlist", "Playlisti Mixle"),
                                    systemImage: st.automix_active ? "stop.fill" : "dial.medium.fill"
                                )
                                .font(.caption2.weight(.bold))
                            }
                            .buttonStyle(.borderedProminent)
                            .tint(st.automix_active ? .red : .pink)
                            .controlSize(.small)

                            if st.automix_active {
                                Button(action: { store.post("playlist_automix_next") }) {
                                    Label(store.tr("Mix Next", "Şimdi Geç"), systemImage: "forward.end.fill")
                                        .font(.caption2.weight(.bold))
                                }
                                .buttonStyle(.bordered)
                                .tint(.purple)
                                .controlSize(.small)
                            }
                        }

                        Toggle(isOn: Binding(
                            get: { st.shuffle_mode },
                            set: { store.post("settings", payload: ["shuffle_mode": $0]) }
                        )) {
                            Label(store.tr("Shuffle", "Karışık"), systemImage: "shuffle")
                                .font(.caption2)
                        }
                        .toggleStyle(.button)
                        .tint(.orange)
                        .controlSize(.small)

                        Spacer()

                        HStack(spacing: 5) {
                            Image(systemName: "line.3.horizontal.decrease.circle")
                                .font(.caption)
                                .foregroundColor(.green)
                            TextField(store.tr("Filter in list...", "Liste içinde ara..."), text: $store.listFilterQuery)
                                .textFieldStyle(.plain)
                                .font(.caption)
                                .frame(width: 165)
                            if !store.listFilterQuery.isEmpty {
                                Button(action: { store.listFilterQuery = "" }) {
                                    Image(systemName: "xmark.circle.fill")
                                        .font(.caption2)
                                        .foregroundColor(.secondary)
                                }
                                .buttonStyle(.plain)
                            }
                        }
                        .padding(.horizontal, 8)
                        .padding(.vertical, 4)
                        .background(Color.black.opacity(0.3))
                        .cornerRadius(8)
                    }

                    ScrollView(.vertical, showsIndicators: true) {
                        LazyVGrid(columns: [GridItem(.adaptive(minimum: 270), spacing: 8)], spacing: 8) {
                            ForEach(Array(filteredTracks.enumerated()), id: \.element.id) { idx, item in
                                let isCurrent = (item.title == st.current_track && !st.current_track.isEmpty)
                                HStack(spacing: 6) {
                                Button(action: {
                                    store.post("play_track", payload: [
                                        "id": item.id,
                                        "uri": item.uri ?? "",
                                        "title": item.title,
                                        "artist": item.artist,
                                        "art": item.art,
                                        "duration": item.duration,
                                        "url": item.url,
                                    ])
                                }) {
                                    HStack(spacing: 10) {
                                        Text("\(idx + 1)")
                                            .font(.caption2.monospacedDigit())
                                            .foregroundColor(isCurrent ? .green : .secondary)
                                            .frame(width: 22, alignment: .trailing)

                                        AsyncImage(url: URL(string: item.art)) { img in
                                            img.resizable().scaledToFill()
                                        } placeholder: {
                                            Color.white.opacity(0.1)
                                        }
                                        .frame(width: 40, height: 40)
                                        .cornerRadius(7)

                                        VStack(alignment: .leading, spacing: 2) {
                                            Text(item.title)
                                                .font(.system(size: 12, weight: .semibold))
                                                .foregroundColor(isCurrent ? .green : .primary)
                                                .lineLimit(1)
                                            Text("\(item.artist) • \(formatTime(item.duration))")
                                                .font(.caption2)
                                                .foregroundColor(.secondary)
                                                .lineLimit(1)
                                        }

                                        Spacer(minLength: 4)

                                        Image(systemName: isCurrent ? "waveform" : "play.circle.fill")
                                            .font(.title3)
                                            .foregroundColor(.green)
                                    }
                                    .contentShape(Rectangle())
                                }
                                .buttonStyle(.plain)

                                Menu {
                                    Button {
                                        store.post("play_track", payload: [
                                            "id": item.id, "uri": item.uri ?? "", "title": item.title,
                                            "artist": item.artist, "art": item.art, "duration": item.duration, "url": item.url,
                                        ])
                                    } label: {
                                        Label(store.tr("Play Now", "Şimdi Çal"), systemImage: "play.fill")
                                    }

                                    Button {
                                        store.post("queue_add", payload: [
                                            "id": item.id, "uri": item.uri ?? "", "title": item.title,
                                            "artist": item.artist, "art": item.art, "duration": item.duration, "url": item.url,
                                            "front": true,
                                        ])
                                    } label: {
                                        Label(store.tr("Play Next", "Hemen Sonra Çal"), systemImage: "text.insert")
                                    }

                                    Button {
                                        store.post("queue_add", payload: [
                                            "id": item.id, "uri": item.uri ?? "", "title": item.title,
                                            "artist": item.artist, "art": item.art, "duration": item.duration, "url": item.url,
                                            "front": false,
                                        ])
                                    } label: {
                                        Label(store.tr("Add to Queue", "Sıraya Ekle"), systemImage: "text.append")
                                    }

                                    Button {
                                        withAnimation(.spring(response: 0.36, dampingFraction: 0.82)) {
                                            store.isMixMode = true
                                        }
                                        store.post("deck_b_play", payload: [
                                            "id": item.id, "uri": item.uri ?? "", "title": item.title,
                                            "artist": item.artist, "art": item.art, "duration": item.duration, "url": item.url,
                                        ])
                                    } label: {
                                        Label(store.tr("Mix in Deck B (Mashup)", "Deck B'de Mixle (Mashup)"), systemImage: "dial.medium.fill")
                                    }

                                    Divider()

                                    Button {
                                        NSPasteboard.general.clearContents()
                                        NSPasteboard.general.setString("\(item.artist) - \(item.title)", forType: .string)
                                    } label: {
                                        Label(store.tr("Copy Title & Artist", "Şarkı Adını Kopyala"), systemImage: "doc.on.doc")
                                    }
                                } label: {
                                    Image(systemName: "ellipsis.circle")
                                        .font(.system(size: 16))
                                        .foregroundColor(.secondary)
                                }
                                .menuStyle(.borderlessButton)
                                .menuIndicator(.hidden)
                                .fixedSize()
                                }
                                .padding(8)
                                .background(isCurrent ? Color.green.opacity(0.16) : Color.white.opacity(0.06))
                                .cornerRadius(12)
                                .overlay(
                                    RoundedRectangle(cornerRadius: 12)
                                        .stroke(isCurrent ? Color.green.opacity(0.65) : Color.white.opacity(0.08), lineWidth: 1)
                                )
                                .onDrag {
                                    let dict: [String: Any] = [
                                        "id": item.id, "uri": item.uri ?? "", "title": item.title,
                                        "artist": item.artist, "art": item.art, "duration": item.duration, "url": item.url,
                                    ]
                                    let jsonStr = (try? JSONSerialization.data(withJSONObject: dict)).flatMap { String(data: $0, encoding: .utf8) } ?? ""
                                    return NSItemProvider(object: jsonStr as NSString)
                                }
                                .contextMenu {
                                    Button {
                                        store.post("play_track", payload: [
                                            "id": item.id, "uri": item.uri ?? "", "title": item.title,
                                            "artist": item.artist, "art": item.art, "duration": item.duration, "url": item.url,
                                        ])
                                    } label: {
                                        Label(store.tr("Play Now", "Şimdi Çal"), systemImage: "play.fill")
                                    }

                                    Button {
                                        store.post("queue_add", payload: [
                                            "id": item.id, "uri": item.uri ?? "", "title": item.title,
                                            "artist": item.artist, "art": item.art, "duration": item.duration, "url": item.url,
                                            "front": true,
                                        ])
                                    } label: {
                                        Label(store.tr("Play Next", "Hemen Sonra Çal"), systemImage: "text.insert")
                                    }

                                    Button {
                                        store.post("queue_add", payload: [
                                            "id": item.id, "uri": item.uri ?? "", "title": item.title,
                                            "artist": item.artist, "art": item.art, "duration": item.duration, "url": item.url,
                                            "front": false,
                                        ])
                                    } label: {
                                        Label(store.tr("Add to Queue", "Sıraya Ekle"), systemImage: "text.append")
                                    }

                                    Button {
                                        withAnimation(.spring(response: 0.36, dampingFraction: 0.82)) {
                                            store.isMixMode = true
                                        }
                                        store.post("deck_b_play", payload: [
                                            "id": item.id, "uri": item.uri ?? "", "title": item.title,
                                            "artist": item.artist, "art": item.art, "duration": item.duration, "url": item.url,
                                        ])
                                    } label: {
                                        Label(store.tr("Mix in Deck B (Mashup)", "Deck B'de Mixle (Mashup)"), systemImage: "dial.medium.fill")
                                    }

                                    Divider()

                                    Button {
                                        NSPasteboard.general.clearContents()
                                        NSPasteboard.general.setString("\(item.artist) - \(item.title)", forType: .string)
                                    } label: {
                                        Label(store.tr("Copy Title & Artist", "Şarkı Adını Kopyala"), systemImage: "doc.on.doc")
                                    }
                                }
                            }
                        }
                    }
                    .frame(maxHeight: 225)
                }
            }
            } // end showLibraryDrawer
            } // end drawer VStack

            // SINGLE DECK (NORMAL) OR SIDE-BY-SIDE DUAL DJ DECKS (DECK A | DECK B)
            HStack(alignment: .top, spacing: 12) {
                // ===== DECK A RECTANGLE =====
                deckACard(st)
                // ===== DECK B RECTANGLE (DJ MIX MODE ONLY) =====
                if store.isMixMode {
                    deckBCard(st)
                        .transition(.asymmetric(insertion: .move(edge: .trailing).combined(with: .opacity), removal: .opacity))
                }
            }
            .animation(.spring(response: 0.36, dampingFraction: 0.82), value: store.isMixMode)

            // SHARED DJ CROSSFADER + MIX RECORDER BAR (DJ MIX MODE ONLY)
            if store.isMixMode {
                crossfaderAndRecorderBar(st)
                    .transition(.opacity.combined(with: .move(edge: .top)))
            }

        }
        .padding(16)
        .background(Color.white.opacity(0.05))
        .cornerRadius(16)
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.white.opacity(0.10), lineWidth: 1))
    }

    private func mixerGrid(_ st: StudioState) -> some View {
        VStack(spacing: 10) {
            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 10), count: 5), spacing: 10) {
                GainCard(icon: "headphones", title: store.tr("Headphone Music", "Kulaklık Müziği"), subtitle: store.tr("Local only", "Sadece sana"), accent: .green, value: $store.earMusicGain, onEditing: store.setDragging) {
                    store.post("settings", payload: ["music_gain": $0])
                }
                GainCard(icon: "bubble.left.and.waveform.fill", title: store.tr("Discord Music", "Discord Müziği"), subtitle: store.tr("Sent to Discord", "Karşıya giden"), accent: .indigo, value: $store.dcMusicGain, onEditing: store.setDragging) {
                    store.post("settings", payload: ["dc_music_gain": $0])
                }
                GainCard(icon: "mic.fill", title: store.tr("Microphone", "Mikrofon"), subtitle: store.tr("Sent to Discord", "Karşıya giden"), accent: .cyan, value: $store.micGain, onEditing: store.setDragging) {
                    store.post("settings", payload: ["mic_gain": $0])
                }
                GainCard(icon: "sparkles", title: "Soundpad", subtitle: store.tr("Sound clips", "Efekt sesleri"), accent: .orange, value: $store.padGain, onEditing: store.setDragging) {
                    store.post("settings", payload: ["pad_gain": $0])
                }
                GainCard(icon: "cable.connector", title: store.tr("Virtual Input", "Sanal Giriş"), subtitle: "BH_IN", accent: .purple, value: $store.bhGain, onEditing: store.setDragging) {
                    store.post("settings", payload: ["bh_gain": $0])
                }
            }

            HStack(spacing: 16) {
                LevelMeterBar(title: store.tr("Music Stream", "Müzik Akışı"), value: st.levels.music, tint: .green)
                LevelMeterBar(title: store.tr("Headphone Out (OUT)", "Kulaklık Çıkışı (OUT)"), value: st.levels.ear, tint: .mint)
                LevelMeterBar(title: store.tr("Discord Line (SEND)", "Discord Hattı (SEND)"), value: st.levels.send, tint: .indigo)
            }
            .padding(12)
            .background(Color.white.opacity(0.05))
            .cornerRadius(12)
        }
    }

    private func deckACard(_ st: StudioState) -> some View {
                VStack(alignment: .leading, spacing: 10) {
                    HStack(spacing: 6) {
                        Text(store.isMixMode ? "DECK A" : store.tr("NOW PLAYING", "ŞU AN ÇALIYOR"))
                            .font(.system(size: 11, weight: .black, design: .rounded))
                            .padding(.horizontal, 9)
                            .padding(.vertical, 3)
                            .background(Color.green.opacity(0.24))
                            .foregroundColor(.green)
                            .cornerRadius(99)

                        if store.isMixMode {
                            Button(action: { store.post("settings", payload: ["deck_a_ear": !st.deck_a_ear]) }) {
                                Label(store.tr("Ear", "Kulak"), systemImage: "headphones")
                                    .font(.system(size: 10, weight: .bold))
                                    .padding(.horizontal, 7)
                                    .padding(.vertical, 2)
                                    .background(st.deck_a_ear ? Color.cyan.opacity(0.25) : Color.white.opacity(0.06))
                                    .foregroundColor(st.deck_a_ear ? .cyan : .secondary)
                                    .cornerRadius(99)
                            }
                            .buttonStyle(.plain)

                            Button(action: { store.post("settings", payload: ["deck_a_send": !st.deck_a_send]) }) {
                                Label(st.deck_a_send ? "ON AIR" : "CUE", systemImage: st.deck_a_send ? "antenna.radiowaves.left.and.right" : "ear.fill")
                                    .font(.system(size: 10, weight: .bold))
                                    .padding(.horizontal, 7)
                                    .padding(.vertical, 2)
                                    .background(st.deck_a_send ? Color.red.opacity(0.85) : Color.orange.opacity(0.24))
                                    .foregroundColor(st.deck_a_send ? .white : .orange)
                                    .cornerRadius(99)
                            }
                            .buttonStyle(.plain)
                        }

                        Spacer()

                        if !st.queue.isEmpty {
                            HStack(spacing: 4) {
                                Text(store.tr("Queue: \(st.queue.count)", "Sırada: \(st.queue.count)"))
                                    .font(.system(size: 10, weight: .bold))
                                    .foregroundColor(.orange)
                                Button(action: { store.post("queue_clear") }) {
                                    Image(systemName: "xmark.circle.fill")
                                        .font(.system(size: 10))
                                        .foregroundColor(.orange)
                                }
                                .buttonStyle(.plain)
                            }
                            .padding(.horizontal, 7)
                            .padding(.vertical, 2)
                            .background(Color.orange.opacity(0.18))
                            .cornerRadius(99)
                        }
                    }

                    ZStack {
                        if !store.deckAFlipped {
                            VStack(spacing: 8) {
                                ZStack(alignment: .bottom) {
                                    Group {
                                        if let url = URL(string: st.current_art), !st.current_art.isEmpty {
                                            AsyncImage(url: url) { img in
                                                img.resizable().scaledToFill()
                                            } placeholder: {
                                                Color.white.opacity(0.08)
                                            }
                                        } else {
                                            ZStack {
                                                RoundedRectangle(cornerRadius: 16).fill(Color.green.opacity(0.15))
                                                Image(systemName: "music.note").font(.largeTitle).foregroundColor(.green)
                                            }
                                        }
                                    }
                                    .frame(width: 112, height: 112)
                                    .cornerRadius(16)
                                    .shadow(color: Color.green.opacity(0.28), radius: 10)

                                    HStack(spacing: 4) {
                                        Image(systemName: "waveform").font(.system(size: 9, weight: .bold))
                                        Text(store.tr("Open Waveform", "Ses Grafiğini Aç")).font(.system(size: 9, weight: .bold))
                                    }
                                    .padding(.horizontal, 7)
                                    .padding(.vertical, 3)
                                    .background(Color.black.opacity(0.76))
                                    .foregroundColor(.green)
                                    .cornerRadius(99)
                                    .padding(.bottom, 5)
                                }
                                .contentShape(RoundedRectangle(cornerRadius: 16))
                                .help(store.tr("Click to flip & open interactive waveform", "Ses grafiğini açmak için tıkla"))
                                .onHover { inside in
                                    if inside { NSCursor.pointingHand.set() } else { NSCursor.arrow.set() }
                                }
                                .onTapGesture {
                                    withAnimation(.spring(response: 0.55, dampingFraction: 0.72)) {
                                        store.deckAFlipped = true
                                    }
                                }

                                VStack(spacing: 2) {
                                    Text(st.current_track.isEmpty ? store.tr("Drop a song here (Deck A)", "Deck A'ya şarkı sürükle veya seç") : st.current_track)
                                        .font(.system(size: 16, weight: .bold))
                                        .lineLimit(1)
                                    Text(st.current_artist.isEmpty ? store.trStatus(st.music_status) : st.current_artist)
                                        .font(.caption)
                                        .foregroundColor(.secondary)
                                        .lineLimit(1)
                                }

                                HStack(spacing: 10) {
                                    Button(action: {
                                        withAnimation(.spring(response: 1.35, dampingFraction: 0.82)) {
                                            store.deckACoinSpinDeg -= 360.0
                                        }
                                        store.post("next_track", payload: ["step": -1])
                                    }) {
                                        Image(systemName: "backward.fill")
                                    }
                                    .buttonStyle(.bordered)
                                    .controlSize(.small)

                                    Button(action: { store.post("toggle_pause") }) {
                                        Image(systemName: st.music_paused ? "play.fill" : "pause.fill")
                                            .font(.system(size: 14, weight: .bold))
                                            .frame(width: 28, height: 22)
                                    }
                                    .buttonStyle(.borderedProminent)
                                    .tint(.green)
                                    .controlSize(.regular)

                                    Button(action: {
                                        withAnimation(.spring(response: 1.35, dampingFraction: 0.82)) {
                                            store.deckACoinSpinDeg += 360.0
                                        }
                                        store.post("next_track", payload: ["step": 1])
                                    }) {
                                        Image(systemName: "forward.fill")
                                    }
                                    .buttonStyle(.bordered)
                                    .controlSize(.small)

                                    Button(action: { store.post("stop_music") }) {
                                        Image(systemName: "stop.fill")
                                    }
                                    .buttonStyle(.bordered)
                                    .tint(.red)
                                    .controlSize(.small)
                                }
                            }
                            .frame(maxWidth: .infinity)
                            .frame(height: 196)
                        } else {
                            DeckWaveformBackView(
                                title: st.current_track,
                                position: $store.seekDraft,
                                duration: st.current_duration,
                                cuePoint: st.deck_a_cue,
                                tint: .green,
                                hintText: store.tr("Drag to scrub • 2x Click: Cover", "Sürükle: İleri/Geri • 2x Tık: Albüm"),
                                backLabel: store.tr("Back to Cover", "Albüme Dön"),
                                onDragState: store.setSeeking,
                                onSeek: { sec in
                                    store.post("seek_music", payload: ["seconds": sec])
                                },
                                onFlipBack: {
                                    withAnimation(.spring(response: 0.55, dampingFraction: 0.72)) {
                                        store.deckAFlipped = false
                                    }
                                }
                            )
                            .rotation3DEffect(.degrees(180), axis: (x: 0, y: 1, z: 0))
                        }
                    }
                    .rotation3DEffect(.degrees((store.deckAFlipped ? 180 : 0) + store.deckACoinSpinDeg), axis: (x: 0, y: 1, z: 0), perspective: 0.45)

                    HStack(spacing: 6) {
                        Text(formatTime(store.seekDraft))
                            .font(.caption2.monospacedDigit())
                            .foregroundColor(.secondary)
                        Slider(
                            value: $store.seekDraft,
                            in: 0...max(1.0, st.current_duration),
                            onEditingChanged: { editing in
                                store.setSeeking(editing)
                                if !editing {
                                    store.post("seek_music", payload: ["seconds": store.seekDraft])
                                }
                            }
                        )
                        .tint(.green)
                        .disabled(st.current_duration <= 0)
                        Text(formatTime(st.current_duration))
                            .font(.caption2.monospacedDigit())
                            .foregroundColor(.secondary)
                    }

                    if store.isMixMode {
                        HStack(spacing: 4) {
                            ForEach([-10, -5, 5, 10], id: \.self) { delta in
                                Button(delta > 0 ? "+\(delta)s" : "\(delta)s") {
                                    store.post("seek_music", payload: ["delta": delta])
                                }
                                .buttonStyle(.bordered)
                                .controlSize(.mini)
                            }
                            Button(store.tr("SET CUE", "CUE")) {
                                store.post("settings", payload: ["deck_a_cue": st.current_pos])
                            }
                            .buttonStyle(.bordered)
                            .tint(.orange)
                            .controlSize(.mini)

                            Button("▶ \(formatTime(st.deck_a_cue))") {
                                store.post("seek_music", payload: ["seconds": st.deck_a_cue])
                            }
                            .buttonStyle(.borderedProminent)
                            .tint(.orange)
                            .controlSize(.mini)

                            Spacer(minLength: 2)

                            TextField("mm:ss", text: $store.deckATimeJump)
                                .textFieldStyle(.roundedBorder)
                                .font(.caption2.monospaced())
                                .frame(width: 54)
                                .onSubmit {
                                    if let sec = store.parseTimestamp(store.deckATimeJump) {
                                        store.post("seek_music", payload: ["seconds": sec])
                                        store.deckATimeJump = ""
                                    }
                                }
                        }
                        .transition(.opacity.combined(with: .move(edge: .top)))
                    }

                    HStack(spacing: 10) {
                        Toggle(store.tr("Auto Queue", "Otomatik sıra"), isOn: Binding(
                            get: { st.autoplay_next },
                            set: { store.post("settings", payload: ["autoplay_next": $0]) }
                        ))
                        .toggleStyle(.switch)
                        .controlSize(.mini)

                        Toggle(store.tr("Follow Spotify", "Spoti takip"), isOn: Binding(
                            get: { st.live_follow },
                            set: { store.post("settings", payload: ["live_follow": $0]) }
                        ))
                        .toggleStyle(.switch)
                        .controlSize(.mini)
                        Spacer()
                    }
                }
                .padding(12)
                .frame(maxWidth: .infinity, alignment: .leading)
                .background(store.isDeckADropTargeted ? Color.green.opacity(0.16) : Color.black.opacity(0.24))
                .cornerRadius(14)
                .overlay(RoundedRectangle(cornerRadius: 14).stroke(store.isDeckADropTargeted ? Color.green : Color.green.opacity(0.35), lineWidth: store.isDeckADropTargeted ? 2.5 : 1))
                .onDrop(of: [.plainText], isTargeted: $store.isDeckADropTargeted) { providers in
                    store.handleTrackDrop(providers, endpoint: "play_track")
                }

    }

    private func deckBCard(_ st: StudioState) -> some View {
        let deckBModes: [(id: String, en: String, tr: String, icon: String)] = [
            ("full", "Full", "Tam", "waveform"),
            ("vocal", "Vocal", "Vokal", "mic.fill"),
            ("beat", "Beat", "Beat", "hifispeaker.fill"),
        ]
        return
                VStack(alignment: .leading, spacing: 10) {
                    HStack(spacing: 6) {
                        Text("DECK B")
                            .font(.system(size: 11, weight: .black, design: .rounded))
                            .padding(.horizontal, 9)
                            .padding(.vertical, 3)
                            .background(Color.pink.opacity(0.24))
                            .foregroundColor(.pink)
                            .cornerRadius(99)

                        Button(action: { store.post("settings", payload: ["deck_b_ear": !st.deck_b_ear]) }) {
                            Label(store.tr("Ear", "Kulak"), systemImage: "headphones")
                                .font(.system(size: 10, weight: .bold))
                                .padding(.horizontal, 7)
                                .padding(.vertical, 2)
                                .background(st.deck_b_ear ? Color.cyan.opacity(0.25) : Color.white.opacity(0.06))
                                .foregroundColor(st.deck_b_ear ? .cyan : .secondary)
                                .cornerRadius(99)
                        }
                        .buttonStyle(.plain)

                        Button(action: { store.post("settings", payload: ["deck_b_send": !st.deck_b_send]) }) {
                            Label(st.deck_b_send ? "ON AIR" : store.tr("CUE (Private)", "Sadece Bana"), systemImage: st.deck_b_send ? "antenna.radiowaves.left.and.right" : "ear.fill")
                                .font(.system(size: 10, weight: .bold))
                                .padding(.horizontal, 7)
                                .padding(.vertical, 2)
                                .background(st.deck_b_send ? Color.red.opacity(0.85) : Color.orange.opacity(0.24))
                                .foregroundColor(st.deck_b_send ? .white : .orange)
                                .cornerRadius(99)
                        }
                        .buttonStyle(.plain)

                        Spacer()

                        HStack(spacing: 3) {
                            ForEach(deckBModes, id: \.id) { m in
                                let sel = (st.deck_b_mode == m.id)
                                Button(action: { store.post("settings", payload: ["deck_b_mode": m.id]) }) {
                                    Text(store.tr(m.en, m.tr))
                                        .font(.system(size: 10, weight: .bold))
                                        .padding(.horizontal, 6)
                                        .padding(.vertical, 2)
                                        .background(sel ? Color.pink : Color.white.opacity(0.08))
                                        .foregroundColor(sel ? .white : .secondary)
                                        .cornerRadius(6)
                                }
                                .buttonStyle(.plain)
                            }
                        }
                    }

                    ZStack {
                        if !store.deckBFlipped {
                            VStack(spacing: 8) {
                                ZStack(alignment: .bottom) {
                                    Group {
                                        if let url = URL(string: st.deck_b_art), !st.deck_b_art.isEmpty {
                                            AsyncImage(url: url) { img in
                                                img.resizable().scaledToFill()
                                            } placeholder: {
                                                Color.white.opacity(0.08)
                                            }
                                        } else {
                                            ZStack {
                                                RoundedRectangle(cornerRadius: 16).fill(Color.pink.opacity(0.16))
                                                Image(systemName: "dial.medium.fill").font(.largeTitle).foregroundColor(.pink)
                                            }
                                        }
                                    }
                                    .frame(width: 112, height: 112)
                                    .cornerRadius(16)
                                    .shadow(color: Color.pink.opacity(0.28), radius: 10)

                                    HStack(spacing: 4) {
                                        Image(systemName: "waveform").font(.system(size: 9, weight: .bold))
                                        Text(store.tr("Open Waveform", "Ses Grafiğini Aç")).font(.system(size: 9, weight: .bold))
                                    }
                                    .padding(.horizontal, 7)
                                    .padding(.vertical, 3)
                                    .background(Color.black.opacity(0.76))
                                    .foregroundColor(.pink)
                                    .cornerRadius(99)
                                    .padding(.bottom, 5)
                                }
                                .contentShape(RoundedRectangle(cornerRadius: 16))
                                .help(store.tr("Click to flip & open interactive waveform", "Ses grafiğini açmak için tıkla"))
                                .onHover { inside in
                                    if inside { NSCursor.pointingHand.set() } else { NSCursor.arrow.set() }
                                }
                                .onTapGesture {
                                    withAnimation(.spring(response: 0.55, dampingFraction: 0.72)) {
                                        store.deckBFlipped = true
                                    }
                                }

                                VStack(spacing: 2) {
                                    Text(st.deck_b_title.isEmpty ? store.tr("Drop a song here (Deck B)", "Deck B'ye şarkı sürükle veya yaz") : st.deck_b_title)
                                        .font(.system(size: 16, weight: .bold))
                                        .lineLimit(1)
                                    Text(st.deck_b_artist.isEmpty ? store.trStatus(st.deck_b_status) : st.deck_b_artist)
                                        .font(.caption)
                                        .foregroundColor(.secondary)
                                        .lineLimit(1)
                                }

                                HStack(spacing: 8) {
                                    Button(action: { store.post("deck_b_toggle_pause") }) {
                                        Image(systemName: st.deck_b_paused ? "play.fill" : "pause.fill")
                                            .font(.system(size: 14, weight: .bold))
                                            .frame(width: 28, height: 22)
                                    }
                                    .buttonStyle(.borderedProminent)
                                    .tint(.pink)
                                    .controlSize(.regular)
                                    .disabled(st.deck_b_title.isEmpty)

                                    Button(action: { store.post("deck_b_stop") }) {
                                        Image(systemName: "stop.fill")
                                    }
                                    .buttonStyle(.bordered)
                                    .tint(.red)
                                    .controlSize(.small)
                                    .disabled(st.deck_b_title.isEmpty)

                                    TextField(store.tr("Quick load...", "Hızlı yükle..."), text: $store.deckBQuery)
                                        .textFieldStyle(.roundedBorder)
                                        .font(.caption2)
                                        .frame(maxWidth: 160)
                                        .onSubmit {
                                            let q = store.deckBQuery.trimmingCharacters(in: .whitespacesAndNewlines)
                                            if !q.isEmpty { store.post("deck_b_play", payload: ["query": q]) }
                                        }
                                }
                            }
                            .frame(maxWidth: .infinity)
                            .frame(height: 196)
                        } else {
                            DeckWaveformBackView(
                                title: st.deck_b_title,
                                position: $store.deckBSeekDraft,
                                duration: st.deck_b_duration,
                                cuePoint: st.deck_b_cue,
                                tint: .pink,
                                hintText: store.tr("Drag to scrub • 2x Click: Cover", "Sürükle: İleri/Geri • 2x Tık: Albüm"),
                                backLabel: store.tr("Back to Cover", "Albüme Dön"),
                                onDragState: store.setSeeking,
                                onSeek: { sec in
                                    store.post("deck_b_seek", payload: ["seconds": sec])
                                },
                                onFlipBack: {
                                    withAnimation(.spring(response: 0.55, dampingFraction: 0.72)) {
                                        store.deckBFlipped = false
                                    }
                                }
                            )
                            .rotation3DEffect(.degrees(180), axis: (x: 0, y: 1, z: 0))
                        }
                    }
                    .rotation3DEffect(.degrees(store.deckBFlipped ? 180 : 0), axis: (x: 0, y: 1, z: 0), perspective: 0.45)

                    HStack(spacing: 6) {
                        Text(formatTime(store.deckBSeekDraft))
                            .font(.caption2.monospacedDigit())
                            .foregroundColor(.secondary)
                        Slider(
                            value: $store.deckBSeekDraft,
                            in: 0...max(1.0, st.deck_b_duration),
                            onEditingChanged: { editing in
                                store.setSeeking(editing)
                                if !editing {
                                    store.post("deck_b_seek", payload: ["seconds": store.deckBSeekDraft])
                                }
                            }
                        )
                        .tint(.pink)
                        .disabled(st.deck_b_duration <= 0)
                        Text(formatTime(st.deck_b_duration))
                            .font(.caption2.monospacedDigit())
                            .foregroundColor(.secondary)
                    }

                    HStack(spacing: 4) {
                        ForEach([-10, -5, 5, 10], id: \.self) { delta in
                            Button(delta > 0 ? "+\(delta)s" : "\(delta)s") {
                                store.post("deck_b_seek", payload: ["delta": delta])
                            }
                            .buttonStyle(.bordered)
                            .controlSize(.mini)
                            .disabled(st.deck_b_title.isEmpty)
                        }
                        Button(store.tr("SET CUE", "CUE")) {
                            store.post("settings", payload: ["deck_b_cue": st.deck_b_pos])
                        }
                        .buttonStyle(.bordered)
                        .tint(.orange)
                        .controlSize(.mini)
                        .disabled(st.deck_b_title.isEmpty)

                        Button("▶ \(formatTime(st.deck_b_cue))") {
                            store.post("deck_b_seek", payload: ["seconds": st.deck_b_cue])
                        }
                        .buttonStyle(.borderedProminent)
                        .tint(.orange)
                        .controlSize(.mini)
                        .disabled(st.deck_b_title.isEmpty)

                        Spacer(minLength: 2)

                        TextField("mm:ss", text: $store.deckBTimeJump)
                            .textFieldStyle(.roundedBorder)
                            .font(.caption2.monospaced())
                            .frame(width: 54)
                            .onSubmit {
                                if let sec = store.parseTimestamp(store.deckBTimeJump) {
                                    store.post("deck_b_seek", payload: ["seconds": sec])
                                    store.deckBTimeJump = ""
                                }
                            }
                    }

                    HStack(spacing: 10) {
                        HStack(spacing: 4) {
                            Text("Pitch").font(.caption2).foregroundColor(.secondary)
                            Slider(value: $store.deckBPitchSemi, in: -12...12, step: 0.5) { editing in
                                store.setDragging(editing)
                                store.post("settings", payload: ["deck_b_pitch_semi": store.deckBPitchSemi])
                            }
                            .tint(.purple)
                            .onChange(of: store.deckBPitchSemi) { _, v in store.post("settings", payload: ["deck_b_pitch_semi": v]) }
                            Text(String(format: "%+.1f", store.deckBPitchSemi)).font(.caption2.monospacedDigit()).foregroundColor(.purple)
                        }
                        HStack(spacing: 4) {
                            Text(store.tr("Vol", "Ses")).font(.caption2).foregroundColor(.secondary)
                            Slider(value: $store.deckBGain, in: 0...1.5, step: 0.02) { editing in
                                store.setDragging(editing)
                                store.post("settings", payload: ["deck_b_gain": store.deckBGain])
                            }
                            .tint(.pink)
                            .onChange(of: store.deckBGain) { _, v in store.post("settings", payload: ["deck_b_gain": v]) }
                            Text("\(Int(store.deckBGain * 100))%").font(.caption2.monospacedDigit()).foregroundColor(.pink)
                        }
                    }
                }
                .padding(12)
                .frame(maxWidth: .infinity, alignment: .leading)
                .background(store.isDeckBDropTargeted ? Color.pink.opacity(0.18) : Color.black.opacity(0.24))
                .cornerRadius(14)
                .overlay(RoundedRectangle(cornerRadius: 14).stroke(store.isDeckBDropTargeted ? Color.pink : Color.pink.opacity(0.35), lineWidth: store.isDeckBDropTargeted ? 2.5 : 1))
                .onDrop(of: [.plainText], isTargeted: $store.isDeckBDropTargeted) { providers in
                    store.handleTrackDrop(providers, endpoint: "deck_b_play")
                }
    }

    private func crossfaderAndRecorderBar(_ st: StudioState) -> some View {
        let anyPaused = st.music_paused || st.deck_b_paused
        return VStack(spacing: 12) {
            // PRO FL/ABLETON DJ CONSOLE: LEFT KNOBS | BIG CENTER PLAY + CROSSFADER | RIGHT KNOBS
            HStack(spacing: 14) {
                // LEFT WING: DECK A ROTARY KNOBS
                HStack(spacing: 8) {
                    RotaryKnob(
                        title: "A PITCH",
                        valueText: String(format: "%+.1fst", store.musicPitchSemi),
                        tint: .green,
                        value: $store.musicPitchSemi,
                        range: -12...12,
                        defaultValue: 0.0,
                        onCommit: { store.post("settings", payload: ["music_pitch_semi": $0]) },
                        onDragState: store.setDragging
                    )
                    RotaryKnob(
                        title: "A BASS",
                        valueText: "\(Int(store.musicBass * 100))%",
                        tint: .cyan,
                        value: $store.musicBass,
                        range: 0...1,
                        defaultValue: 0.0,
                        onCommit: { store.post("settings", payload: ["music_bass": $0]) },
                        onDragState: store.setDragging
                    )
                    RotaryKnob(
                        title: "FILTER",
                        valueText: "\(Int(store.musicLowpass * 100))%",
                        tint: .teal,
                        value: $store.musicLowpass,
                        range: 0...1,
                        defaultValue: 0.0,
                        onCommit: { store.post("settings", payload: ["music_lowpass": $0]) },
                        onDragState: store.setDragging
                    )
                }
                .padding(.horizontal, 10)
                .padding(.vertical, 8)
                .background(Color.black.opacity(0.32))
                .cornerRadius(12)
                .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.green.opacity(0.22), lineWidth: 1))

                // CENTER HERO: BIG CIRCULAR A+B PLAY BUTTON + CROSSFADER
                VStack(spacing: 10) {
                    HStack(spacing: 14) {
                        Button("◄ A (3s)") {
                            store.post("crossfade_to", payload: ["target": 0.0, "seconds": 3.0])
                        }
                        .buttonStyle(.bordered)
                        .tint(.green)
                        .controlSize(.small)

                        Button(action: { store.post("decks_sync_toggle") }) {
                            ZStack {
                                Circle()
                                    .fill(
                                        RadialGradient(
                                            colors: anyPaused
                                                ? [Color.green, Color.green.opacity(0.55)]
                                                : [Color.orange, Color.pink.opacity(0.75)],
                                            center: .topLeading,
                                            startRadius: 4,
                                            endRadius: 34
                                        )
                                    )
                                    .frame(width: 58, height: 58)
                                    .shadow(color: (anyPaused ? Color.green : Color.pink).opacity(0.45), radius: 10)
                                    .overlay(Circle().stroke(Color.white.opacity(0.35), lineWidth: 2))

                                VStack(spacing: 1) {
                                    Image(systemName: anyPaused ? "play.fill" : "pause.fill")
                                        .font(.system(size: 18, weight: .black))
                                        .foregroundColor(.white)
                                    Text("A+B")
                                        .font(.system(size: 8, weight: .black, design: .rounded))
                                        .foregroundColor(.white.opacity(0.92))
                                }
                            }
                        }
                        .buttonStyle(.plain)
                        .help(store.tr("Play / Pause Deck A and Deck B together", "Deck A ve Deck B'yi tek tuşla birlikte başlat / duraklat"))

                        Button("B ► (3s)") {
                            store.post("crossfade_to", payload: ["target": 1.0, "seconds": 3.0])
                        }
                        .buttonStyle(.bordered)
                        .tint(.pink)
                        .controlSize(.small)
                    }

                    HStack(spacing: 8) {
                        Text("A").font(.caption2.weight(.black)).foregroundColor(.green)
                        Slider(value: $store.crossfader, in: 0...1, step: 0.02) { editing in
                            store.setDragging(editing)
                            if editing { NSCursor.closedHand.set() } else { NSCursor.openHand.set() }
                            store.post("settings", payload: ["crossfader": store.crossfader])
                        }
                        .tint(.pink)
                        .onHover { hovering in
                            if hovering { NSCursor.openHand.set() } else { NSCursor.arrow.set() }
                        }
                        .onChange(of: store.crossfader) { _, v in
                            store.post("settings", payload: ["crossfader": v])
                        }
                        Button("50/50") {
                            store.crossfader = 0.5
                            store.post("settings", payload: ["crossfader": 0.5])
                        }
                        .buttonStyle(.bordered)
                        .controlSize(.mini)
                        Text("B").font(.caption2.weight(.black)).foregroundColor(.pink)
                    }
                }
                .frame(maxWidth: .infinity)
                .padding(.horizontal, 12)
                .padding(.vertical, 8)
                .background(Color.black.opacity(0.28))
                .cornerRadius(12)
                .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.white.opacity(0.10), lineWidth: 1))

                // RIGHT WING: DECK B ROTARY KNOBS
                HStack(spacing: 8) {
                    RotaryKnob(
                        title: "B PITCH",
                        valueText: String(format: "%+.1fst", store.deckBPitchSemi),
                        tint: .purple,
                        value: $store.deckBPitchSemi,
                        range: -12...12,
                        defaultValue: 0.0,
                        onCommit: { store.post("settings", payload: ["deck_b_pitch_semi": $0]) },
                        onDragState: store.setDragging
                    )
                    RotaryKnob(
                        title: "B VOL",
                        valueText: "\(Int(store.deckBGain * 100))%",
                        tint: .pink,
                        value: $store.deckBGain,
                        range: 0...1.5,
                        defaultValue: 0.85,
                        onCommit: { store.post("settings", payload: ["deck_b_gain": $0]) },
                        onDragState: store.setDragging
                    )
                    RotaryKnob(
                        title: "8D SPIN",
                        valueText: "\(Int(store.music8D * 100))%",
                        tint: .indigo,
                        value: $store.music8D,
                        range: 0...1,
                        defaultValue: 0.0,
                        onCommit: { store.post("settings", payload: ["music_8d": $0]) },
                        onDragState: store.setDragging
                    )
                }
                .padding(.horizontal, 10)
                .padding(.vertical, 8)
                .background(Color.black.opacity(0.32))
                .cornerRadius(12)
                .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.pink.opacity(0.24), lineWidth: 1))
            }

            // STUDIO BOTTOM STRIP: AUTO-DJ + MIX RECORDER (CLEAN GLASS CARDS)
            HStack(spacing: 12) {
                // AUTO-DJ CARD
                HStack(spacing: 8) {
                    Button(action: { store.post("playlist_automix") }) {
                        Label(
                            st.automix_active
                                ? store.tr("Stop Auto-DJ", "Auto-DJ Durdur")
                                : store.tr("Auto-DJ (BPM Mix)", "Auto-DJ (BPM Mix)"),
                            systemImage: st.automix_active ? "stop.fill" : "sparkles"
                        )
                        .font(.system(size: 12, weight: .bold))
                        .padding(.horizontal, 4)
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(st.automix_active ? .red : .purple)
                    .controlSize(.regular)

                    if st.automix_active {
                        Button(action: { store.post("playlist_automix_next") }) {
                            Label(store.tr("Mix Next", "Şimdi Geç"), systemImage: "forward.end.fill")
                                .font(.system(size: 12, weight: .bold))
                        }
                        .buttonStyle(.bordered)
                        .tint(.pink)
                        .controlSize(.regular)
                    }
                }
                .padding(.horizontal, 10)
                .padding(.vertical, 8)
                .background(Color.purple.opacity(0.10))
                .cornerRadius(12)
                .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.purple.opacity(0.32), lineWidth: 1))

                // MIX RECORDER CARD
                HStack(spacing: 10) {
                    Image(systemName: st.recording_active ? "record.circle.fill" : "waveform.badge.mic")
                        .font(.system(size: 14, weight: .bold))
                        .foregroundColor(st.recording_active ? .red : .pink)
                    Text(store.tr("Mix Recorder", "Mix Kayıt"))
                        .font(.system(size: 12, weight: .bold))
                        .foregroundColor(.primary)

                    HStack(spacing: 3) {
                        Button("MP3") { store.recordFormat = "mp3" }
                            .buttonStyle(.plain)
                            .font(.system(size: 11, weight: .bold))
                            .padding(.horizontal, 10)
                            .padding(.vertical, 5)
                            .background(store.recordFormat == "mp3" ? Color.blue : Color.white.opacity(0.08))
                            .foregroundColor(store.recordFormat == "mp3" ? .white : .secondary)
                            .cornerRadius(7)
                            .disabled(st.recording_active)

                        Button("WAV") { store.recordFormat = "wav" }
                            .buttonStyle(.plain)
                            .font(.system(size: 11, weight: .bold))
                            .padding(.horizontal, 10)
                            .padding(.vertical, 5)
                            .background(store.recordFormat == "wav" ? Color.blue : Color.white.opacity(0.08))
                            .foregroundColor(store.recordFormat == "wav" ? .white : .secondary)
                            .cornerRadius(7)
                            .disabled(st.recording_active)
                    }
                    .padding(2)
                    .background(Color.black.opacity(0.35))
                    .cornerRadius(8)

                    Button(action: { store.recordIncludeMic.toggle() }) {
                        Label(store.tr("+ Mic", "+ Mik"), systemImage: store.recordIncludeMic ? "checkmark.square.fill" : "square")
                            .font(.system(size: 11, weight: .bold))
                            .foregroundColor(store.recordIncludeMic ? .cyan : .secondary)
                    }
                    .buttonStyle(.plain)
                    .disabled(st.recording_active)

                    Button(action: {
                        if st.recording_active {
                            store.post("record_stop")
                        } else {
                            store.post("record_start", payload: [
                                "format": store.recordFormat,
                                "include_mic": store.recordIncludeMic,
                            ])
                        }
                    }) {
                        Label(
                            st.recording_active
                                ? store.tr("STOP \(formatTime(st.recording_seconds))", "DURDUR \(formatTime(st.recording_seconds))")
                                : store.tr("REC MIX", "MİXİ KAYDET"),
                            systemImage: st.recording_active ? "stop.fill" : "record.circle"
                        )
                        .font(.system(size: 12, weight: .bold))
                        .padding(.horizontal, 4)
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(st.recording_active ? .red : .pink)
                    .controlSize(.regular)

                    Button(action: { store.post("open_recordings") }) {
                        Label(store.tr("Folder", "Klasör"), systemImage: "folder.fill")
                            .font(.system(size: 11, weight: .semibold))
                    }
                    .buttonStyle(.bordered)
                    .controlSize(.regular)

                    Divider().frame(height: 18)

                    HStack(spacing: 2) {
                        Button("9:16") { store.videoAspect = "vertical" }
                            .buttonStyle(.plain)
                            .font(.system(size: 10, weight: .bold))
                            .padding(.horizontal, 6)
                            .padding(.vertical, 4)
                            .background(store.videoAspect == "vertical" ? Color.orange : Color.white.opacity(0.08))
                            .foregroundColor(store.videoAspect == "vertical" ? .white : .secondary)
                            .cornerRadius(5)
                        Button("16:9") { store.videoAspect = "landscape" }
                            .buttonStyle(.plain)
                            .font(.system(size: 10, weight: .bold))
                            .padding(.horizontal, 6)
                            .padding(.vertical, 4)
                            .background(store.videoAspect == "landscape" ? Color.orange : Color.white.opacity(0.08))
                            .foregroundColor(store.videoAspect == "landscape" ? .white : .secondary)
                            .cornerRadius(5)
                    }
                    .padding(2)
                    .background(Color.black.opacity(0.35))
                    .cornerRadius(7)

                    Button(action: {
                        store.post("export_mix_video", payload: ["aspect": store.videoAspect])
                    }) {
                        Label(
                            st.video_export_active
                                ? "\(Int(st.video_export_progress * 100))%"
                                : store.tr("Mix Video", "Video Al"),
                            systemImage: st.video_export_active ? "hourglass" : "film.stack"
                        )
                        .font(.system(size: 11, weight: .bold))
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(.orange)
                    .controlSize(.regular)
                    .disabled(st.video_export_active || st.recording_active)

                    if !st.last_video_path.isEmpty && !st.video_export_active {
                        Button(action: { store.post("open_last_video") }) {
                            Image(systemName: "play.rectangle.fill")
                                .font(.system(size: 12, weight: .bold))
                        }
                        .buttonStyle(.bordered)
                        .tint(.green)
                        .controlSize(.regular)
                        .help(store.tr("Open exported mix video", "Oluşturulan mix videosunu aç"))
                    }
                }
                .padding(.horizontal, 12)
                .padding(.vertical, 8)
                .background(Color.pink.opacity(0.08))
                .cornerRadius(12)
                .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.pink.opacity(0.28), lineWidth: 1))

                Spacer(minLength: 4)

                if st.video_export_active || !st.video_export_status.isEmpty {
                    Text(st.video_export_status)
                        .font(.system(size: 11, weight: .bold))
                        .foregroundColor(st.video_export_active ? .orange : .green)
                        .lineLimit(1)
                } else if !st.automix_status.isEmpty {
                    Text(store.trStatus(st.automix_status))
                        .font(.system(size: 11, weight: .bold))
                        .foregroundColor(.purple)
                        .lineLimit(1)
                } else if !st.recording_status.isEmpty {
                    Text(store.trStatus(st.recording_status))
                        .font(.system(size: 11, weight: .bold))
                        .foregroundColor(st.recording_active ? .red : .green)
                        .lineLimit(1)
                }
            }

            // SMART TIMESTAMP MIX STUDIO CARD (A mm:ss -> B mm:ss + Fade + BPM Sync)
            HStack(spacing: 12) {
                Label(store.tr("Smart Mix", "Akıllı Mix"), systemImage: "bolt.fill")
                    .font(.system(size: 12, weight: .black))
                    .foregroundColor(.yellow)

                HStack(spacing: 6) {
                    Text(store.tr("Deck A", "Deck A dk"))
                        .font(.system(size: 11, weight: .bold))
                        .foregroundColor(.green)
                    TextField("1:20", text: $store.smartMixA)
                        .textFieldStyle(.roundedBorder)
                        .font(.system(size: 12, weight: .semibold, design: .monospaced))
                        .frame(width: 68)
                }

                Image(systemName: "arrow.right")
                    .font(.system(size: 12, weight: .bold))
                    .foregroundColor(.secondary)

                HStack(spacing: 6) {
                    Text(store.tr("Deck B", "Deck B dk"))
                        .font(.system(size: 11, weight: .bold))
                        .foregroundColor(.pink)
                    TextField("0:15", text: $store.smartMixB)
                        .textFieldStyle(.roundedBorder)
                        .font(.system(size: 12, weight: .semibold, design: .monospaced))
                        .frame(width: 68)
                }

                HStack(spacing: 6) {
                    Text(store.tr("Fade (s)", "Geçiş (sn)"))
                        .font(.system(size: 11, weight: .bold))
                        .foregroundColor(.secondary)
                    TextField("6", text: $store.smartMixFade)
                        .textFieldStyle(.roundedBorder)
                        .font(.system(size: 12, weight: .semibold, design: .monospaced))
                        .frame(width: 48)
                }

                Button(action: {
                    let fadeVal = Double(store.smartMixFade.trimmingCharacters(in: .whitespaces)) ?? 6.0
                    store.post("smart_mix", payload: [
                        "a_at": store.smartMixA,
                        "b_from": store.smartMixB,
                        "fade": fadeVal,
                    ])
                }) {
                    Label(store.tr("Run Smart Mix", "Akıllı Mixle"), systemImage: "wand.and.stars")
                        .font(.system(size: 12, weight: .bold))
                        .padding(.horizontal, 6)
                }
                .buttonStyle(.borderedProminent)
                .tint(.orange)
                .controlSize(.regular)
                .disabled(st.current_track.isEmpty || st.deck_b_title.isEmpty)

                Spacer()
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 9)
            .background(Color.orange.opacity(0.08))
            .cornerRadius(12)
            .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.orange.opacity(0.28), lineWidth: 1))
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(Color.black.opacity(0.24))
        .cornerRadius(10)
    }

    private func fxSlider(
        title: String,
        valueText: String,
        tint: Color,
        value: Binding<Double>,
        range: ClosedRange<Double>,
        step: Double,
        settingKey: String
    ) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Text(title).font(.caption2).foregroundColor(.secondary)
                Spacer()
                Text(valueText).font(.caption2.monospacedDigit()).foregroundColor(tint)
            }
            Slider(value: value, in: range, step: step) { editing in
                store.setDragging(editing)
                store.post("settings", payload: [settingKey: value.wrappedValue])
            }
            .tint(tint)
            .onChange(of: value.wrappedValue) { _, v in
                store.post("settings", payload: [settingKey: v])
            }
        }
    }

    private func musicFxSection(_ st: StudioState) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                HStack(spacing: 6) {
                    Image(systemName: "waveform.and.magnifyingglass")
                        .foregroundColor(.purple)
                    Text(store.tr("LIVE MUSIC FX (PITCH • REVERB • BASS • 8D)", "CANLI ŞARKI FX (PITCH • REVERB • BASS • 8D)"))
                        .font(.caption.weight(.bold))
                        .foregroundColor(.secondary)
                }

                Spacer()

                Button(action: {
                    store.post("music_preset", payload: ["preset": "clean"])
                }) {
                    Label(store.tr("Reset FX", "FX Sıfırla"), systemImage: "arrow.counterclockwise")
                        .font(.caption2.weight(.semibold))
                }
                .buttonStyle(.bordered)
                .controlSize(.small)
            }

            LazyVGrid(columns: [GridItem(.adaptive(minimum: 125), spacing: 8)], spacing: 8) {
                ForEach(musicPresets, id: \.id) { preset in
                    let selected = (st.music_fx_preset == preset.id)
                    Button(action: {
                        store.post("music_preset", payload: ["preset": preset.id])
                    }) {
                        HStack(spacing: 6) {
                            Image(systemName: preset.icon)
                                .font(.caption)
                            Text(store.trMusicPreset(preset.id, preset.label))
                                .font(.caption.weight(.semibold))
                                .lineLimit(1)
                        }
                        .frame(maxWidth: .infinity)
                        .padding(.horizontal, 10)
                        .padding(.vertical, 7)
                        .background(selected ? Color.purple : Color.white.opacity(0.07))
                        .foregroundColor(selected ? .white : .primary)
                        .cornerRadius(10)
                    }
                    .buttonStyle(.plain)
                }
            }

            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 14), count: 5), spacing: 10) {
                fxSlider(
                    title: store.tr("Music Pitch", "Şarkı Tonu (Pitch)"),
                    valueText: String(format: "%+.1f st", store.musicPitchSemi),
                    tint: .purple,
                    value: $store.musicPitchSemi,
                    range: -12...12,
                    step: 0.5,
                    settingKey: "music_pitch_semi"
                )
                fxSlider(
                    title: store.tr("Reverb / Space", "Reverb / Yankı"),
                    valueText: "\(Int(store.musicReverb * 100))%",
                    tint: .cyan,
                    value: $store.musicReverb,
                    range: 0...1,
                    step: 0.02,
                    settingKey: "music_reverb"
                )
                fxSlider(
                    title: store.tr("Bass Boost", "Bass Güçlendir"),
                    valueText: "\(Int(store.musicBass * 100))%",
                    tint: .orange,
                    value: $store.musicBass,
                    range: 0...1,
                    step: 0.02,
                    settingKey: "music_bass"
                )
                fxSlider(
                    title: store.tr("Underwater (LPF)", "Su Altı (Filtre)"),
                    valueText: "\(Int(store.musicLowpass * 100))%",
                    tint: .blue,
                    value: $store.musicLowpass,
                    range: 0...1,
                    step: 0.02,
                    settingKey: "music_lowpass"
                )
                fxSlider(
                    title: store.tr("8D Surround", "8D Çevresel"),
                    valueText: "\(Int(store.music8D * 100))%",
                    tint: .mint,
                    value: $store.music8D,
                    range: 0...1,
                    step: 0.02,
                    settingKey: "music_8d"
                )
            }
        }
        .padding(14)
        .background(Color.white.opacity(0.05))
        .cornerRadius(16)
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.purple.opacity(0.28), lineWidth: 1))
    }

    private func micFxSection(_ st: StudioState) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                HStack(spacing: 6) {
                    Image(systemName: "wand.and.stars")
                        .foregroundColor(.cyan)
                    Text(store.tr("LIVE MIC FX (AUDIO SENT TO DISCORD)", "CANLI MİKROFON FX (DISCORD'A GİDEN SES)"))
                        .font(.caption.weight(.bold))
                        .foregroundColor(.secondary)
                    Text(st.has_pedalboard ? "Pedalboard Studio DSP" : "Native DSP")
                        .font(.system(size: 10, weight: .semibold))
                        .padding(.horizontal, 7)
                        .padding(.vertical, 2)
                        .background(Color.cyan.opacity(0.16))
                        .foregroundColor(.cyan)
                        .cornerRadius(6)
                }

                Spacer()

                Button(action: {
                    store.post("mic_preset", payload: ["preset": "clean"])
                }) {
                    Label(store.tr("Reset", "Sıfırla"), systemImage: "arrow.counterclockwise")
                        .font(.caption2.weight(.semibold))
                }
                .buttonStyle(.bordered)
                .controlSize(.small)

                Toggle(store.tr("Hear Yourself (Monitor)", "Kendini Duy (Monitör)"), isOn: Binding(
                    get: { st.mic_monitor },
                    set: { store.post("settings", payload: ["mic_monitor": $0]) }
                ))
                .toggleStyle(.switch)
                .controlSize(.small)
            }

            LazyVGrid(columns: [GridItem(.adaptive(minimum: 125), spacing: 8)], spacing: 8) {
                ForEach(micPresets, id: \.id) { preset in
                    let selected = (st.mic_fx_preset == preset.id)
                    Button(action: {
                        store.post("mic_preset", payload: ["preset": preset.id])
                    }) {
                        HStack(spacing: 6) {
                            Image(systemName: preset.icon)
                                .font(.caption)
                            Text(store.trPreset(preset.id, preset.label))
                                .font(.caption.weight(.semibold))
                                .lineLimit(1)
                        }
                        .frame(maxWidth: .infinity)
                        .padding(.horizontal, 10)
                        .padding(.vertical, 7)
                        .background(selected ? Color.cyan : Color.white.opacity(0.07))
                        .foregroundColor(selected ? .black : .primary)
                        .cornerRadius(10)
                    }
                    .buttonStyle(.plain)
                }
            }

            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 14), count: 4), spacing: 10) {
                fxSlider(
                    title: store.tr("Reverb / Echo", "Reverb / Yankı"),
                    valueText: "\(Int(store.micReverb * 100))%",
                    tint: .cyan,
                    value: $store.micReverb,
                    range: 0...1,
                    step: 0.02,
                    settingKey: "mic_reverb"
                )
                fxSlider(
                    title: store.tr("Voice Pitch", "Ses Tonu (Pitch)"),
                    valueText: String(format: "%+.1f st", store.micPitchSemi),
                    tint: .purple,
                    value: $store.micPitchSemi,
                    range: -12...12,
                    step: 0.5,
                    settingKey: "mic_pitch_semi"
                )
                fxSlider(
                    title: store.tr("Radio / Drive", "Telsiz / Drive"),
                    valueText: "\(Int(store.micDrive * 100))%",
                    tint: .orange,
                    value: $store.micDrive,
                    range: 0...1,
                    step: 0.02,
                    settingKey: "mic_drive"
                )
                fxSlider(
                    title: store.tr("Echo / Delay", "Eko / Gecikme"),
                    valueText: "\(Int(store.micEcho * 100))%",
                    tint: .mint,
                    value: $store.micEcho,
                    range: 0...1,
                    step: 0.02,
                    settingKey: "mic_echo"
                )
                fxSlider(
                    title: store.tr("Chorus / Wide", "Chorus / Geniş"),
                    valueText: "\(Int(store.micChorus * 100))%",
                    tint: .indigo,
                    value: $store.micChorus,
                    range: 0...1,
                    step: 0.02,
                    settingKey: "mic_chorus"
                )
                fxSlider(
                    title: store.tr("Robot (Ring Mod)", "Robot Mod"),
                    valueText: "\(Int(store.micRobot * 100))%",
                    tint: .teal,
                    value: $store.micRobot,
                    range: 0...1,
                    step: 0.02,
                    settingKey: "mic_robot"
                )
                fxSlider(
                    title: store.tr("Bitcrush / Lo-Fi", "Bitcrush / Tost"),
                    valueText: "\(Int(store.micBitcrush * 100))%",
                    tint: .pink,
                    value: $store.micBitcrush,
                    range: 0...1,
                    step: 0.02,
                    settingKey: "mic_bitcrush"
                )
                fxSlider(
                    title: "Auto-Tune",
                    valueText: "\(Int(store.micAutotune * 100))%",
                    tint: .cyan,
                    value: $store.micAutotune,
                    range: 0...1,
                    step: 0.02,
                    settingKey: "mic_autotune"
                )
            }
        }
        .padding(14)
        .background(Color.white.opacity(0.05))
        .cornerRadius(16)
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.cyan.opacity(0.22), lineWidth: 1))
    }

    private func routingCard(
        icon: String,
        title: String,
        subtitle: String,
        tint: Color,
        items: [AudioDeviceItem],
        selection: Binding<Int>
    ) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(spacing: 8) {
                ZStack {
                    RoundedRectangle(cornerRadius: 8)
                        .fill(tint.opacity(0.18))
                        .frame(width: 28, height: 28)
                    Image(systemName: icon)
                        .font(.system(size: 13, weight: .bold))
                        .foregroundColor(tint)
                }
                VStack(alignment: .leading, spacing: 1) {
                    Text(title)
                        .font(.system(size: 12, weight: .bold))
                        .foregroundColor(.primary)
                    Text(subtitle)
                        .font(.system(size: 10))
                        .foregroundColor(.secondary)
                        .lineLimit(1)
                }
                Spacer()
            }

            Picker(title, selection: selection) {
                ForEach(items) { item in
                    Text("[\(item.index)] \(item.name)").tag(item.index)
                }
            }
            .labelsHidden()
            .frame(maxWidth: .infinity)
        }
        .padding(12)
        .background(Color.black.opacity(0.32))
        .cornerRadius(12)
        .overlay(RoundedRectangle(cornerRadius: 12).stroke(tint.opacity(0.28), lineWidth: 1))
    }

    private func routingPanel(_ st: StudioState) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(spacing: 10) {
                Image(systemName: "cable.connector.horizontal")
                    .font(.title3)
                    .foregroundColor(.green)
                VStack(alignment: .leading, spacing: 2) {
                    HStack(spacing: 8) {
                        Text(store.tr("AUDIO ROUTING PATCHBAY", "SES YÖNLENDİRME PATCHBAY"))
                            .font(.system(size: 13, weight: .black, design: .rounded))
                        HStack(spacing: 4) {
                            Circle()
                                .fill(st.virtual_cable_found ? Color.green : Color.orange)
                                .frame(width: 6, height: 6)
                            Text(st.virtual_cable_found
                                 ? store.tr("Virtual Cable Ready", "Sanal Kablo Hazır")
                                 : store.tr("Virtual Cable Missing", "Sanal Kablo Yok"))
                                .font(.system(size: 10, weight: .bold))
                                .foregroundColor(st.virtual_cable_found ? .green : .orange)
                        }
                        .padding(.horizontal, 8)
                        .padding(.vertical, 2)
                        .background((st.virtual_cable_found ? Color.green : Color.orange).opacity(0.14))
                        .cornerRadius(99)
                    }
                    Text(store.tr("44.1 / 48 kHz Auto Sample-Rate Resampling • Independent Ear & Broadcast Buses", "44.1 / 48 kHz Otomatik Örnekleme • Bağımsız Kulaklık ve Yayın Hatları"))
                        .font(.caption2)
                        .foregroundColor(.secondary)
                }

                Spacer()

                Button(action: { store.post("auto_setup") }) {
                    Label(store.tr("Auto-Setup", "Otomatik Diz"), systemImage: "wand.and.stars")
                        .font(.caption.weight(.bold))
                }
                .buttonStyle(.borderedProminent)
                .tint(.green)
                .controlSize(.regular)

                Button(action: { store.post("rescan_devices") }) {
                    Label(store.tr("Reset Streams", "Akışı Sıfırla"), systemImage: "arrow.clockwise")
                        .font(.caption.weight(.semibold))
                }
                .buttonStyle(.bordered)
                .controlSize(.regular)

                Toggle(store.tr("Broadcast (SEND)", "Yayın (SEND)"), isOn: Binding(
                    get: { st.send_enabled },
                    set: { store.post("devices", payload: ["send_enabled": $0]) }
                ))
                .toggleStyle(.switch)
                .controlSize(.small)
            }

            LazyVGrid(columns: [GridItem(.flexible(), spacing: 10), GridItem(.flexible(), spacing: 10)], spacing: 10) {
                routingCard(
                    icon: "headphones",
                    title: store.tr("Headphones Output (OUT)", "Kulaklık Çıkışı (OUT)"),
                    subtitle: store.tr("Your local ears & private DJ CUE", "Sadece senin kulağın & gizli DJ CUE"),
                    tint: .green,
                    items: st.devices.outputs,
                    selection: Binding(
                        get: { st.out_device },
                        set: { store.post("devices", payload: ["out_device": $0]) }
                    )
                )
                routingCard(
                    icon: "antenna.radiowaves.left.and.right",
                    title: store.tr("Discord / Virtual Cable (SEND)", "Discord / Sanal Kablo (SEND)"),
                    subtitle: store.tr("Select this as Mic in Discord / OBS / Games", "Discord / OBS / Oyunlarda Mikrofon seç"),
                    tint: .purple,
                    items: st.devices.outputs,
                    selection: Binding(
                        get: { st.send_device },
                        set: { store.post("devices", payload: ["send_device": $0]) }
                    )
                )
                routingCard(
                    icon: "mic.fill",
                    title: store.tr("Hardware Microphone (MIC)", "Fiziksel Mikrofon (MIC)"),
                    subtitle: store.tr("Processed through 21 live Pedalboard FX", "21 canlı Pedalboard efektinden geçer"),
                    tint: .cyan,
                    items: st.devices.inputs,
                    selection: Binding(
                        get: { st.mic_device },
                        set: { store.post("devices", payload: ["mic_device": $0]) }
                    )
                )
                routingCard(
                    icon: "arrow.triangle.2.circlepath",
                    title: store.tr("Virtual Input Return (BH_IN)", "Sanal Giriş Hattı (BH_IN)"),
                    subtitle: store.tr("Optional secondary virtual audio return", "İsteğe bağlı ikincil sanal ses girişi"),
                    tint: .orange,
                    items: st.devices.inputs,
                    selection: Binding(
                        get: { st.bh_device },
                        set: { store.post("devices", payload: ["bh_device": $0]) }
                    )
                )
            }
        }
        .padding(16)
        .background(Color.white.opacity(0.05))
        .cornerRadius(16)
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Color.green.opacity(0.24), lineWidth: 1))
    }

    private func soundpadSection(_ st: StudioState) -> some View {
        let filtered = st.sounds.filter { fn in
            store.soundSearch.isEmpty
            || fn.localizedCaseInsensitiveContains(store.soundSearch)
            || (st.labels[fn] ?? "").localizedCaseInsensitiveContains(store.soundSearch)
        }
        return VStack(alignment: .leading, spacing: 10) {
            HStack(spacing: 12) {
                Text(store.tr("SOUNDPAD CLIPS (\(filtered.count))", "SOUNDPAD EFEKTLERİ (\(filtered.count))"))
                    .font(.caption.weight(.bold))
                    .foregroundColor(.secondary)

                HStack(spacing: 6) {
                    Image(systemName: "tuningfork")
                        .font(.caption)
                        .foregroundColor(.orange)
                    Text("Pitch: \(String(format: "%.2fx", store.padPitch))")
                        .font(.caption.monospacedDigit())
                        .foregroundColor(.orange)
                    Slider(value: $store.padPitch, in: 0.7...1.4, step: 0.02) { editing in
                        store.setDragging(editing)
                        store.post("settings", payload: ["pad_pitch": store.padPitch])
                    }
                    .frame(width: 110)
                    .tint(.orange)
                    .onChange(of: store.padPitch) { _, val in
                        store.post("settings", payload: ["pad_pitch": val])
                    }
                    Button("1.0x") {
                        store.padPitch = 1.0
                        store.post("settings", payload: ["pad_pitch": 1.0])
                    }
                    .buttonStyle(.bordered)
                    .controlSize(.mini)
                }
                .padding(.horizontal, 10)
                .padding(.vertical, 4)
                .background(Color.white.opacity(0.05))
                .cornerRadius(8)

                Spacer()

                TextField(store.tr("Search clips...", "Efekt ara..."), text: $store.soundSearch)
                    .textFieldStyle(.roundedBorder)
                    .frame(width: 210)
            }

            if filtered.isEmpty {
                Text(store.tr("No clips yet. Use 'Add Audio / MP4' at the top right.", "Henüz efekt yok. Sağ üstteki 'Ses / MP4 Ekle' butonunu kullan."))
                    .font(.subheadline)
                    .foregroundColor(.secondary)
                    .padding(.vertical, 20)
            } else {
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 255), spacing: 10)], spacing: 10) {
                    ForEach(filtered, id: \.self) { fname in
                        SoundCardView(
                            fname: fname,
                            customLabel: st.labels[fname] ?? "",
                            duration: st.durations[fname] ?? 0.0,
                            progress: st.playing_progress[fname] ?? 0.0,
                            isPlaying: st.playing.contains(fname),
                            isLoop: st.loops[fname] ?? false,
                            savedHotkey: st.hotkeys[fname] ?? "",
                            store: store
                        )
                    }
                }
            }
        }
    }
}

struct SettingsSheetView: View {
    @ObservedObject var store: StudioStore
    let st: StudioState
    @Environment(\.dismiss) var dismiss

    private var liveState: StudioState { store.state ?? st }

    var body: some View {
        let cur = liveState
        VStack(alignment: .leading, spacing: 14) {
            HStack {
                Image(systemName: "slider.horizontal.3")
                    .foregroundColor(.green)
                    .font(.title2)
                Text(store.tr("Studio & Engine Settings", "Stüdyo ve Ses Motoru Ayarları"))
                    .font(.title3.bold())
                Spacer()
                Button(store.tr("Done", "Kapat")) { dismiss() }
                    .buttonStyle(.borderedProminent)
                    .tint(.green)
            }

            Divider()

            // MODERN 3-TAB SETTINGS SWITCHER
            HStack(spacing: 6) {
                ForEach([
                    ("audio", store.tr("Audio & Engine", "Ses & Motor"), "waveform.path.ecg"),
                    ("integrations", store.tr("Integrations (Spotify / SheekBot)", "Entegrasyonlar (Spotify / SheekBot)"), "bolt.horizontal.circle.fill"),
                    ("system", store.tr("Updates & Logs", "Güncelleme & Loglar"), "terminal.fill"),
                ], id: \.0) { tab in
                    let active = (store.settingsTab == tab.0)
                    Button(action: { store.settingsTab = tab.0 }) {
                        Label(tab.1, systemImage: tab.2)
                            .font(.system(size: 12, weight: .bold))
                            .padding(.horizontal, 12)
                            .padding(.vertical, 7)
                            .background(active ? Color.green.opacity(0.22) : Color.white.opacity(0.05))
                            .foregroundColor(active ? .green : .secondary)
                            .cornerRadius(9)
                            .overlay(RoundedRectangle(cornerRadius: 9).stroke(active ? Color.green.opacity(0.55) : Color.white.opacity(0.08), lineWidth: 1))
                    }
                    .buttonStyle(.plain)
                }
                Spacer()
            }

            ScrollView {
            VStack(alignment: .leading, spacing: 14) {
            if store.settingsTab == "audio" {
            // Engine Actions
            VStack(alignment: .leading, spacing: 8) {
                Text(store.tr("AUDIO ENGINE CONTROLS", "SES MOTORU YÖNETİMİ"))
                    .font(.caption.bold())
                    .foregroundColor(.secondary)

                HStack(spacing: 10) {
                    Button(action: { store.post("restart_engine") }) {
                        Label(store.tr("Restart Engine", "Motoru Yeniden Başlat"), systemImage: "arrow.clockwise.circle.fill")
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(.orange)

                    Button(action: { store.post("rescan_devices") }) {
                        Label(store.tr("Reset Audio Streams", "Ses Akışını Sıfırla"), systemImage: "waveform.path.ecg")
                    }
                    .buttonStyle(.bordered)

                    Button(action: { store.post("clear_cache") }) {
                        Label(store.tr("Clear Sound Cache", "Ses Önbelleğini Temizle"), systemImage: "trash")
                    }
                    .buttonStyle(.bordered)
                }
            }
            .padding(12)
            .background(Color.white.opacity(0.05))
            .cornerRadius(12)

            // DSP & Playback Preferences
            VStack(alignment: .leading, spacing: 10) {
                Text(store.tr("AUDIO & PLAYBACK PREFERENCES", "SES VE OYNATMA TERCİHLERİ"))
                    .font(.caption.bold())
                    .foregroundColor(.secondary)

                Toggle(store.tr("Auto-Queue Next Track", "Otomatik Sıradaki Şarkıya Geç"), isOn: Binding(
                    get: { cur.autoplay_next },
                    set: { store.post("settings", payload: ["autoplay_next": $0]) }
                ))

                Toggle(store.tr("Follow External Spotify App", "Harici Spotify Uygulamasını Takip Et"), isOn: Binding(
                    get: { cur.live_follow },
                    set: { store.post("settings", payload: ["live_follow": $0]) }
                ))

                Toggle(store.tr("Overlap Soundpad Clips", "Soundpad Seslerini Üst Üste Çal"), isOn: Binding(
                    get: { cur.overlap },
                    set: { store.post("settings", payload: ["overlap": $0]) }
                ))

                Toggle(store.tr("Master Output Limiter (Anti-Clip)", "Çıkış Limitleyici (Patlama Önleyici)"), isOn: Binding(
                    get: { cur.limiter_enabled ?? true },
                    set: { store.post("settings", payload: ["limiter_enabled": $0]) }
                ))

                HStack {
                    Text(store.tr("Global Stop / Mute Hotkey (Esc always works)", "Genel Durdurma Tuşu (Esc her zaman çalışır)"))
                        .font(.subheadline)
                    Spacer()
                    if store.capturingStopHotkey {
                        Button(action: { store.capturingStopHotkey = false }) {
                            Label(store.tr("Press key...", "Tuşa bas..."), systemImage: "keyboard.badge.ellipsis")
                                .font(.caption.weight(.bold))
                        }
                        .buttonStyle(.borderedProminent)
                        .tint(.orange)
                        .controlSize(.small)
                    } else {
                        Button(action: {
                            store.capturingHotkeyFor = nil
                            store.capturingStopHotkey = true
                        }) {
                            Label(cur.stop_hotkey.isEmpty
                                  ? store.tr("Set Key", "Tuş Ata")
                                  : cur.stop_hotkey.uppercased(),
                                  systemImage: "keyboard")
                                .font(.caption.weight(.semibold).monospaced())
                        }
                        .buttonStyle(.bordered)
                        .tint(cur.stop_hotkey.isEmpty ? .secondary : .red)
                        .controlSize(.small)

                        if !cur.stop_hotkey.isEmpty {
                            Button(action: { store.post("settings", payload: ["stop_hotkey": ""]) }) {
                                Image(systemName: "xmark.circle.fill")
                                    .font(.caption)
                                    .foregroundColor(.secondary)
                            }
                            .buttonStyle(.plain)
                        }
                    }
                }

                HStack {
                    Text(store.tr("Mic Noise Gate Threshold", "Mikrofon Gürültü Kapısı"))
                        .font(.subheadline)
                    Spacer()
                    Text(String(format: "%.0f%%", (cur.noise_gate ?? 0.0) * 100))
                        .font(.caption.monospacedDigit())
                        .foregroundColor(.secondary)
                }
                Slider(value: Binding(
                    get: { cur.noise_gate ?? 0.0 },
                    set: { store.post("settings", payload: ["noise_gate": $0]) }
                ), in: 0...0.25)
                .tint(.green)
            }
            .padding(12)
            .background(Color.white.opacity(0.05))
            .cornerRadius(12)
            } // end audio tab

            if store.settingsTab == "integrations" {
            // SheekBot Integration (Twitch / Kick / YouTube Stream Bot)
            VStack(alignment: .leading, spacing: 10) {
                HStack {
                    Label(store.tr("SHEEKBOT STREAM INTEGRATION (LOCAL TOKEN)", "SHEEKBOT YAYIN ENTEGRASYONU (YEREL TOKEN)"), systemImage: "antenna.radiowaves.left.and.right")
                        .font(.caption.bold())
                        .foregroundColor(.purple)
                    Spacer()
                    let sbStatus = cur.sheekbot_status
                    let sbColor: Color = {
                        if sbStatus.contains("SSE Canlı") || sbStatus.contains("Doğrulandı") {
                            return .green
                        } else if sbStatus.contains("401") || sbStatus.contains("403") || sbStatus.contains("Geçersiz") || sbStatus.contains("hata") {
                            return .red
                        } else if sbStatus.isEmpty || sbStatus == "Bağlı değil" {
                            return .secondary
                        } else {
                            return .orange
                        }
                    }()
                    HStack(spacing: 5) {
                        Circle()
                            .fill(sbColor)
                            .frame(width: 7, height: 7)
                        Text(sbStatus.isEmpty
                             ? store.tr("Not connected", "Bağlı değil")
                             : store.trStatus(sbStatus))
                            .font(.caption2.weight(.semibold))
                            .foregroundColor(sbColor)
                    }
                }

                Text(store.tr(
                    "Paste your listen-only SheekBot app token (sbk_...). Stored locally in config.json (0600) and verified strictly from Python via /api/app/v1/me.",
                    "Sadece dinleme yetkili SheekBot uygulama (app) token'ını (sbk_...) yapıştır. Sadece yerel config.json (0600) içine kaydedilir ve Python motorundan /api/app/v1/me ile doğrulanır."
                ))
                .font(.caption2)
                .foregroundColor(.secondary)

                HStack(spacing: 8) {
                    Text(store.tr("Server URL", "Sunucu URL"))
                        .font(.caption2.bold())
                        .foregroundColor(.secondary)
                    TextField("https://sheekbot.com", text: $store.sheekbotBaseURLDraft)
                        .textFieldStyle(.roundedBorder)
                        .font(.caption.monospaced())
                }

                HStack(spacing: 8) {
                    SecureField(
                        cur.sheekbot_token_hint.isEmpty
                            ? "sbk_..."
                            : store.tr("Saved (\(cur.sheekbot_token_hint)) — paste new app token to replace", "Kayıtlı (\(cur.sheekbot_token_hint)) — değiştirmek için yeni app token yapıştır"),
                        text: $store.sheekbotTokenDraft
                    )
                    .textFieldStyle(.roundedBorder)
                    .font(.caption.monospaced())

                    Button(action: {
                        let tok = store.sheekbotTokenDraft.trimmingCharacters(in: .whitespacesAndNewlines)
                        let burl = store.sheekbotBaseURLDraft.trimmingCharacters(in: .whitespacesAndNewlines)
                        store.post("sheekbot_config", payload: [
                            "token": tok,
                            "base_url": burl,
                            "enabled": true,
                        ]) {
                            store.sheekbotTokenDraft = ""
                        }
                    }) {
                        Label(store.tr("Save & Verify", "Kaydet & Doğrula"), systemImage: "checkmark.shield.fill")
                            .font(.caption.weight(.bold))
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(.purple)
                    .controlSize(.small)

                    if cur.sheekbot_configured {
                        Button(store.tr("Test", "Test")) {
                            store.post("sheekbot_test")
                        }
                        .buttonStyle(.bordered)
                        .controlSize(.small)

                        Button(action: { store.post("sheekbot_import_sounds") }) {
                            Label(store.tr("Import Sounds", "Sesleri İndir"), systemImage: "arrow.down.circle.fill")
                                .font(.caption.weight(.semibold))
                        }
                        .buttonStyle(.bordered)
                        .tint(.cyan)
                        .controlSize(.small)

                        Button(store.tr("Clear", "Temizle")) {
                            store.post("sheekbot_config", payload: ["clear": true])
                        }
                        .buttonStyle(.bordered)
                        .tint(.red)
                        .controlSize(.small)
                    }
                }

                HStack(spacing: 12) {
                    Toggle(store.tr("Enable SheekBot Triggers", "SheekBot Tetiklemelerini Aktif Et"), isOn: Binding(
                        get: { cur.sheekbot_enabled },
                        set: { store.post("sheekbot_config", payload: ["enabled": $0]) }
                    ))
                    .font(.caption)
                    Spacer()
                    Text(store.tr("Temp Mic FX Duration: \(Int(cur.sheekbot_fx_duration))s", "Geçici Mik FX Süresi: \(Int(cur.sheekbot_fx_duration)) sn"))
                        .font(.caption2.monospacedDigit())
                        .foregroundColor(.secondary)
                    Stepper("", value: Binding(
                        get: { cur.sheekbot_fx_duration },
                        set: { store.post("sheekbot_config", payload: ["fx_duration": $0]) }
                    ), in: 5...60, step: 5)
                    .labelsHidden()
                }
            }
            .padding(12)
            .background(Color.purple.opacity(0.08))
            .cornerRadius(12)
            .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.purple.opacity(0.28), lineWidth: 1))

            // Spotify API Credentials (stored locally in config.json with 0600 permissions)
            VStack(alignment: .leading, spacing: 8) {
                HStack(spacing: 6) {
                    SpotifyLogoView(size: 16)
                    Text(store.tr("SPOTIFY API CREDENTIALS (LOCAL ONLY)", "SPOTIFY API ANAHTARLARI (SADECE YEREL)"))
                        .font(.caption.bold())
                        .foregroundColor(.secondary)
                    Spacer()
                    HStack(spacing: 4) {
                        Circle()
                            .fill(cur.spotify_configured ? Color.green : Color.orange)
                            .frame(width: 7, height: 7)
                        Text(cur.spotify_configured
                             ? store.tr("Configured", "Ayarlandı")
                             : store.tr("Not configured", "Ayarlanmadı"))
                            .font(.caption2.weight(.semibold))
                            .foregroundColor(cur.spotify_configured ? .green : .orange)
                    }
                }

                HStack(spacing: 8) {
                    TextField(store.tr("Spotify Client ID", "Spotify Client ID"), text: $store.spotifyClientIdDraft)
                        .textFieldStyle(.roundedBorder)
                        .font(.caption.monospaced())
                    SecureField(store.tr("Spotify Client Secret", "Spotify Client Secret"), text: $store.spotifyClientSecretDraft)
                        .textFieldStyle(.roundedBorder)
                        .font(.caption.monospaced())
                }

                HStack(spacing: 8) {
                    TextField("Redirect URI", text: $store.spotifyRedirectDraft)
                        .textFieldStyle(.roundedBorder)
                        .font(.caption.monospaced())

                    Button(action: {
                        store.post("spotify_config", payload: [
                            "client_id": store.spotifyClientIdDraft,
                            "client_secret": store.spotifyClientSecretDraft,
                            "redirect_uri": store.spotifyRedirectDraft,
                        ]) {
                            store.spotifyClientIdDraft = ""
                            store.spotifyClientSecretDraft = ""
                        }
                    }) {
                        Label(store.tr("Save Keys", "Kaydet"), systemImage: "key.fill")
                            .font(.caption.weight(.semibold))
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(.green)
                    .controlSize(.small)

                    if cur.spotify_configured {
                        Button(store.tr("Clear", "Temizle")) {
                            store.post("spotify_config", payload: ["clear": true])
                        }
                        .buttonStyle(.bordered)
                        .tint(.red)
                        .controlSize(.small)
                    }
                }
            }
            .padding(12)
            .background(Color.white.opacity(0.05))
            .cornerRadius(12)
            } // end integrations tab

            if store.settingsTab == "system" {
            // Version & Auto-Update
            VStack(alignment: .leading, spacing: 8) {
                HStack {
                    Text(store.tr("VERSION & GITHUB UPDATES", "SÜRÜM VE GITHUB GÜNCELLEMELERİ"))
                        .font(.caption.bold())
                        .foregroundColor(.secondary)
                    Spacer()
                    Text("v\(cur.version)")
                        .font(.caption.bold().monospaced())
                        .foregroundColor(.green)
                }

                if !cur.update_info.message.isEmpty {
                    Text(store.trUpdateMsg(cur.update_info.message))
                        .font(.caption)
                        .foregroundColor(cur.update_info.update_available ? .green : .secondary)
                }

                HStack(spacing: 10) {
                    Button(action: { store.post("check_update") }) {
                        Label(store.tr("Check Updates", "Güncelleme Kontrol Et"), systemImage: "arrow.triangle.2.circlepath")
                    }
                    .buttonStyle(.bordered)
                    .disabled(cur.update_info.checking)

                    if cur.update_info.update_available {
                        Button(action: { store.post("apply_update") }) {
                            Label(store.tr("Update Now (v\(cur.update_info.latest))", "Şimdi Güncelle (v\(cur.update_info.latest))"), systemImage: "arrow.down.circle.fill")
                        }
                        .buttonStyle(.borderedProminent)
                        .tint(.green)
                        .disabled(cur.update_info.updating)
                    }

                    Button(action: {
                        dismiss()
                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.15) {
                            store.showPatchNotes = true
                        }
                    }) {
                        Label(store.tr("Patch Notes", "Yama Notları"), systemImage: "doc.text.fill")
                    }
                    .buttonStyle(.bordered)
                }
            }
            .padding(12)
            .background(Color.white.opacity(0.05))
            .cornerRadius(12)

            // Feedback & GitHub Issues
            VStack(alignment: .leading, spacing: 8) {
                Text(store.tr("FEEDBACK & BUG REPORTS", "GERİ BİLDİRİM VE HATA BİLDİRİMİ"))
                    .font(.caption.bold())
                    .foregroundColor(.secondary)

                HStack(spacing: 8) {
                    Button(action: {
                        let rawLogs = (cur.engine_logs ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
                        let snippet = String(rawLogs.suffix(1200))
                        let osVer = ProcessInfo.processInfo.operatingSystemVersionString
                        let body = """
                        ### Describe the bug
                        (Please describe what happened)

                        ### Environment
                        - **OS:** macOS \(osVer)
                        - **App Version:** v\(cur.version)

                        ### Engine Logs
                        ```text
                        \(snippet.isEmpty ? "No error logs" : snippet)
                        ```
                        """
                        var comps = URLComponents(string: "https://github.com/Soundpad-Studio/soundpad-studio/issues/new")
                        comps?.queryItems = [
                            URLQueryItem(name: "template", value: "bug_report.md"),
                            URLQueryItem(name: "title", value: "[Bug] "),
                            URLQueryItem(name: "body", value: body),
                        ]
                        if let url = comps?.url {
                            NSWorkspace.shared.open(url)
                        }
                    }) {
                        Label(store.tr("Report Bug (With Logs)", "Hata Bildir (Loglu)"), systemImage: "ladybug.fill")
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(.red)

                    Button(action: { store.post("open_bug_log") }) {
                        Label(store.tr("Open bug_report.txt", "Bug Logunu Aç (.txt)"), systemImage: "doc.text.magnifyingglass")
                    }
                    .buttonStyle(.bordered)

                    Button(action: {
                        let osVer = ProcessInfo.processInfo.operatingSystemVersionString
                        let rawLogs = (cur.engine_logs ?? "").isEmpty ? "No error logs." : (cur.engine_logs ?? "")
                        let report = "Soundpad Studio v\(cur.version) | macOS \(osVer)\n\n\(rawLogs)"
                        NSPasteboard.general.clearContents()
                        NSPasteboard.general.setString(report, forType: .string)
                    }) {
                        Label(store.tr("Copy Logs", "Logları Kopyala"), systemImage: "doc.on.doc")
                    }
                    .buttonStyle(.bordered)
                }

                HStack(spacing: 8) {
                    Button(action: {
                        if let url = URL(string: "https://github.com/Soundpad-Studio/soundpad-studio/issues/new?template=feature_request.md") {
                            NSWorkspace.shared.open(url)
                        }
                    }) {
                        Label(store.tr("Give Feedback / Feature", "Öneri / Geri Bildirim"), systemImage: "sparkles")
                    }
                    .buttonStyle(.bordered)

                    Button(action: {
                        if let url = URL(string: "https://github.com/Soundpad-Studio/soundpad-studio/issues") {
                            NSWorkspace.shared.open(url)
                        }
                    }) {
                        Label(store.tr("All GitHub Issues", "Tüm GitHub Issues"), systemImage: "arrow.up.right.square")
                    }
                    .buttonStyle(.bordered)
                }
            }
            .padding(12)
            .background(Color.white.opacity(0.05))
            .cornerRadius(12)

            // Engine Logs
            VStack(alignment: .leading, spacing: 6) {
                HStack {
                    Text(store.tr("LIVE ENGINE LOGS (127.0.0.1:18492)", "CANLI MOTOR KAYITLARI (127.0.0.1:18492)"))
                        .font(.caption.bold())
                        .foregroundColor(.secondary)
                    Spacer()
                    Button(store.tr("Refresh", "Yenile")) { store.fetchState() }
                        .buttonStyle(.borderless)
                        .font(.caption)
                }

                ScrollView {
                    Text((cur.engine_logs ?? "").isEmpty
                         ? store.tr("Engine running cleanly (no errors).", "Motor sorunsuz çalışıyor (hata yok).")
                         : (cur.engine_logs ?? ""))
                        .font(.system(size: 11, design: .monospaced))
                        .foregroundColor(.green)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(8)
                }
                .frame(height: 150)
                .background(Color.black.opacity(0.45))
                .cornerRadius(8)
            }
            } // end system tab
            }
            }
        }
        .padding(18)
        .frame(width: 680, height: 540)
    }
}

struct PatchNotesSheetView: View {
    @ObservedObject var store: StudioStore
    @Environment(\.dismiss) var dismiss

    private struct ReleaseEntry: Identifiable {
        let id: String
        let version: String
        let date: String
        let items: [(title: String, detail: String)]
    }

    private func parseChangelog(_ md: String, lang: String) -> [ReleaseEntry] {
        let targetHeader = (lang == "tr") ? "### Türkçe" : "### English"
        let otherHeader = (lang == "tr") ? "### English" : "### Türkçe"
        var entries: [ReleaseEntry] = []
        var curVer = ""
        var curDate = ""
        var curItems: [(String, String)] = []
        var inTargetLang = false

        func flush() {
            if !curVer.isEmpty && !curItems.isEmpty {
                entries.append(ReleaseEntry(id: curVer, version: curVer, date: curDate, items: curItems))
            }
            curItems = []
        }

        for rawLine in md.components(separatedBy: .newlines) {
            let line = rawLine.trimmingCharacters(in: .whitespaces)
            if line.hasPrefix("## ") {
                flush()
                let rest = String(line.dropFirst(3))
                if let lp = rest.firstIndex(of: "("), let rp = rest.firstIndex(of: ")") {
                    curVer = rest[..<lp].trimmingCharacters(in: .whitespaces)
                    curDate = String(rest[rest.index(after: lp)..<rp])
                } else {
                    curVer = rest
                    curDate = ""
                }
                inTargetLang = false
            } else if line == targetHeader {
                inTargetLang = true
            } else if line == otherHeader || line == "---" {
                inTargetLang = false
            } else if inTargetLang && line.hasPrefix("- ") {
                let cleaned = String(line.dropFirst(2))
                    .replacingOccurrences(of: "`", with: "")
                if cleaned.hasPrefix("**"), let endRange = cleaned.range(of: "**", range: cleaned.index(cleaned.startIndex, offsetBy: 2)..<cleaned.endIndex) {
                    let boldPart = String(cleaned[cleaned.index(cleaned.startIndex, offsetBy: 2)..<endRange.lowerBound])
                        .trimmingCharacters(in: CharacterSet(charactersIn: ": "))
                    let afterBold = String(cleaned[endRange.upperBound...])
                        .trimmingCharacters(in: CharacterSet(charactersIn: ": "))
                    curItems.append((boldPart, afterBold))
                } else {
                    curItems.append(("", cleaned.replacingOccurrences(of: "**", with: "")))
                }
            }
        }
        flush()
        return entries
    }

    var body: some View {
        let entries = parseChangelog(store.state?.changelog_md ?? "", lang: store.appLang)
        VStack(alignment: .leading, spacing: 14) {
            HStack(spacing: 10) {
                ZStack {
                    RoundedRectangle(cornerRadius: 10)
                        .fill(Color.cyan.opacity(0.18))
                        .frame(width: 38, height: 38)
                    Image(systemName: "sparkles.rectangle.stack.fill")
                        .foregroundColor(.cyan)
                        .font(.title3)
                }
                VStack(alignment: .leading, spacing: 2) {
                    Text(store.tr("What's New • Patch Notes", "Yenilikler • Yama Notları"))
                        .font(.title3.bold())
                    Text("byk1lla Soundpad Studio v\(store.state?.version ?? "1.7.1")")
                        .font(.caption)
                        .foregroundColor(.secondary)
                }
                Spacer()
                Picker("", selection: $store.appLang) {
                    Text("EN").tag("en")
                    Text("TR").tag("tr")
                }
                .pickerStyle(.segmented)
                .frame(width: 82)

                Button(action: {
                    if let url = URL(string: "https://github.com/Soundpad-Studio/soundpad-studio/releases") {
                        NSWorkspace.shared.open(url)
                    }
                }) {
                    Label("GitHub", systemImage: "arrow.up.right.square")
                }
                .buttonStyle(.bordered)

                Button(store.tr("Done", "Kapat")) { dismiss() }
                    .buttonStyle(.borderedProminent)
                    .tint(.cyan)
            }

            Divider()

            ScrollView {
                VStack(alignment: .leading, spacing: 14) {
                    if entries.isEmpty {
                        Text(store.tr("No patch notes loaded yet.", "Yama notları henüz yüklenmedi."))
                            .foregroundColor(.secondary)
                            .padding()
                    } else {
                        ForEach(Array(entries.enumerated()), id: \.element.id) { idx, entry in
                            VStack(alignment: .leading, spacing: 10) {
                                HStack(spacing: 8) {
                                    Text(entry.version)
                                        .font(.system(size: 13, weight: .bold, design: .rounded))
                                        .padding(.horizontal, 10)
                                        .padding(.vertical, 3)
                                        .background(idx == 0 ? Color.green.opacity(0.24) : Color.cyan.opacity(0.16))
                                        .foregroundColor(idx == 0 ? .green : .cyan)
                                        .cornerRadius(99)
                                    if idx == 0 {
                                        Text(store.tr("LATEST", "EN YENİ"))
                                            .font(.system(size: 9, weight: .black))
                                            .padding(.horizontal, 7)
                                            .padding(.vertical, 2)
                                            .background(Color.green)
                                            .foregroundColor(.black)
                                            .cornerRadius(99)
                                    }
                                    Spacer()
                                    if !entry.date.isEmpty {
                                        Text(entry.date)
                                            .font(.caption.monospacedDigit())
                                            .foregroundColor(.secondary)
                                    }
                                }

                                VStack(alignment: .leading, spacing: 8) {
                                    ForEach(Array(entry.items.enumerated()), id: \.offset) { _, it in
                                        HStack(alignment: .top, spacing: 8) {
                                            Circle()
                                                .fill(idx == 0 ? Color.green : Color.cyan)
                                                .frame(width: 6, height: 6)
                                                .padding(.top, 6)
                                            VStack(alignment: .leading, spacing: 2) {
                                                if !it.title.isEmpty {
                                                    Text(it.title)
                                                        .font(.system(size: 13, weight: .semibold))
                                                        .foregroundColor(.primary)
                                                }
                                                if !it.detail.isEmpty {
                                                    Text(it.detail)
                                                        .font(.system(size: 12))
                                                        .foregroundColor(.secondary)
                                                        .fixedSize(horizontal: false, vertical: true)
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                            .padding(14)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .background(Color.white.opacity(0.05))
                            .cornerRadius(14)
                            .overlay(
                                RoundedRectangle(cornerRadius: 14)
                                    .stroke(idx == 0 ? Color.green.opacity(0.35) : Color.white.opacity(0.08), lineWidth: 1)
                            )
                        }
                    }
                }
                .padding(.trailing, 4)
            }
        }
        .padding(20)
        .frame(width: 680, height: 580)
    }
}

final class AppDelegate: NSObject, NSApplicationDelegate {
    var window: NSWindow!
    let store = StudioStore()

    func applicationDidFinishLaunching(_ notification: Notification) {
        let contentView = ContentView(store: store).preferredColorScheme(.dark)
        let args = CommandLine.arguments
        let captureIdx = args.firstIndex(of: "--capture-screenshots")
        let captureDir = (captureIdx != nil && args.count > captureIdx! + 1) ? args[captureIdx! + 1] : nil
        let langIdx = args.firstIndex(of: "--lang")
        let captureLang = (langIdx != nil && args.count > langIdx! + 1) ? args[langIdx! + 1] : "en"
        let prevLang = store.appLang
        if captureDir != nil {
            store.appLang = captureLang
        }

        let winHeight: CGFloat = captureDir != nil ? 1320 : 840
        window = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 1120, height: winHeight),
            styleMask: [.titled, .closable, .miniaturizable, .resizable],
            backing: .buffered,
            defer: false
        )
        window.center()
        window.title = "byk1lla Soundpad Studio"
        window.isReleasedWhenClosed = false
        window.contentView = NSHostingView(rootView: contentView)
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)

        if let outDir = captureDir {
            DispatchQueue.main.asyncAfter(deadline: .now() + 2.2) { [weak self] in
                guard let self = self else { return }
                let fm = FileManager.default
                try? fm.createDirectory(atPath: outDir, withIntermediateDirectories: true)

                if let view = self.window.contentView {
                    self.saveViewPNG(view, to: "\(outDir)/main-studio.png")
                }

                if let st = self.store.state {
                    let settingsView = SettingsSheetView(store: self.store, st: st)
                        .preferredColorScheme(.dark)
                        .background(Color(red: 0.08, green: 0.10, blue: 0.15))
                    let host = NSHostingView(rootView: settingsView)
                    host.frame = NSRect(x: 0, y: 0, width: 640, height: 690)
                    let tempWin = NSWindow(
                        contentRect: host.frame,
                        styleMask: [.borderless],
                        backing: .buffered,
                        defer: false
                    )
                    tempWin.contentView = host
                    tempWin.layoutIfNeeded()
                    self.saveViewPNG(host, to: "\(outDir)/settings-modal.png")
                    tempWin.close()
                }
                self.store.appLang = prevLang
                NSApp.terminate(nil)
            }
        }
    }

    private func saveViewPNG(_ view: NSView, to path: String) {
        view.layoutSubtreeIfNeeded()
        let bounds = view.bounds
        guard bounds.width > 0, bounds.height > 0,
              let rep = view.bitmapImageRepForCachingDisplay(in: bounds) else { return }
        view.cacheDisplay(in: bounds, to: rep)
        if let png = rep.representation(using: .png, properties: [:]) {
            try? png.write(to: URL(fileURLWithPath: path))
        }
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        return true
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.regular)
let delegate = AppDelegate()
app.delegate = delegate
app.run()
