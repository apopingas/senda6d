import SwiftUI

/// Interfaz minimalista sobre fondo negro OLED puro (#000000)
/// para minimizar consumo energético y calor en iPhone.
struct ContentView: View {
    @StateObject private var engine = VCamEngine()

    @AppStorage("vcam_host_ip") private var hostIP: String = "192.168.1.100"
    @AppStorage("vcam_port") private var portText: String = "9000"
    @AppStorage("vcam_hz") private var targetHz: Int = 60

    @FocusState private var isInputFocused: Bool

    var body: some View {
        ZStack {
            Color.black.ignoresSafeArea()

            VStack(spacing: 14) {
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
                    VStack(spacing: 10) {
                        HStack(spacing: 8) {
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
                                .frame(width: 82)
                                .padding(10)
                                .background(Color.white.opacity(0.08))
                                .foregroundColor(Color.white.opacity(0.85))
                                .cornerRadius(8)
                        }

                        Picker("Frecuencia", selection: $targetHz) {
                            Text("30 Hz").tag(30)
                            Text("60 Hz").tag(60)
                        }
                        .pickerStyle(.segmented)
                        .colorMultiply(Color.white.opacity(0.75))
                    }
                }

                // Estado mínimo
                VStack(spacing: 4) {
                    Text("Tracking: \(engine.trackingStateText)  ·  \(engine.statusMessage)")
                        .font(.system(size: 11, design: .monospaced))
                        .foregroundColor(Color.white.opacity(0.35))
                        .lineLimit(1)
                    Text("ARKit: \(engine.formatDescriptionText)  ·  Pkts: \(engine.sentPackets)")
                        .font(.system(size: 11, design: .monospaced))
                        .foregroundColor(Color.white.opacity(0.28))
                        .lineLimit(1)
                }

                // Botón START / STOP
                Button {
                    isInputFocused = false
                    if engine.isStreaming {
                        engine.stop()
                    } else {
                        let port = UInt16(portText) ?? 9000
                        engine.start(host: hostIP, port: port, hz: Double(targetHz))
                    }
                } label: {
                    Text(engine.isStreaming ? "DETENER" : "INICIAR")
                        .font(.system(size: 15, weight: .semibold, design: .monospaced))
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 14)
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
                                engine.setClutchHeld(true)
                            }
                        }
                        .onEnded { _ in
                            engine.setClutchHeld(false)
                        }
                )

                // Controles inferiores: REC, LOCK CLUTCH, RECENTER
                HStack(spacing: 10) {
                    Button {
                        engine.setRecording(!engine.isRecording)
                    } label: {
                        Text(engine.isRecording ? "● REC" : "○ REC")
                            .font(.system(size: 13, weight: .semibold, design: .monospaced))
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 13)
                            .background(engine.isRecording ? Color.red.opacity(0.28) : Color.white.opacity(0.06))
                            .foregroundColor(engine.isRecording ? Color.red.opacity(0.95) : Color.white.opacity(0.45))
                            .cornerRadius(10)
                    }

                    Button {
                        engine.setClutchLocked(!engine.isClutchLocked)
                    } label: {
                        Text(engine.isClutchLocked ? "HOLD ON" : "HOLD")
                            .font(.system(size: 13, weight: .medium, design: .monospaced))
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 13)
                            .background(engine.isClutchLocked ? Color.white.opacity(0.14) : Color.white.opacity(0.06))
                            .foregroundColor(engine.isClutchLocked ? Color.white.opacity(0.8) : Color.white.opacity(0.45))
                            .cornerRadius(10)
                    }

                    Button {
                        engine.triggerRecenter()
                    } label: {
                        Text("RECENTER")
                            .font(.system(size: 13, weight: .medium, design: .monospaced))
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 13)
                            .background(Color.white.opacity(0.06))
                            .foregroundColor(Color.white.opacity(0.5))
                            .cornerRadius(10)
                    }
                }
            }
            .padding(16)
        }
        .preferredColorScheme(.dark)
        .onDisappear {
            engine.stop()
        }
    }
}
