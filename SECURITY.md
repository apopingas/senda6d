# Política de Seguridad (Security Policy)

## Versiones soportadas

| Versión | Soportada |
|---|---|
| `1.0.x` | Sí |

## Alcance y modelo de red

- **VCam 6DOF** está diseñado exclusivamente para usarse dentro de una **red local (LAN / Wi-Fi) de confianza**.
- Los paquetes UDP (puerto `9000` para telemetría 6DOF y puerto `9001` para auto-descubrimiento LAN) **no están cifrados** para mantener latencia mínima y consumo térmico bajo.
- **No expongas** los puertos UDP `9000` ni `9001` a Internet ni mediante *port forwarding* en tu router.
- La app de iOS **no graba, no almacena y no transmite video**; solo envía coordenadas 6DOF (posición, rotación, flags y distancia focal).

## Reportar una vulnerabilidad

Si encuentras un problema de seguridad, por favor **no abras un issue público** con detalles explotables.

1. Abre un reporte privado en GitHub (pestaña **Security → Advisories → Report a vulnerability**) si está disponible.
2. Incluye los pasos para reproducir el problema, la versión del add-on/IPA y tu sistema operativo / versión de iOS y Blender.
3. Responderemos lo antes posible para evaluar y corregir el problema.
