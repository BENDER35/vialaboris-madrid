# Versión Windows

Esta carpeta documenta el uso de Vialaboris Madrid en Windows.

## Opción 1: Usar el script directamente (recomendado)

1. Instala Python 3 desde https://www.python.org/downloads/ (marca "Add Python to PATH").
2. Abre PowerShell en la carpeta del proyecto.
3. Instala dependencias:

```powershell
py -3 -m pip install -r requirements.txt
py -3 -m pip install selenium
```

4. Ejecuta:

```powershell
.\vialaboris.ps1 info
.\vialaboris.ps1 certificados
.\vialaboris.ps1 solicitar --metodo permanente --modo navegador --curso "ingles"
```

O con CMD:

```bat
vialaboris.bat certificados
vialaboris.bat solicitar --metodo pin --modo navegador --curso "ingles"
```

## Opción 2: Ejecutable (PyInstaller)

Si quieres un `.exe`:

```powershell
py -3 -m pip install pyinstaller
py -3 -m PyInstaller --onefile --name vialaboris-madrid ..\vialaboris.py
```

El ejecutable quedará en `dist\vialaboris-madrid.exe`.

## Detección de certificados en Windows

El script intenta leer certificados personales de:

- `Cert:\CurrentUser\My` (PowerShell)
- `certutil -store -user My` (fallback)

Para usar certificado en modo navegador, debe estar importado en Windows/navegador (Chrome/Edge usan el almacén del sistema; Firefox puede usar el suyo propio).

## Cl@ve / Autofirma

- **Cl@ve PIN**: usa el modo navegador e introduce el PIN de la app.
- **Cl@ve Permanente**: usa el modo navegador; si hay 2FA, complétalo en la web.
- **Certificado digital**: selecciona el certificado en el diálogo del navegador o usa `.p12` en modo `http`.

## Nota sobre SmartScreen

Si generas un `.exe` sin firmar, Windows SmartScreen puede mostrar aviso. Firma el ejecutable o usa el script Python directamente.
