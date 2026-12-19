import ARKit
import Combine
import Foundation
import Network
import UIKit
import simd

/// Motor ultraligero de rastreo 6DOF:
/// - Usa ARSession directo (SIN ARView, SIN RealityKit, SIN ARSCNView).
/// - Selecciona formato wide-angle eficiente (>= 1280×720) para un 6DOF sólido en interiores.
/// - Usa fusión LiDAR (.sceneDepth) si el dispositivo la soporta (sin malla 3D ni renderizado).
/// - Interpola focal_mm suavemente para zoom cinematográfico (barra + pellizco de 2 dedos).
/// - Envía paquetes binarios fijos de 52 bytes vía NWConnection (UDP).
final class VCamEngine: NSObject, ObservableObject, ARSessionDelegate {
    static let minFocalMM: Float = 14.0
    static let maxFocalMM: Float = 135.0
    static let defaultActiveFocalMM: Float = 35.0

    @Published var isStreaming: Bool = false
    @Published var isRecording: Bool = false
    @Published var isClutchHeld: Bool = false
    @Published var isClutchLocked: Bool = false
    @Published var targetFocalMM: Float = 0.0
    @Published var currentFocalMM: Float = 0.0
    @Published var useDepthAssist: Bool = true
    @Published var trackingStateText: String = "Inactivo"
    @Published var positionText: String = "X +0.00  Y +0.00  Z +0.00 m"
    @Published var formatDescriptionText: String = "-"
    @Published var sentPackets: UInt64 = 0
    @Published var actualHz: Double = 0.0
    @Published var statusMessage: String = "Listo"

    let supportsDepth: Bool = ARWorldTrackingConfiguration.supportsFrameSemantics(.sceneDepth)

    private let session = ARSession()
    private let netQueue = DispatchQueue(label: "com.apopingas.senda6d.net", qos: .userInteractive)
    private var connection: NWConnection?
    private var encoder = VCamPacketEncoder()

    private var seq: UInt32 = 0
    private var targetHz: Double = 60.0
    private var lastSendTimestamp: Double = 0.0
    private var lastUiUpdateTimestamp: Double = 0.0
    private var hzWindowStart: Double = 0.0
    private var hzWindowCount: Int = 0
    private var recenterPulseFrames: Int = 0
    private var playTogglePulseFrames: Int = 0

    // Copia protegida de flags/lente para leer desde netQueue sin tocar UI.
    private let stateLock = NSLock()
    private var _flagRec: Bool = false
    private var _flagClutch: Bool = false
    private var lockedTargetFocalMM: Float = 0.0
    private var lockedSmoothedFocalMM: Float = 0.0

    override init() {
        super.init()
        session.delegate = self
        session.delegateQueue = netQueue
    }

    var effectiveClutch: Bool {
        isClutchHeld || isClutchLocked
    }

    func setRecording(_ enabled: Bool) {
        isRecording = enabled
        stateLock.lock()
        _flagRec = enabled
        stateLock.unlock()
    }

    func setClutchHeld(_ held: Bool) {
        isClutchHeld = held
        syncClutchFlag()
    }

    func setClutchLocked(_ locked: Bool) {
        isClutchLocked = locked
        syncClutchFlag()
    }

    /// Fija la distancia focal objetivo. Si se pasa 0, desactiva el control de lente.
    /// La interpolación suave hacia este valor ocurre en cada fotograma enviado.
    func setFocalMM(_ focal: Float, immediate: Bool = false) {
        let clamped: Float = (focal <= 0.5)
            ? 0.0
            : min(Self.maxFocalMM, max(Self.minFocalMM, focal))
        targetFocalMM = clamped

        stateLock.lock()
        lockedTargetFocalMM = clamped
        if clamped == 0.0 {
            lockedSmoothedFocalMM = 0.0
        } else if immediate || lockedSmoothedFocalMM <= 0.5 {
            lockedSmoothedFocalMM = clamped
        }
        let displayVal = lockedSmoothedFocalMM
        stateLock.unlock()

        if clamped == 0.0 || immediate {
            currentFocalMM = displayVal
        }
    }

    /// Zoom relativo continuo (usado por gesto de pellizco con dos dedos).
    func setFocalFromPinch(startFocal: Float, magnification: CGFloat) {
        let base = (startFocal > 0.5) ? startFocal : Self.defaultActiveFocalMM
        let scaled = base * Float(max(0.25, min(4.0, magnification)))
        setFocalMM(scaled, immediate: false)
    }

    private func syncClutchFlag() {
        let active = isClutchHeld || isClutchLocked
        stateLock.lock()
        _flagClutch = active
        stateLock.unlock()
    }

    func triggerRecenter() {
        stateLock.lock()
        recenterPulseFrames = 6
        stateLock.unlock()
    }

    func triggerPlayToggle() {
        stateLock.lock()
        playTogglePulseFrames = 6
        stateLock.unlock()
    }

    func start(host: String, port: UInt16, hz: Double) {
        guard !isStreaming else { return }

        guard ARWorldTrackingConfiguration.isSupported else {
            statusMessage = "ARKit no soportado"
            return
        }

        let trimmedHost = host.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmedHost.isEmpty, let nwPort = NWEndpoint.Port(rawValue: port) else {
            statusMessage = "IP o puerto inválido"
            return
        }

        targetHz = (hz <= 30.0) ? 30.0 : 60.0
        seq = 0
        lastSendTimestamp = 0.0
        lastUiUpdateTimestamp = 0.0
        hzWindowStart = 0.0
        hzWindowCount = 0
        sentPackets = 0
        actualHz = 0.0
        positionText = "X +0.00  Y +0.00  Z +0.00 m"
        statusMessage = "Conectando UDP..."

        let nwEndpoint = NWEndpoint.hostPort(host: NWEndpoint.Host(trimmedHost), port: nwPort)
        let conn = NWConnection(to: nwEndpoint, using: .udp)
        conn.stateUpdateHandler = { [weak self] state in
            DispatchQueue.main.async {
                guard let self else { return }
                switch state {
                case .ready:
                    self.statusMessage = "UDP \(trimmedHost):\(port)"
                case .failed(let err):
                    self.statusMessage = "Error UDP: \(err.localizedDescription)"
                case .cancelled:
                    self.statusMessage = "Detenido"
                default:
                    break
                }
            }
        }
        conn.start(queue: netQueue)
        connection = conn

        let config = ARWorldTrackingConfiguration()
        config.planeDetection = []
        config.environmentTexturing = .none
        config.isLightEstimationEnabled = false
        config.providesAudioData = false
        config.isAutoFocusEnabled = true
        config.worldAlignment = .gravity

        // Fusión LiDAR de profundidad en hardware (cuando el iPhone la soporta y está activa).
        // Mejora pasos, altura y desplazamiento en paredes lisas sin construir malla 3D en pantalla.
        var depthTag = ""
        if supportsDepth && useDepthAssist {
            config.frameSemantics.insert(.sceneDepth)
            depthTag = " + LiDAR"
        }

        // Priorizar formato wide-angle >= 1280×720 para VIO/6DOF estable en interiores
        // evitando 4K para mantener baja temperatura.
        if let optimalFormat = Self.selectOptimalTrackingFormat(targetHz: Int(targetHz)) {
            config.videoFormat = optimalFormat
            let res = optimalFormat.imageResolution
            formatDescriptionText = "\(Int(res.width))×\(Int(res.height)) @ \(optimalFormat.framesPerSecond) fps\(depthTag)"
        } else {
            formatDescriptionText = "Default\(depthTag)"
        }

        UIApplication.shared.isIdleTimerDisabled = true
        session.run(config, options: [.resetTracking, .removeExistingAnchors])
        isStreaming = true
        trackingStateText = "Iniciando ARKit..."
    }

    func stop() {
        guard isStreaming else { return }
        session.pause()
        connection?.cancel()
        connection = nil
        UIApplication.shared.isIdleTimerDisabled = false
        isStreaming = false
        actualHz = 0.0
        trackingStateText = "Detenido"
        statusMessage = "Listo"
    }

    private static func selectOptimalTrackingFormat(targetHz: Int) -> ARConfiguration.VideoFormat? {
        let formats = ARWorldTrackingConfiguration.supportedVideoFormats
        guard !formats.isEmpty else { return nil }

        // 1. Preferir cámara gran angular estándar (evita ultra-wide con poca luz).
        let wideFormats = formats.filter { $0.captureDeviceType == .builtInWideAngleCamera }
        let pool = wideFormats.isEmpty ? formats : wideFormats

        // 2. Preferir resolución >= 1280×720 (evita formatos ultra bajos que degradan el 6DOF).
        let minHD = 1280.0 * 720.0
        let hdPool = pool.filter { ($0.imageResolution.width * $0.imageResolution.height) >= minHD }
        let candidates = hdPool.isEmpty ? pool : hdPool

        // 3. Elegir el área más ligera dentro de los candidatos válidos.
        return candidates.min { a, b in
            let areaA = a.imageResolution.width * a.imageResolution.height
            let areaB = b.imageResolution.width * b.imageResolution.height
            if areaA != areaB {
                return areaA < areaB
            }
            let aMeets = a.framesPerSecond >= targetHz
            let bMeets = b.framesPerSecond >= targetHz
            if aMeets != bMeets {
                return aMeets
            }
            return a.framesPerSecond < b.framesPerSecond
        }
    }

    // MARK: - ARSessionDelegate (ejecutado en netQueue)

    func session(_ session: ARSession, didUpdate frame: ARFrame) {
        guard let conn = connection, conn.state == .ready else { return }

        let ts = frame.timestamp
        let minInterval = 1.0 / targetHz
        if lastSendTimestamp > 0.0 && (ts - lastSendTimestamp) < (minInterval - 0.001) {
            return
        }
        let dt = (lastSendTimestamp > 0.0) ? min(0.1, max(1.0 / 120.0, ts - lastSendTimestamp)) : (1.0 / targetHz)
        lastSendTimestamp = ts

        let transform = frame.camera.transform
        let pos = SIMD3<Float>(transform.columns.3.x, transform.columns.3.y, transform.columns.3.z)
        let rot = simd_quatf(transform)

        stateLock.lock()
        var flags: UInt8 = 0
        if _flagRec {
            flags |= VCamPacketEncoder.flagRec
        }
        if _flagClutch {
            flags |= VCamPacketEncoder.flagClutch
        }
        if recenterPulseFrames > 0 {
            flags |= VCamPacketEncoder.flagRecenter
            recenterPulseFrames -= 1
        }
        if playTogglePulseFrames > 0 {
            flags |= VCamPacketEncoder.flagPlayToggle
            playTogglePulseFrames -= 1
        }

        // Suavizado exponencial independiente de FPS para un zoom cinematográfico sin saltos.
        if lockedTargetFocalMM > 0.5 {
            if lockedSmoothedFocalMM <= 0.5 {
                lockedSmoothedFocalMM = lockedTargetFocalMM
            } else {
                let alpha = Float(1.0 - pow(0.84, dt * 60.0))
                lockedSmoothedFocalMM += (lockedTargetFocalMM - lockedSmoothedFocalMM) * alpha
            }
        } else {
            lockedSmoothedFocalMM = 0.0
        }
        let focal = lockedSmoothedFocalMM
        stateLock.unlock()

        let currentSeq = seq
        seq &+= 1

        let data = encoder.encode(
            seq: currentSeq,
            timestamp: ts,
            position: pos,
            rotation: rot,
            flags: flags,
            focalMM: focal
        )

        conn.send(content: data, completion: .contentProcessed({ _ in }))

        // Actualizar posición y lente en pantalla ~10 Hz sin cargar la UI.
        if (ts - lastUiUpdateTimestamp) >= 0.1 {
            lastUiUpdateTimestamp = ts
            let posFormatted = String(format: "X %+.2f  Y %+.2f  Z %+.2f m", pos.x, pos.y, pos.z)
            let stateText = Self.describe(trackingState: frame.camera.trackingState)
            DispatchQueue.main.async { [weak self] in
                guard let self else { return }
                self.positionText = posFormatted
                self.currentFocalMM = focal
                self.trackingStateText = stateText
            }
        }

        hzWindowCount += 1
        if hzWindowStart == 0.0 {
            hzWindowStart = ts
        } else if (ts - hzWindowStart) >= 1.0 {
            let measured = Double(hzWindowCount) / (ts - hzWindowStart)
            let total = UInt64(currentSeq) + 1
            hzWindowStart = ts
            hzWindowCount = 0

            DispatchQueue.main.async { [weak self] in
                guard let self else { return }
                self.actualHz = measured
                self.sentPackets = total
            }
        }
    }

    func session(_ session: ARSession, cameraDidChangeTrackingState camera: ARCamera) {
        let stateText = Self.describe(trackingState: camera.trackingState)
        DispatchQueue.main.async { [weak self] in
            self?.trackingStateText = stateText
        }
    }

    func session(_ session: ARSession, didFailWithError error: Error) {
        DispatchQueue.main.async { [weak self] in
            self?.statusMessage = "Error ARKit: \(error.localizedDescription)"
        }
    }

    private static func describe(trackingState: ARCamera.TrackingState) -> String {
        switch trackingState {
        case .normal:
            return "Normal (6DOF)"
        case .notAvailable:
            return "No disponible"
        case .limited(let reason):
            switch reason {
            case .initializing:
                return "Iniciando... mueve suave"
            case .excessiveMotion:
                return "Movimiento brusco"
            case .insufficientFeatures:
                return "Poca luz/textura (3DOF)"
            case .relocalizing:
                return "Relocalizando"
            @unknown default:
                return "Limitado"
            }
        }
    }
}
