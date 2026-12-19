# Blender VCam 6DOF (iOS + GitHub Actions sin Mac)

Cámara virtual 6DOF ultraligera para **Blender 4.2+ / 5.x** controlada desde un **iPhone** en la misma red Wi-Fi, **sin streaming de video** y diseñada para **cero sobrecalentamiento**.

## Estructura del repositorio

```text
blender-vcam-6dof/
├── blender_addon/          # Add-on Blender 4.2+ / 5.x (blender_manifest.toml + __init__.py)
│   ├── blender_manifest.toml
│   ├── __init__.py
│   ├── protocol.py         # Parser UDP de 52 bytes (<4sBBHId3f4ff)
│   ├── math_utils.py       # Conversión Y-up -> Z-up, Clutch, Yaw offset, Smoothing
│   ├── udp_server.py       # Hilo daemon UDP con Lock (sin bloquear bpy)
│   └── ui.py               # Panel N en Viewport 3D
├── ios_app/                # App iOS minimalista (SwiftUI + ARSession puro) + project.yml
├── .github/workflows/
│   ├── build-ios.yml       # Compila VCam6DOF.ipa sin firmar en macos-latest con xcodegen
│   └── test-python.yml     # Tests unitarios y chequeo de sintaxis Python
├── tests/
│   ├── test_math_and_protocol.py
│   └── udp_simulator.py    # Emulador 6DOF a 60 Hz en Python
└── README.md
```

## Protocolo UDP (52 bytes exactos)

Puerto por defecto: **9000** (Little-Endian, `<4sBBHId3f4ff`):

| Campo | Tipo | Bytes | Descripción |
|---|---|---|---|
| `magic` | `4s` | 4 | Firma fija `b'BCAM'` |
| `version` | `uint8` | 1 | Versión del protocolo (`1`) |
| `flags` | `uint8` | 1 | Bit 0 (`0x01`): REC · Bit 1 (`0x02`): Clutch · Bit 2 (`0x04`): Recenter |
| `reserved` | `uint16` | 2 | Alineación en `0` |
| `seq` | `uint32` | 4 | Número de secuencia incremental |
| `timestamp` | `float64` | 8 | Tiempo monotónico en segundos |
| `px, py, pz` | `3 × float32` | 12 | Posición mundial ARKit (Y-up) en metros |
| `qx, qy, qz, qw` | `4 × float32` | 16 | Cuaternión `(x, y, z, w)` ARKit (Y-up) |
| `focal_mm` | `float32` | 4 | Reservado (`0.0`) |

## Instalación del Add-on en Blender 4.2+ / 5.x

1. Comprime la carpeta `blender_addon/` en un archivo `.zip`.
2. En Blender ve a **Edit → Preferences → Get Extensions / Add-ons → Install from Disk...**
3. Activa **VCam 6DOF (iOS ARKit)**.
4. En el Viewport 3D pulsa `N`, abre la pestaña **VCam 6DOF**, anota tu **IP LAN** y pulsa **Start Server**.

## Prueba sin celular (Emulador Python)

```bash
python3 tests/udp_simulator.py --host 127.0.0.1 --port 9000 --hz 60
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

## Checklist de primera conexión

- PC e iPhone en la misma red Wi-Fi (5 GHz), sin VPN.
- Permite tráfico UDP entrante en el puerto `9000` en el Firewall de Windows.
- Al abrir la app en iPhone, acepta permisos de **Cámara** y **Red Local**.
