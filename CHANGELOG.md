# Changelog

Todos los cambios notables de **Blender VCam 6DOF** se documentan en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y este proyecto usa [Versionado Semántico](https://semver.org/lang/es/).

## [1.1.0] - 2026-12-19

### Agregado
- **Zoom cinematográfico suave (iOS + Blender):**
  - Barra deslizante continua (`14–135 mm`) con interpolación exponencial suave por fotograma (tanto al deslizar como al cambiar entre presets `24 / 35 / 50 / 85 mm`).
  - **Pellizco con dos dedos (`MagnificationGesture`)** directamente sobre la zona Clutch para hacer zoom rápido y natural.
  - Propiedad **`Lens Smoothing`** en el panel N de Blender para interpolar `cam.data.lens` sin saltos.
- **Mejor rastreo 6DOF de pasos, altura y profundidad:**
  - Selección inteligente de formato ARKit (`builtInWideAngleCamera` con resolución mínima `>= 1280×720`) y `isAutoFocusEnabled = true` para evitar el fallback 3DOF en interiores.
  - Soporte de **fusión LiDAR (`.sceneDepth`)** en iPhones Pro compatibilidad con botón **`LiDAR ON/OFF`** (sin renderizado ni malla 3D en pantalla).
  - Telemetría de **posición en vivo (`X / Y / Z` en metros)** tanto en la pantalla del iPhone como en el panel N de Blender.

## [1.0.1] - 2026-12-19

### Cambiado
- **Rebranding completo a `Senda6D`** (nombre original y libre de conflictos de marca):
  - Repositorio renombrado a `apopingas/senda6d`.
  - Bundle ID actualizado a `com.apopingas.senda6d`.
  - Manifiesto de Blender actualizado a `id = "senda6d"`, `name = "Senda6D"`.
  - Artefactos renombrados a `Senda6D.ipa` y `senda6d-blender-addon.zip`.

### Agregado
- `ios_app/Sources/PrivacyInfo.xcprivacy` (Required Reason API `UserDefaults` `CA92.1` + `NSPrivacyTracking = false`).
- `ITSAppUsesNonExemptEncryption = false` en `Info.plist`.
- `PRIVACY.md` listo para enlazar como URL de Política de Privacidad en App Store Connect.

## [1.0.0] - 2026-12-19

### Agregado
- **Protocolo binario UDP de 52 bytes** (`<4sBBHId3f4ff`, Little-Endian, puerto `9000`) con validación estricta y protección contra paquetes atrasados/duplicados (`SequenceTracker`).
- **Conversión matemática ARKit (Y-up) → Blender (Z-up)** con soporte `Landscape` / `Portrait`, *yaw offset* (`Set Rest Pose` / `Recenter`), suavizado EMA (`lerp` / `slerp` por el camino más corto) y mecánica de **Clutch** sin teletransportación.
- **Add-on para Blender 4.2+ / 5.x** (`blender_manifest.toml`) con:
  - Servidor UDP en hilo daemon con `threading.Lock` (cero bloqueo de `bpy`).
  - Temporizador a `60 Hz` con inserción de keyframes al cambiar `frame_current`.
  - Panel N en Viewport 3D con IP LAN, botón **Copiar IP**, `Start/Stop Server`, Hz en vivo, `Movement Scale`, `Pos/Rot Smoothing`, selector `Landscape/Portrait`, **Set Rest Pose**.
  - Control de distancia focal en vivo (`focal_mm` → `cam.data.lens` + keyframe).
  - Bloqueo individual de ejes (`Lock X / Y / Z / Rot`) para modo *dolly/steadicam*.
  - Control de reproducción (`Play/Pause`) remoto, `Auto Play con REC`, `Vista cámara al iniciar` e inserción manual de keyframes.
  - Auto-descubrimiento LAN por baliza UDP en puerto `9001`.
- **App iOS ultraligera (Swift + SwiftUI + ARKit puro)** sin `ARView`, `RealityKit` ni `ARSCNView`:
  - Interfaz minimalista sobre negro OLED puro (`#000000`).
  - Selección automática del `videoFormat` de menor resolución, sin `planeDetection`, `environmentTexturing`, `lightEstimation` ni `sceneReconstruction`.
  - Frecuencia seleccionable `30 / 60 Hz`, pad de **Clutch**, bloqueo `HOLD`, `REC`, `PLAY`, `RESET`, selector rápido de lente (`24 / 35 / 50 / 85 mm`), botón **`AUTO`** (auto-descubrimiento LAN), disparador opcional con **botón físico de volumen** (`OFF / REC / HOLD`), vibración háptica ligera e icono OLED.
- **Tests y emulador Python**: suite unitaria (14 tests), script de validación con **Blender 4.2.3 LTS headless** y simulador 6DOF a 60 Hz (`tests/udp_simulator.py`).
- **Compilación automatizada en GitHub Actions (sin Mac)**:
  - `Build iOS IPA` genera `VCam6DOF.ipa` sin firmar en `macos-latest` con `xcodegen`.
  - `Python Tests & Blender Addon` valida en Python y Blender 4.2.3 LTS headless y empaqueta `blender-vcam-6dof-addon.zip`.
- **Documentación legal y comunitaria**: `LICENSE` (MIT), `NOTICE`, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md` y plantillas de issues.
