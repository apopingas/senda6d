import SwiftUI
import UIKit

enum VolumeTriggerMode: String, CaseIterable, Identifiable {
    case off = "OFF"
    case rec = "REC"
    case hold = "HOLD"

    var id: String { rawValue }
}

/// Interfaz minimalista sobre fondo negro OLED puro (#000000)
/// para minimizar consumo energético y calor en iPhone.
struct ContentView: View {
    @StateObject private var engine = VCamEngine()
    @State private var volumeHandler = VolumeButtonHandler()
    @State private var isSearchingLAN = false

    @AppStorage("vcam_host_ip") private var hostIP: String = "192.168.1.100"
    @AppStorage("vcam_port") private var portText: String = "9000"
    @AppStorage("vcam_hz") private var targetHz: Int = 60
    @AppStorage("vcam_volume_mode") private var volumeModeRaw: String = VolumeTriggerMode.off.rawValue

    @FocusState private var isInputFocused: Bool

    private let lensPresets: [Float] = [0, 24, 35, 50, 85]

    private var volumeMode: VolumeTriggerMode {
        VolumeTriggerMode(rawValue: volumeModeRaw) ?? .off
    }

    private func lightHaptic() {
        let gen = UIImpactFeedbackGenerator(style: .light)
        gen.impactOccurred()
    }

    private func updateVolumeBinding() {
        switch volumeMode {
        case .off:
            volumeHandler.stop()
        case .rec:
            volumeHandler.start {
                lightHaptic()
                engine.setRecording(!engine.isRecording)
            }
        case .hold:
            volumeHandler.start {
                lightHaptic()
                engine.setClutchLocked(!engine.isClutchLocked)
            }
        }
    }

    var body: some View {
        ZStack {
            Color.black.ignoresSafeArea()

            VStack(spacing: 12) {
                // Cabecera discreta de bajo contraste
                HStack {
                    Text("VCAM 6DOF")
                        .font(.system(size: 13, weight: .semibold, design: .monospaced))
                        .foregroundColor(Color.white.opacity(0.45))
                    Spacer()
                    Text(engine.isStreaming ? String(format: "%.0f Hz", engine.actualHz) : "OFF")
                        .font(.system(size: 13, weight: .medium, design: .monospaced))
                        .foregroundColor(engine.isStreaming ? Color.white.opacity(0.65) : Color.white.opacity(0.3))
                }

                // Configuración de red (compacta)
                if !engine.isStreaming {
                    VStack(spacing: 8) {
                        HStack(spacing: 6) {
                            TextField("IP de tu PC", text: $hostIP)
                                .keyboardType(.decimalPad)
                                .focused($isInputFocused)
                                .padding(10)
                                .background(Color.white.opacity(0.08))
                                .foregroundColor(Color.white.opacity(0.85))
                                .cornerRadius(8)

                            TextField("Puerto", text: $portText)
                                .keyboardType(.numberPad)
                                .focused($isInputFocused)
                                .frame(width: 72)
                                .padding(10)
                                .background(Color.white.opacity(0.08))
                                .foregroundColor(Color.white.opacity(0.85))
                                .cornerRadius(8)

                            Button {
                                isInputFocused = false
                                isSearchingLAN = true
                                engine.statusMessage = "Buscando Blender en LAN..."
                                LANDiscovery.findBlenderServer { found in
                                    isSearchingLAN = false
                                    if let found {
                                        hostIP = found.ip
                                        portText = String(found.port)
                                        engine.statusMessage = "Encontrado: \(found.hostname)"
                                        lightHaptic()
                                    } else {
                                        engine.statusMessage = "No se encontró Blender"
                                    }
                                }
                            } label: {
                                Text(isSearchingLAN ? "..." : "AUTO")
                                    .font(.system(size: 11, weight: .semibold, design: .monospaced))
                                    .frame(width: 56)
                                    .padding(.vertical, 12)
                                    .background(Color.white.opacity(0.12))
                                    .foregroundColor(Color.white.opacity(0.8))
                                    .cornerRadius(8)
                            }
                            .disabled(isSearchingLAN)
                        }

                        Picker("Frecuencia", selection: $targetHz) {
                            Text("30 Hz").tag(30)
                            Text("60 Hz").tag(60)
                        }
                        .pickerStyle(.segmented)
                        .colorMultiply(Color.white.opacity(0.75))
                    }
                }

                // Selector rápido de distancia focal (focal_mm)
                HStack(spacing: 6) {
                    Text("LENS")
                        .font(.system(size: 10, weight: .semibold, design: .monospaced))
                        .foregroundColor(Color.white.opacity(0.32))
                    ForEach(lensPresets, id: \.self) { mm in
                        let isSelected = abs(engine.selectedFocalMM - mm) < 0.5
                        Button {
                            lightHaptic()
                            engine.setFocalMM(mm)
                        } label: {
                            Text(mm == 0 ? "--" : "\(Int(mm))")
                                .font(.system(size: 11, weight: .medium, design: .monospaced))
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 7)
                                .background(isSelected ? Color.white.opacity(0.18) : Color.white.opacity(0.05))
                                .foregroundColor(isSelected ? Color.white.opacity(0.9) : Color.white.opacity(0.38))
                                .cornerRadius(7)
                        }
                    }
                }

                // Estado mínimo
                VStack(spacing: 3) {
                    Text("Tracking: \(engine.trackingStateText)  ·  \(engine.statusMessage)")
                        .font(.system(size: 11, design: .monospaced))
                        .foregroundColor(Color.white.opacity(0.35))
                        .lineLimit(1)
                    Text("ARKit: \(engine.formatDescriptionText)  ·  Pkts: \(engine.sentPackets)")
                        .font(.system(size: 10, design: .monospaced))
                        .foregroundColor(Color.white.opacity(0.28))
                        .lineLimit(1)
                }

                // Botón START / STOP
                Button {
                    isInputFocused = false
                    lightHaptic()
                    if engine.isStreaming {
                        engine.stop()
                    } else {
                        let port = UInt16(portText) ?? 9000
                        engine.start(host: hostIP, port: port, hz: Double(targetHz))
                    }
                } label: {
                    Text(engine.isStreaming ? "DETENER" : "INICIAR")
                        .font(.system(size: 14, weight: .semibold, design: .monospaced))
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 12)
                        .background(engine.isStreaming ? Color.white.opacity(0.10) : Color.white.opacity(0.16))
                        .foregroundColor(Color.white.opacity(0.85))
                        .cornerRadius(12)
                }

                // Zona principal OLED negra de Clutch (mantener pulsado para mover la cámara)
                ZStack {
                    RoundedRectangle(cornerRadius: 18)
                        .stroke(
                            engine.effectiveClutch ? Color.white.opacity(0.42) : Color.white.opacity(0.14),
                            lineWidth: engine.effectiveClutch ? 2 : 1
                        )
                        .background(
                            RoundedRectangle(cornerRadius: 18)
                                .fill(engine.effectiveClutch ? Color.white.opacity(0.06) : Color.black)
                        )

                    VStack(spacing: 6) {
                        Text(engine.effectiveClutch ? "CLUTCH ACTIVO" : "MANTÉN PARA CLUTCH")
                            .font(.system(size: 16, weight: .semibold, design: .monospaced))
                            .foregroundColor(
                                engine.effectiveClutch ? Color.white.opacity(0.82) : Color.white.opacity(0.32)
                            )
                        Text(engine.isClutchLocked ? "(Bloqueado activo)" : "Suelta para reubicar tu mano")
                            .font(.system(size: 11, design: .monospaced))
                            .foregroundColor(Color.white.opacity(0.24))
                    }
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .contentShape(Rectangle())
                .gesture(
                    DragGesture(minimumDistance: 0)
                        .onChanged { _ in
                            if !engine.isClutchHeld {
                                lightHaptic()
                                engine.setClutchHeld(true)
                            }
                        }
                        .onEnded { _ in
                            engine.setClutchHeld(false)
                        }
                )

                // Controles inferiores: REC, PLAY, HOLD, RECENTER
                HStack(spacing: 8) {
                    Button {
                        lightHaptic()
                        engine.setRecording(!engine.isRecording)
                    } label: {
                        Text(engine.isRecording ? "● REC" : "○ REC")
                            .font(.system(size: 12, weight: .semibold, design: .monospaced))
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 12)
                            .background(engine.isRecording ? Color.red.opacity(0.28) : Color.white.opacity(0.06))
                            .foregroundColor(engine.isRecording ? Color.red.opacity(0.95) : Color.white.opacity(0.45))
                            .cornerRadius(10)
                    }

                    Button {
                        lightHaptic()
                        engine.triggerPlayToggle()
                    } label: {
                        Text("PLAY")
                            .font(.system(size: 12, weight: .medium, design: .monospaced))
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 12)
                            .background(Color.white.opacity(0.06))
                            .foregroundColor(Color.white.opacity(0.5))
                            .cornerRadius(10)
                    }

                    Button {
                        lightHaptic()
                        engine.setClutchLocked(!engine.isClutchLocked)
                    } label: {
                        Text(engine.isClutchLocked ? "HOLD ON" : "HOLD")
                            .font(.system(size: 12, weight: .medium, design: .monospaced))
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 12)
                            .background(engine.isClutchLocked ? Color.white.opacity(0.14) : Color.white.opacity(0.06))
                            .foregroundColor(engine.isClutchLocked ? Color.white.opacity(0.8) : Color.white.opacity(0.45))
                            .cornerRadius(10)
                    }

                    Button {
                        lightHaptic()
                        engine.triggerRecenter()
                    } label: {
                        Text("RESET")
                            .font(.system(size: 12, weight: .medium, design: .monospaced))
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 12)
                            .background(Color.white.opacity(0.06))
                            .foregroundColor(Color.white.opacity(0.5))
                            .cornerRadius(10)
                    }
                }

                // Selector opcional para disparar REC o HOLD con el botón físico de volumen
                HStack(spacing: 6) {
                    Text("VOL BTN")
                        .font(.system(size: 10, weight: .semibold, design: .monospaced))
                        .foregroundColor(Color.white.opacity(0.28))
                    ForEach(VolumeTriggerMode.allCases) { mode in
                        let active = volumeMode == mode
                        Button {
                            volumeModeRaw = mode.rawValue
                            updateVolumeBinding()
                        } label: {
                            Text(mode.rawValue)
                                .font(.system(size: 10, weight: .medium, design: .monospaced))
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 5)
                                .background(active ? Color.white.opacity(0.14) : Color.white.opacity(0.04))
                                .foregroundColor(active ? Color.white.opacity(0.75) : Color.white.opacity(0.32))
                                .cornerRadius(6)
                        }
                    }
                }
            }
            .padding(14)
        }
        .preferredColorScheme(.dark)
        .onAppear {
            updateVolumeBinding()
        }
        .onDisappear {
            volumeHandler.stop()
            engine.stop()
        }
    }
}
