<div align="center">

<img src="ios_app/Assets.xcassets/AppIcon.appiconset/AppIcon.png" alt="Senda6D Icon" width="110" />

# Senda6D

**Cámara virtual 6DOF ultraligera para iPhone y Blender 4.2+ / 5.x — sin Mac, sin streaming de video y diseñada para cero sobrecalentamiento.**

[![Release](https://img.shields.io/github/v/release/apopingas/senda6d?label=release&color=blue)](https://github.com/apopingas/senda6d/releases/latest)
[![Build iOS IPA](https://github.com/apopingas/senda6d/actions/workflows/build-ios.yml/badge.svg)](https://github.com/apopingas/senda6d/actions/workflows/build-ios.yml)
[![Python Tests & Blender Addon](https://github.com/apopingas/senda6d/actions/workflows/test-python.yml/badge.svg)](https://github.com/apopingas/senda6d/actions/workflows/test-python.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform: iOS 16+](https://img.shields.io/badge/iOS-16%2B-black?logo=apple)](ios_app/)
[![Blender: 4.2+ / 5.x](https://img.shields.io/badge/Blender-4.2%2B%20%7C%205.x-orange?logo=blender)](blender_addon/)

[Descargar última release](https://github.com/apopingas/senda6d/releases/latest) ·
[Características](#-características-principales) ·
[Arquitectura](#-arquitectura) ·
[Instalación](#-instalación-rápida) ·
[Protocolo](#-protocolo-udp-52-bytes) ·
[Privacidad](PRIVACY.md) ·
[Licencia y Avisos Legales](#-licencia-y-avisos-legales)

</div>

---

## ¿Qué es Senda6D?

**Senda6D** convierte tu **iPhone** en una cámara virtual de mano con **6 grados de libertad** (posición X, Y, Z + rotación) para **Blender** en Windows, Linux o macOS.

A diferencia de las apps comerciales que calientan el teléfono en minutos, **Senda6D** usa **ARKit puro (`ARSession`) sin motor 3D, sin vista previa de cámara y sin streaming de video**, enviando únicamente **52 bytes por fotograma** mediante UDP en tu red Wi-Fi local.

---

## ✨ Características Principales

| Área | Qué incluye |
|---|---|
| **Cero sobrecalentamiento (iOS)** | `ARSession` directo (sin `ARView`, `RealityKit` ni `ARSCNView`), resolución mínima en `supportedVideoFormats`, sin `planeDetection`, `environmentTexturing`, `lightEstimation` ni `sceneReconstruction`. |
| **Interfaz OLED Negra (`#000000`)** | Controles minimalistas de bajo contraste con píxeles negros apagados en pantallas OLED, selector `30 / 60 Hz` e icono minimalista. |
| **Control de cámara profesional** | Pad táctil de **Clutch** sin teletransportación, bloqueo **HOLD**, **REC** (keyframes automáticos), **PLAY/PAUSE** remoto, **RESET** (recenter / yaw offset), **lentes rápidos (`24 / 35 / 50 / 85 mm`)** y **botón físico de volumen** opcional (`OFF / REC / HOLD`). |
| **Auto-descubrimiento LAN** | Botón **`AUTO`** en iPhone (UDP puerto `9001`) para encontrar tu PC sin escribir IPs manualmente. |
| **Add-on Blender 4.2+ / 5.x** | Hilo daemon UDP con `Lock` (nunca bloquea `bpy`), temporizador a `60 Hz`, suavizado EMA (`lerp`/`slerp` camino más corto), orientación `Landscape`/`Portrait`, bloqueos por eje (`Lock X/Y/Z/Rot`), **Copiar IP**, **Auto Play con REC**, **Vista cámara al iniciar** e inserción manual de keyframes. |
| **Compilación sin Mac** | Workflow de GitHub Actions (`macos-latest` + `xcodegen`) que entrega **`Senda6D.ipa`** sin firmar y **`senda6d-blender-addon.zip`** validado dentro de **Blender 4.2.3 LTS headless**. |

---

## 🏗 Arquitectura

```mermaid
flowchart LR
    A["iPhone · Senda6D (SwiftUI + ARSession puro)<br/>Pantalla OLED #000000 · Sin 3D"] -- "UDP 52 bytes · Puerto 9000<br/>30 / 60 Hz" --> B["Hilo Daemon UDP (Lock)<br/>Guarda solo el último paquete"]
    B -- "bpy.app.timers (60 Hz)" --> C["Blender 4.2+ / 5.x<br/>Conversión Y-up → Z-up · Clutch · EMA"]
    C -. "Auto-descubrimiento LAN<br/>UDP Puerto 9001 (opcional)" .-> A
```

```text
senda6d/
├── blender_addon/                  # Add-on Senda6D para Blender 4.2+ / 5.x
│   ├── blender_manifest.toml       # Manifiesto oficial (id: senda6d, SPDX:MIT)
│   ├── __init__.py                 # Operadores, propiedades y timer a 60 Hz
│   ├── protocol.py                 # Parser/serializer UDP 52B + beacons LAN
│   ├── math_utils.py               # Y-up → Z-up, Clutch, Yaw offset, Axis Locks, EMA
│   ├── udp_server.py               # Hilo daemon UDP con Lock + descubrimiento 9001
│   └── ui.py                       # Panel N en Viewport 3D ("Senda6D")
├── ios_app/                        # App iOS ultraligera (Swift + SwiftUI + ARKit)
│   ├── project.yml                 # Configuración para xcodegen (com.apopingas.senda6d)
│   ├── Assets.xcassets/            # Icono minimalista OLED (1024×1024)
│   └── Sources/
│       ├── VCam6DOFApp.swift       # Punto de entrada SwiftUI
│       ├── ContentView.swift       # Interfaz OLED pura + háptica ligera
│       ├── VCamEngine.swift        # ARSession puro + envío UDP NWConnection
│       ├── PacketEncoder.swift     # Buffer estático fijo de 52 bytes
│       ├── LANDiscovery.swift      # Auto-descubrimiento LAN bajo demanda
│       ├── VolumeButtonHandler.swift # Disparador opcional con botón de volumen
│       └── PrivacyInfo.xcprivacy   # Manifiesto de privacidad de Apple
├── .github/workflows/
│   ├── build-ios.yml               # Compila Senda6D.ipa en macos-latest
│   ├── test-python.yml             # Tests Python, Blender 4.2 headless y ZIP del add-on
│   └── release.yml                 # Publica releases automáticamente en tags v*
├── tests/
│   ├── test_math_and_protocol.py   # Suite unitaria (14 tests)
│   ├── blender_headless_check.py   # Prueba de integración dentro de Blender 4.2
│   └── udp_simulator.py            # Emulador 6DOF a 60 Hz (--focal, --rec, --clutch-cycle)
├── LICENSE                         # Licencia MIT
├── NOTICE                          # Marcas registradas, privacidad y descargo legal
├── PRIVACY.md                      # Política de privacidad (lista para App Store)
├── SECURITY.md                     # Política de seguridad y modelo de red LAN
├── CONTRIBUTING.md                 # Guía para contribuir
└── CHANGELOG.md                    # Historial de versiones
```

---

## 🚀 Instalación Rápida

Descarga los binarios listos desde la [**última Release**](https://github.com/apopingas/senda6d/releases/latest):

### 1. Add-on en Blender (4.2+ / 5.x)
1. Descarga **`senda6d-blender-addon.zip`** desde la release.
2. En Blender ve a **Edit → Preferences → Get Extensions / Add-ons → Install from Disk…**
3. Selecciona el `.zip` y activa **Senda6D**.
4. En el Viewport 3D pulsa `N`, abre la pestaña **Senda6D** y pulsa **Start Server**.

### 2. App en iPhone (desde Windows, sin Mac)
1. Descarga **`Senda6D.ipa`** desde la release (o compílalo tú mismo en **Actions → Build iOS IPA → Run workflow**).
2. Conecta tu iPhone por USB y abre [**Sideloadly**](https://sideloadly.io/) (o **SideStore**).
3. Arrastra `Senda6D.ipa`, escribe tu Apple ID gratuito y pulsa **Start**.
4. En el iPhone:
   - **Configuración → General → VPN y gestión de dispositivos** → confía en tu cuenta.
   - En iOS 16+: activa **Modo de desarrollador** en **Configuración → Privacidad y seguridad** y reinicia.
5. Abre **Senda6D**, acepta permisos de **Cámara** y **Red Local**, y pulsa **`AUTO`** (o escribe la IP LAN que muestra Blender).

> **Nota sobre Apple ID gratuito:** Las apps firmadas con una cuenta gratuita caducan cada 7 días. Puedes renovarla en segundos reconectando a Sideloadly (o vía Wi-Fi con SideStore) sin perder tu configuración.

---

## ✅ Checklist de Primera Conexión

- **Misma red Wi-Fi (5 GHz):** Conecta tu PC y tu iPhone al mismo router y desactiva cualquier VPN.
- **Firewall de Windows:** Permite tráfico **UDP entrante** en el puerto **`9000`** (y `9001` si usas `AUTO`).
- **Permiso de Red Local (iOS):** Sin este permiso, iOS bloquea silenciosamente los paquetes UDP salientes.
- **Prueba primero sin celular:**
  ```bash
  python3 tests/udp_simulator.py --host 127.0.0.1 --port 9000 --hz 60 --focal 35 --rec
  ```

---

## 📡 Protocolo UDP (52 bytes exactos)

Puerto por defecto: **`9000`** · Endianness: **Little-Endian** · Struct: **`<4sBBHId3f4ff`**

| Campo | Tipo | Bytes | Descripción |
|---|---|---|---|
| `magic` | `4s` | 4 | Firma fija `b'BCAM'` |
| `version` | `uint8` | 1 | Versión del protocolo (`1`) |
| `flags` | `uint8` | 1 | `0x01`: REC · `0x02`: Clutch · `0x04`: Recenter · `0x08`: Play/Pause |
| `reserved` | `uint16` | 2 | Alineación en `0` |
| `seq` | `uint32` | 4 | Número de secuencia incremental (descarta atrasados) |
| `timestamp` | `float64` | 8 | Tiempo monotónico en segundos |
| `px, py, pz` | `3 × float32` | 12 | Posición mundial ARKit (Y-up) en metros |
| `qx, qy, qz, qw` | `4 × float32` | 16 | Cuaternión `(x, y, z, w)` ARKit (Y-up) |
| `focal_mm` | `float32` | 4 | Distancia focal en mm (`0.0` = no alterar lente en Blender) |

---

## 🔒 Privacidad y Seguridad

- **Cero recolección de datos:** No hay analíticas, publicidad, cuentas ni servidores externos. Consulta [PRIVACY.md](PRIVACY.md).
- **Cero captura de video:** La cámara se usa únicamente por ARKit en memoria para estimar posición y rotación 6DOF. Nunca se graban, guardan ni transmiten imágenes.
- **Solo red local (LAN):** El protocolo UDP no está cifrado para mantener latencia mínima (`< 3 ms` en Wi-Fi local). **No abras** los puertos `9000` ni `9001` hacia Internet.
- Consulta [SECURITY.md](SECURITY.md) para reportar vulnerabilidades.

---

## ⚖️ Licencia y Avisos Legales

- **Licencia:** Distribuido bajo la [**Licencia MIT**](LICENSE) (`SPDX:MIT`). El software se proporciona **"TAL CUAL" (AS IS)**, sin garantías de ningún tipo y sin responsabilidad por daños directos o indirectos derivados de su uso.
- **Marcas registradas y no afiliación:** *Apple*, *iPhone*, *iOS*, *ARKit*, *Swift*, *SwiftUI* y *Xcode* son marcas de Apple Inc. *Blender* es marca registrada de Blender Foundation. *GitHub* es marca de GitHub, Inc. **Senda6D** es un proyecto independiente de código abierto y **no está afiliado, patrocinado ni avalado** por ninguna de dichas entidades.
- **Sideloading:** La instalación de archivos `.ipa` sin firmar mediante herramientas de terceros (Sideloadly, SideStore, etc.) se realiza bajo exclusiva responsabilidad del usuario, respetando los términos de servicio de Apple y la normativa aplicable.
- Ver el texto completo en [**NOTICE**](NOTICE).

---

<div align="center">

**Senda6D** · Eficiencia térmica, código limpio y simplicidad

</div>
