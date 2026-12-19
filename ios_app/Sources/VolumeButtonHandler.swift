import AVFoundation
import Foundation

/// Detector ligero de pulsaciones del botón físico de volumen usando KVO sobre outputVolume.
/// No interrumpe música ni audio externo (.ambient + .mixWithOthers).
final class VolumeButtonHandler: NSObject {
    private let session = AVAudioSession.sharedInstance()
    private var observation: NSKeyValueObservation?
    private var isActive = false
    private var lastTrigger = Date.distantPast
    private var onPress: (() -> Void)?

    func start(onPress: @escaping () -> Void) {
        self.onPress = onPress
        guard !isActive else { return }
        do {
            try session.setCategory(.ambient, options: [.mixWithOthers])
            try session.setActive(true)
        } catch {
            return
        }
        isActive = true
        observation = session.observe(\.outputVolume, options: [.old, .new]) { [weak self] _, change in
            guard let self, let oldV = change.oldValue, let newV = change.newValue, oldV != newV else {
                return
            }
            let now = Date()
            if now.timeIntervalSince(self.lastTrigger) < 0.22 {
                return
            }
            self.lastTrigger = now
            DispatchQueue.main.async {
                self.onPress?()
            }
        }
    }

    func stop() {
        observation?.invalidate()
        observation = nil
        onPress = nil
        isActive = false
    }

    deinit {
        stop()
    }
}
