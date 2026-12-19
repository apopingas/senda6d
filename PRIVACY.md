# Política de Privacidad — Senda6D

**Última actualización:** 19 de diciembre de 2026

**Senda6D** respeta tu privacidad por diseño.

## Datos que recopilamos

**Ninguno.** Senda6D **no recopila, no almacena en servidores externos, no vende y no comparte** ningún dato personal.

- Sin cuentas de usuario.
- Sin analíticas ni telemetría.
- Sin publicidad ni SDKs de rastreo de terceros.

## Uso de la cámara (ARKit)

La app **Senda6D** para iOS solicita permiso de **Cámara** únicamente para que el framework `ARKit` de Apple calcule la posición y rotación 6DOF del dispositivo en tiempo real.

- Las imágenes de la cámara **nunca se graban**.
- Las imágenes de la cámara **nunca se guardan** en el dispositivo.
- Las imágenes de la cámara **nunca se transmiten** por la red.

## Red local (LAN)

Senda6D solicita permiso de **Red Local** únicamente para enviar paquetes UDP de 52 bytes con coordenadas 6DOF (posición, rotación, estado de botones y distancia focal) a la dirección IP local configurada por el usuario, y para descubrir opcionalmente el equipo receptor dentro de la misma red Wi-Fi.

## Preferencias locales

La IP, el puerto, la frecuencia (`30/60 Hz`) y el modo opcional del botón de volumen se guardan únicamente en el almacenamiento local del dispositivo (`UserDefaults` / `@AppStorage`) y nunca salen de tu teléfono.

## Contacto

Para dudas sobre esta política, abre un issue en [github.com/apopingas/senda6d](https://github.com/apopingas/senda6d/issues).
