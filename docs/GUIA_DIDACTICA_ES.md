# Guía didáctica (Español)

## 1. Objetivo

Esta guía explica, paso a paso, cómo usar el proyecto **Vialaboris Madrid** para:

- buscar cursos en Vialaboris (Comunidad de Madrid),
- detectar certificados digitales instalados en tu equipo,
- iniciar el acceso con certificado digital, Cl@ve PIN o Cl@ve Permanente,
- completar la solicitud de inscripción de forma guiada.

## 2. ¿Qué es Vialaboris?

Vialaboris es el portal de la Comunidad de Madrid para el empleo y la formación. El buscador de cursos está en:

- https://vialaboris.comunidad.madrid/Formacion/

Para inscribirte normalmente necesitas identificarte mediante un sistema admitido (certificado digital o Cl@ve).

## 3. Requisitos previos

1. **Python 3.9 o superior** instalado.
2. Conexión a internet.
3. Dependencias del proyecto:

```bash
python3 -m pip install -r requirements.txt
```

4. (Opcional, recomendado) **Selenium** para el modo navegador:

```bash
python3 -m pip install selenium
```

5. Para certificados `.p12/.pfx` en modo HTTP: tener `openssl` instalado.

## 4. Estructura del proyecto

- `vialaboris.py`: programa principal.
- `vialaboris.bat` / `vialaboris.ps1`: lanzadores para Windows.
- `tests/`: pruebas.
- `android/`: versión Android/APK.
- `windows/`: instrucciones de Windows.

## 5. Paso a paso

### Paso 1: comprobar el entorno

```bash
python3 vialaboris.py info
```

Esto muestra la URL del portal, tu sistema operativo y los métodos disponibles.

### Paso 2: detectar certificados digitales

```bash
python3 vialaboris.py certificados
```

El programa busca certificados en:

- carpetas comunes (Descargas, Documentos, configuración del usuario),
- almacenes NSS/Firefox (Linux),
- almacén de Windows (si estás en Windows),
- llavero de macOS (si estás en macOS).

Si tu certificado está en un `.p12` o `.pfx`, también puedes indicarlo directamente:

```bash
python3 vialaboris.py solicitar --metodo cert --modo http --cert-p12 /ruta/cert.p12 --curso-url "URL_DEL_CURSO"
```

### Paso 3: buscar cursos

```bash
python3 vialaboris.py listar --filtro "ingles"
```

Si el portal no devuelve resultados extraíbles automáticamente, abre el buscador oficial:

- https://vialaboris.comunidad.madrid/Formacion/

### Paso 4: solicitar un curso

#### Opción A — Cl@ve Permanente (recomendada)

```bash
python3 vialaboris.py solicitar --metodo permanente --modo navegador --curso "ofimatica"
```

Qué ocurrirá:

1. Se abre el navegador en la pasarela de acceso.
2. Inicias sesión con tu DNI/NIE y contraseña.
3. Si te piden código de verificación (2FA), lo introduces.
4. Vuelves al terminal y pulsas ENTER.
5. El script te lleva a la página de formación y rellena la búsqueda cuando puede.

#### Opción B — Cl@ve PIN

```bash
python3 vialaboris.py solicitar --metodo pin --modo navegador --curso "soldadura"
```

Recuerda: Cl@ve PIN genera un código de un solo uso en la app móvil. Debes tener la app instalada y activa.

#### Opción C — Certificado digital

```bash
python3 vialaboris.py solicitar --metodo cert --modo navegador --curso "auxiliar administrativo"
```

En el modo navegador, selecciona tu certificado en el diálogo del sistema/navegador.

## 6. Modo HTTP vs modo navegador

| Modo | Cuándo usarlo | Ventajas | Limitaciones |
|---|---|---|---|
| `navegador` | Cl@ve PIN, Cl@ve Permanente con 2FA, certificado en almacén del navegador | Más fiable, soporta interacción real | Requiere Selenium/navegador |
| `http` | Automatización controlada, certificado `.p12/.pfx` | No abre navegador | Puede no completar flujos con CSRF/2FA/JS |

## 7. Buenas prácticas de seguridad

- No compartas tu `.p12/.pfx` ni tu contraseña.
- No subas certificados al repositorio.
- Usa `--dry-run` cuando quieras comprobar el flujo sin enviar la inscripción.
- Revisa que la URL sea oficial (`vialaboris.comunidad.madrid` / `clave.gob.es`).

## 8. Resolución de problemas

- **"No se detectaron certificados"**: indica la ruta con `--cert-p12` o importa el certificado en el sistema.
- **"No se pudo confirmar login automático"**: usa `--modo navegador`.
- **"Falta selenium"**: instala `pip install selenium`.
- **El curso no aparece en el listado**: usa el buscador web oficial y copia la URL con `--curso-url`.

## 9. Ejercicio práctico (para clase)

1. Ejecuta `python3 vialaboris.py info`.
2. Ejecuta `python3 vialaboris.py certificados --json` y guarda la salida.
3. Busca cursos con la palabra "digital".
4. Lanza el modo navegador con Cl@ve Permanente (sin compartir credenciales en pantalla).
5. Documenta qué pasos fueron automáticos y cuáles requirieron intervención humana.
