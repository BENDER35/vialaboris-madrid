# Versión Android (APK)

Esta carpeta contiene una versión Android sencilla (Kivy) que actúa como **asistente/lanzador** para:

- abrir el buscador de cursos de Vialaboris,
- abrir la pasarela de acceso (Cl@ve PIN / Cl@ve Permanente / certificado),
- detectar ficheros de certificado (`.p12/.pfx/.cer/.pem`) en carpetas accesibles del dispositivo.

## Por qué es un lanzador

En Android, la autenticación con Cl@ve y certificados está gestionada por el sistema/navegador y por apps oficiales:

- **Cl@ve PIN**: app oficial de Cl@ve.
- **Certificado digital**: instalado en el almacén de credenciales de Android o gestionado por el navegador.

Android restringe el acceso a certificados del sistema por privacidad, por lo que una app no puede "leer" todos los certificados internos como en escritorio. La app detecta ficheros de certificado en rutas comunes (Descargas/Documentos) y guía el flujo.

## Archivos

- `main.py` — app Kivy.
- `buildozer.spec` — configuración de Buildozer.

## Compilar APK (Linux)

Requisitos (Ubuntu/Debian):

```bash
sudo apt update
sudo apt install -y python3-pip python3-venv git zip unzip openjdk-17-jdk autoconf libtool pkg-config \
  zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake libffi-dev libssl-dev
pip3 install --user buildozer cython
```

Compilar:

```bash
cd android
buildozer android debug
```

El APK se generará en `android/bin/`.

## Instalar en el móvil

- Activa "Instalar apps desconocidas" (según versión Android).
- Copia el APK al móvil e instálalo.
- Alternativa con ADB:

```bash
adb install bin/vialaborismadrid-0.1.0-arm64-v8a-debug.apk
```

## Uso en Android

1. Pulsa **Detectar certificados** para localizar `.p12/.pfx` en Descargas.
2. Si necesitas importar un certificado: Ajustes > Seguridad > Cifrado y credenciales > Instalar certificado.
3. Pulsa **Buscar** para abrir el buscador de Vialaboris.
4. Pulsa **Abrir Cl@ve PIN/Permanente** para autenticarte en la pasarela oficial.
5. Completa la inscripción en el portal.

## Permisos

- `INTERNET`: para abrir/acceder al portal.

No se solicitan permisos de lectura amplia de almacenamiento; por eso la detección se limita a rutas comunes accesibles.
