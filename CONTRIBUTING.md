# Guía de Contribución (Contributing)

¡Gracias por tu interés en **Blender VCam 6DOF**!

## Filosofía del proyecto

Antes de enviar un PR, ten en cuenta nuestras 3 reglas de oro:

1. **Cero sobrecalentamiento en iPhone:** No agregar `ARView`, `RealityKit`, `ARSCNView`, reconstrucción 3D ni streaming de video hacia el celular.
2. **Protocolo compacto de 52 bytes:** Mantener compatibilidad con `<4sBBHId3f4ff` (Little-Endian).
3. **Add-on ligero y seguro en hilos:** Nunca acceder a `bpy` desde el hilo daemon UDP.

## Flujo de desarrollo

1. Haz un fork del repositorio y crea una rama (`git checkout -b feat/mi-mejora`).
2. Realiza tus cambios y ejecuta las pruebas locales:

```bash
python3 -m compileall -q blender_addon tests
python3 -m unittest discover -s tests -p "test_*.py" -v
```

3. Si tienes Blender 4.2+ instalado, valida también el add-on headless:

```bash
blender --background --factory-startup --python tests/blender_headless_check.py
```

4. Abre un Pull Request describiendo claramente el cambio y verificando que los workflows de GitHub Actions pasen en verde.

## Licencia de las contribuciones

Al enviar una contribución aceptas que se publique bajo la misma licencia **MIT** definida en [LICENSE](LICENSE).
