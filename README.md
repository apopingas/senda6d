# Blender VCam 6DOF (iOS + GitHub Actions sin Mac)

Cámara virtual 6DOF ultraligera para **Blender 4.2+ / 5.x** controlada desde un **iPhone** en la misma red Wi-Fi, **sin streaming de video** y diseñada para **cero sobrecalentamiento**.

## Estructura del repositorio

```text
blender-vcam-6dof/
├── blender_addon/          # Add-on Blender 4.2+ / 5.x (blender_manifest.toml + __init__.py)
│   ├── blender_manifest.toml
│   ├── __init__.py
│   ├── protocol.py         # Parser UDP de 52 bytes (<4sBBHId3f4ff) + beacons LAN
│   ├── math_utils.py       # Conversión Y-up -> Z-up, Clutch, Yaw offset, Axis Locks, Smoothing
│   ├── udp_server.py       # Hilo daemon UDP con Lock + auto-descubrimiento (puerto 9001)
│   └── ui.py               # Panel N en Viewport 3D
├── ios_app/                # App iOS minimalista (SwiftUI + ARSession puro) + AppIcon OLED + project.yml
├── .github/workflows/
│   ├── build-ios.yml       # Compila VCam6DOF.ipa sin firmar en macos-latest con xcodegen
│   └── test-python.yml     # Tests unitarios, Blender 4.2 LTS headless y empaquetado ZIP del add-on
├── tests/
│   ├── test_math_and_protocol.py
│   ├── blender_headless_check.py
│   └── udp_simulator.py    # Emulador 6DOF a 60 Hz en Python (--focal, --rec, --clutch-cycle)
└── README.md
```

## Protocolo UDP (52 bytes exactos)

Puerto por defecto: **9000** (Little-Endian, `<4sBBHId3f4ff`):

| Campo | Tipo | Bytes | Descripción |
|---|---|---|---|
| `magic` | `4s` | 4 | Firma fija `b'BCAM'` |
| `version` | `uint8` | 1 | Versión del protocolo (`1`) |
| `flags` | `uint8` | 1 | Bit 0 (`0x01`): REC · Bit 1 (`0x02`): Clutch · Bit 2 (`0x04`): Recenter · Bit 3 (`0x08`): Play/Pause |
| `reserved` | `uint16` | 2 | Alineación en `0` |
| `seq` | `uint32` | 4 | Número de secuencia incremental |
| `timestamp` | `float64` | 8 | Tiempo monotónico en segundos |
| `px, py, pz` | `3 × float32` | 12 | Posición mundial ARKit (Y-up) en metros |
| `qx, qy, qz, qw` | `4 × float32` | 16 | Cuaternión `(x, y, z, w)` ARKit (Y-up) |
| `focal_mm` | `float32` | 4 | Distancia focal en mm (`0.0` = no modificar lente en Blender) |

## Funcionalidades incluidas

- **App iOS ultraligera (OLED `#000000`)**: `ARSession` puro sin `ARView`/`RealityKit`, formato mínimo en `supportedVideoFormats`, `30/60 Hz`, pad de **Clutch**, bloqueo **HOLD**, **REC**, **PLAY/PAUSE**, **RESET** (Recenter), selector rápido de lente (`24 / 35 / 50 / 85 mm`), botón **AUTO** (auto-descubrimiento LAN por UDP `9001`), disparador opcional con **botón físico de volumen** (`OFF / REC / HOLD`), vibración háptica ligera e icono OLED.
- **Add-on Blender 4.2+ / 5.x**: panel N con IP LAN y botón **Copiar IP**, `Start/Stop Server`, Hz recibidos, lente en vivo (`cam.data.lens`), cambio automático a vista cámara, bloqueo individual de ejes (**Lock X/Y/Z/Rot** para modo dolly/steadicam), `Auto Play con REC`, `Play/Pause`, `Insert Keyframe` y auto-descubrimiento LAN.
- **CI/CD en GitHub Actions**:
  - `Build iOS IPA` → genera el artefacto `VCam6DOF-IPA` (`VCam6DOF.ipa` sin firmar).
  - `Python Tests & Blender Addon` → corre tests unitarios, valida el add-on dentro de **Blender 4.2.3 LTS headless** y genera el artefacto `Blender-Addon-ZIP` (`blender-vcam-6dof-addon.zip` listo para instalar).

## Instalación del Add-on en Blender 4.2+ / 5.x

1. En **Actions → Python Tests & Blender Addon → Artifacts**, descarga `Blender-Addon-ZIP` (o comprime la carpeta `blender_addon/`).
2. En Blender ve a **Edit → Preferences → Get Extensions / Add-ons → Install from Disk...**
3. Activa **VCam 6DOF (iOS ARKit)**.
4. En el Viewport 3D pulsa `N`, abre la pestaña **VCam 6DOF** y pulsa **Start Server**.

## Prueba sin celular (Emulador Python)

```bash
python3 tests/udp_simulator.py --host 127.0.0.1 --port 9000 --hz 60 --focal 35 --rec
```

Tests unitarios:

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## Cómo Compilar e Instalar en tu iPhone (Sin Mac)

1. Entra a la pestaña **Actions** de este repositorio en GitHub.
2. Selecciona **Build iOS IPA** y pulsa **Run workflow** (o se ejecuta automáticamente al hacer push en `ios_app/`).
3. Al terminar en verde, baja a **Artifacts** y descarga `VCam6DOF-IPA` (contiene `VCam6DOF.ipa`).
4. Instálalo desde Windows con **Sideloadly** (o **SideStore**):
   - Conecta tu iPhone por USB, abre Sideloadly, arrastra `VCam6DOF.ipa`, escribe tu Apple ID gratuito y pulsa **Start**.
   - En tu iPhone: **Configuración → General → VPN y gestión de dispositivos** → confía en tu cuenta.
   - En iOS 16+: activa **Modo de desarrollador** en **Configuración → Privacidad y seguridad**.
   - En la app pulsa **AUTO** para encontrar tu PC automáticamente (o escribe la IP LAN manualmente).
