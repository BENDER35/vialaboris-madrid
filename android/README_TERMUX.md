# Versión Android bajo Termux

Esta versión permite ejecutar `vialaboris.py` directamente en Android usando **Termux** (sin compilar APK).

## 1. Instalar Termux

- Recomendado: Termux desde F-Droid.
- (Opcional) Instala "Termux:API" para poder abrir URLs con `termux-open-url`.

## 2. Preparar entorno

En Termux:

```bash
pkg update -y
pkg install -y python git openssl-tool termux-api
```

## 3. Obtener el proyecto

```bash
git clone https://github.com/BENDER35/vialaboris-madrid.git
cd vialaboris-madrid
pip install -r requirements.txt
```

## 4. Uso rápido

### Menú interactivo

```bash
bash android/termux_menu.sh
```

### Comandos directos

```bash
python vialaboris.py info
python vialaboris.py certificados
python vialaboris.py listar --filtro ingles
```

### Abrir portal/login en navegador Android

```bash
termux-open-url "https://vialaboris.comunidad.madrid/Formacion/"
termux-open-url "https://vialaboris.comunidad.madrid/Account/Login/ExternalLogin?returnUrl=%2F&provider=https%3A%2F%2Faccede.comunidad.madrid%2Foauth2%2Ftoken%2F"
```

## 5. Autenticación en Termux

- **Cl@ve PIN**: interactivo (código de un solo uso en la app Cl@ve PIN). Usa el navegador Android para completarlo.
- **Cl@ve Permanente**: puedes intentar modo `http` (best-effort), pero si hay 2FA/CSRF lo más fiable es completar en navegador.
- **Certificado digital**:
  - Si tienes el certificado en `.p12/.pfx` accesible desde Termux (por ejemplo en `~/storage/downloads`), puedes usar:

```bash
python vialaboris.py solicitar --metodo cert --modo http --cert-p12 ~/storage/downloads/mi_certificado.p12 --curso-url "URL_DEL_CURSO"
```

  - Para certificados instalados en el sistema Android, la selección/uso normalmente la gestiona el navegador/sistema; en ese caso completa el login en navegador.

## 6. Acceso a almacenamiento (para detectar .p12)

Concede acceso al almacenamiento compartido:

```bash
termux-setup-storage
```

Rutas típicas:
- `~/storage/downloads`
- `~/storage/shared/Download`

## 7. Limitaciones en Android/Termux

- No se puede listar el almacén interno de certificados del sistema Android por restricciones de privacidad.
- Cl@ve PIN y muchos flujos Cl@ve requieren interacción en navegador/app oficial.
- Selenium/navegador automatizado en Termux puede no estar disponible; por eso la versión Termux prioriza modo `http` + apertura de URLs con `termux-open-url`.

## 8. Seguridad

- No compartas tu `.p12` ni tu contraseña.
- No guardes contraseñas en scripts.
- Usa solo dominios oficiales de Vialaboris/Cl@ve.
