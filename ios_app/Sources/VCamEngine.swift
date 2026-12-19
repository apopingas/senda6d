import ARKit
import Combine
import Foundation
import Network
import UIKit
import simd

/// Motor ultraligero de rastreo 6DOF:
/// - Usa ARSession directo (SIN ARView, SIN RealityKit, SIN ARSCNView).
/// - Selecciona el videoFormat de menor resolución disponible.
/// - Desactiva planeDetection, environmentTexturing, lightEstimation y sceneReconstruction.
/// - Envía paquetes binarios fijos de 52 bytes vía NWConnection (UDP).
final class VCamEngine: NSObject, ObservableObject, ARSessionDelegate {
    @Published var isStreaming: Bool = false
    @Published var isRecording: Bool = false
    @Published var isClutchHeld: Bool = false
    @Published var isClutchLocked: Bool = false
    @Published var selectedFocalMM: Float = 0.0
    @Published var trackingStateText: String = "Inactivo"
    @Published var formatDescriptionText: String = "-"
    @Published var sentPackets: UInt64 = 0
    @Published var actualHz: Double = 0.0
    @Published var statusMessage: String = "Listo"

    private let session = ARSession()
    private let netQueue = DispatchQueue(label: "com.apopingas.vcam6dof.net", qos: .userInteractive)
    private var connection: NWConnection?
    private var encoder = VCamPacketEncoder()

    private var seq: UInt32 = 0
    private var targetHz: Double = 60.0
    private var lastSendTimestamp: Double = 0.0
    private var hzWindowStart: Double = 0.0
    private var hzWindowCount: Int = 0
    private var recenterPulseFrames: Int = 0
    private var playTogglePulseFrames: Int = 0

    // Copia protegida de flags/lente para leer desde netQueue sin tocar UI.
    private let stateLock = NSLock()
    private var _flagRec: Bool = false
    private var _flagClutch: Bool = false
    private var _focalMM: Float = 0.0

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

    func setFocalMM(_ focal: Float) {
        selectedFocalMM = focal
        stateLock.lock()
        _focalMM = focal
        stateLock.unlock()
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
        hzWindowStart = 0.0
        hzWindowCount = 0
        sentPackets = 0
        actualHz = 0.0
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
        config.worldAlignment = .gravity

        // Seleccionar el formato de menor resolución disponible en supportedVideoFormats
        // para minimizar el consumo térmico del ISP/NPU.
        if let lightestFormat = Self.selectLowestPowerFormat(targetHz: Int(targetHz)) {
            config.videoFormat = lightestFormat
            let res = lightestFormat.imageResolution
            formatDescriptionText = "\(Int(res.width))×\(Int(res.height)) @ \(lightestFormat.framesPerSecond) fps"
        } else {
            formatDescriptionText = "Default"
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

    private static func selectLowestPowerFormat(targetHz: Int) -> ARConfiguration.VideoFormat? {
        let formats = ARWorldTrackingConfiguration.supportedVideoFormats
        guard !formats.isEmpty else { return nil }

        // Priorizar menor área de píxeles; en empate elegir el menor fps >= targetHz.
        return formats.min { a, b in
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
        // Margen pequeño de 1 ms para evitar descartar frames por jitter mínimo.
        if lastSendTimestamp > 0.0 && (ts - lastSendTimestamp) < (minInterval - 0.001) {
            return
        }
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
        let focal = _focalMM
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

        hzWindowCount += 1
        if hzWindowStart == 0.0 {
            hzWindowStart = ts
        } else if (ts - hzWindowStart) >= 1.0 {
            let measured = Double(hzWindowCount) / (ts - hzWindowStart)
            let total = UInt64(currentSeq) + 1
            hzWindowStart = ts
            hzWindowCount = 0

            let stateText = Self.describe(trackingState: frame.camera.trackingState)
            DispatchQueue.main.async { [weak self] in
                guard let self else { return }
                self.actualHz = measured
                self.sentPackets = total
                self.trackingStateText = stateText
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
            return "Normal"
        case .notAvailable:
            return "No disponible"
        case .limited(let reason):
            switch reason {
            case .initializing:
                return "Iniciando..."
            case .excessiveMotion:
                return "Movimiento brusco"
            case .insufficientFeatures:
                return "Poca luz/textura"
            case .relocalizing:
                return "Relocalizando"
            @unknown default:
                return "Limitado"
            }
        }
    }
}
