# Vialaboris Madrid - Solicitud de cursos (Comunidad de Madrid)

Script y herramientas para facilitar la **búsqueda y solicitud de cursos** en [Vialaboris](https://vialaboris.comunidad.madrid/Formacion/) (portal de empleo/formación de la Comunidad de Madrid).

Soporta autenticación por:

- **Certificado digital** (auto-detección en el equipo: ficheros `.p12/.pfx` y almacenes del sistema/NSS/Firefox en Linux, almacén de Windows, llavero en macOS).
- **Cl@ve PIN** (flujo interactivo mediante modo navegador; el PIN es de un solo uso desde la app Cl@ve PIN).
- **Cl@ve Permanente** (usuario/DNI/NIE + contraseña; si hay 2FA/OTP, usar modo navegador).

> ⚠️ **Aviso importante**: Vialaboris es un portal Power Pages integrado con la pasarela de identidad Accede/Cl@ve de la Comunidad de Madrid. Los flujos de Cl@ve incluyen redirecciones, CSRF y en muchos casos 2FA/PIN de un solo uso. Por eso el modo **`--modo navegador`** es el recomendado y el más fiable. El modo `http` es *best-effort* (útil para certificado P12/mTLS directo y para automatizaciones controladas).

## Contenido del repositorio

- `vialaboris.py` — Script principal (Python 3).
- `vialaboris.bat` — Lanzador para Windows (CMD).
- `vialaboris.ps1` — Lanzador para PowerShell (Windows/Linux/macOS).
- `windows/` — Versión/packaging para Windows.
- `android/` — Versión Android APK (Kivy + Buildozer) y versión **Termux** para Android.
- `docs/` — Guías didácticas en español, inglés y bable.
- `tests/` — Pruebas básicas del script.
- `.github/workflows/` — CI y mirror automático.

## Requisitos

- Python 3.9+ (recomendado 3.10+)
- `requests` (`pip install -r requirements.txt`)
- Opcional para modo navegador: `selenium` + navegador/driver (`pip install selenium`)
- Para uso con certificado `.p12/.pfx`: `openssl` disponible en el sistema

## Instalación rápida

```bash
git clone https://github.com/<tu-usuario>/vialaboris-madrid.git
cd vialaboris-madrid
python3 -m pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
git clone https://github.com/<tu-usuario>/vialaboris-madrid.git
cd vialaboris-madrid
py -3 -m pip install -r requirements.txt
```

## Uso

### Ver información

```bash
python3 vialaboris.py info
```

### Detectar certificados digitales instalados

```bash
python3 vialaboris.py certificados
python3 vialaboris.py certificados --json
```

El detector busca:

- Ficheros `.p12/.pfx/.pem/.crt/.cer` en ubicaciones habituales (Descargas, Documentos, `~/.config/vialaboris`, etc.).
- Almacenes NSS (Firefox/Chrome en Linux) mediante `certutil`.
- Almacén de usuario de Windows (`Cert:\CurrentUser\My`) mediante PowerShell/certutil.
- Llavero de macOS mediante `security`.

También puedes indicar un certificado manualmente:

```bash
export VIALABORIS_CERT_PATH=/ruta/mi_certificado.p12
```

### Listar/buscar cursos

```bash
python3 vialaboris.py listar --filtro "ingles"
python3 vialaboris.py listar --filtro "administrativo"
```

> La extracción del catálogo es *best-effort* porque el portal carga contenido dinámicamente. Si no se extraen resultados, abre el buscador: https://vialaboris.comunidad.madrid/Formacion/

### Solicitar curso (recomendado: modo navegador)

#### Cl@ve Permanente

```bash
python3 vialaboris.py solicitar --metodo permanente --modo navegador --curso "NOMBRE DEL CURSO"
```

Se abrirá el navegador en la pasarela de acceso. Completa el login (y 2FA si aplica) y vuelve al terminal para continuar.

#### Cl@ve PIN

```bash
python3 vialaboris.py solicitar --metodo pin --modo navegador --curso "NOMBRE DEL CURSO"
```

Cl@ve PIN usa un código de un solo uso generado en la app móvil. El script abre la pasarela y tú introduces el PIN.

#### Certificado digital

```bash
python3 vialaboris.py solicitar --metodo cert --modo navegador --curso "NOMBRE DEL CURSO"
```

Para usar un `.p12/.pfx` directamente (modo http, mTLS):

```bash
python3 vialaboris.py solicitar --metodo cert --modo http --cert-p12 /ruta/certificado.p12 --curso-url "https://vialaboris.comunidad.madrid/..."
```

> En modo navegador, el certificado debe estar importado en el navegador/SO para que el diálogo de selección lo muestre.

### Opciones útiles

- `--curso "texto"`: nombre/código a buscar.
- `--curso-url URL`: URL directa de la acción formativa.
- `--dry-run`: no envía la inscripción (simulación).
- `--verbose`: depuración.
- `--headless`: navegador sin ventana (solo si tu flujo no requiere interacción).

## Windows

Ver [windows/README_WINDOWS.md](windows/README_WINDOWS.md).

Uso rápido:

```bat
vialaboris.bat certificados
vialaboris.bat solicitar --metodo permanente --modo navegador --curso "ingles"
```

## Android (APK)

Ver [android/README_ANDROID.md](android/README_ANDROID.md).

Se incluye una versión Android basada en **Kivy** (`android/main.py`) y configuración `buildozer.spec` para generar APK. La compilación de APK requiere entorno Linux con Buildozer/Android SDK/NDK.

## Android (Termux)

Ver [android/README_TERMUX.md](android/README_TERMUX.md).

Versión para ejecutar directamente en Android con **Termux** (sin compilar APK):

```bash
pkg install -y python git openssl-tool termux-api
pip install -r requirements.txt
bash android/termux_menu.sh
```

Incluye menú interactivo, apertura del portal con `termux-open-url` y detección de certificados `.p12/.pfx` en rutas de almacenamiento de Termux/Android.

## Seguridad y privacidad

- El script **no envía** tus credenciales ni certificados a servidores de terceros: solo interactúa con los dominios del portal/Cl@ve.
- No guardes contraseñas en texto plano. El script pide la contraseña por consola cuando hace falta.
- Usa el modo navegador para minimizar el manejo de credenciales por el script.
- Revisa el código antes de usarlo.

## Pruebas

```bash
python3 tests/test_vialaboris.py
```

Las pruebas incluidas son básicas (CLI, detección JSON, manejo de PIN). No realizan logins reales.

## Limitaciones conocidas

- El catálogo de Vialaboris se renderiza dinámicamente (Power Pages); la extracción automática puede devolver pocos resultados.
- Cl@ve PIN es intrínsecamente interactivo (OTP de un solo uso).
- Cl@ve Permanente puede requerir 2FA.
- La inscripción final depende del estado de sesión y de la estructura interna del portal; el modo navegador es el camino más fiable.

## Licencia

MIT (ver `LICENSE`).

---

## Versión para Linux de bajos recursos / equipos antiguos (release aparte)

Se publica una release separada **`v2026.12.20-lowres`** pensada para equipos con pocos recursos o hardware antiguo.

### Artefactos (según el proyecto)
- `*-linux-portable.zip` / `.tar.gz`: paquete portable para Linux (scripts/JAR/binarios incluidos cuando aplica).
- `*_all.deb` / `*_amd64.deb`: paquete Debian/Ubuntu.
- `*-windows-x64.zip`: ejecutable/paquete para Windows x64 (cuando aplica).
- `*-linux-x64.zip`, `*-linux-arm64.zip`, `*-linux-armhf.zip`: binarios Linux (cuando aplica).
- `*.jar`: ejecutable Java (requiere JRE 8+), opción ligera para equipos antiguos.

### Recomendaciones para equipos antiguos / bajos recursos
- Preferir el binario/script/ JAR más simple (menor RAM/CPU).
- En Linux usar `.deb` o el paquete portable `.tar.gz`.
- Evitar modos con historial completo o ejecución paralela masiva; usar opciones de límite cuando existan.
- No requiere GPU ni servicios en segundo plano.
