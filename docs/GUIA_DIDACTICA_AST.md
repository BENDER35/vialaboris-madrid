# Guía didáutica (Bable/Asturianu)

## 1. Oxetivu

Esta guía esplica cómo usar el proyeutu **Vialaboris Madrid** pa:

- guetar cursos en Vialaboris (Comunidá de Madrid),
- detectar certificaos dixitales instalaos nel equipu,
- aniciar l'accesu con certificáu dixital, Cl@ve PIN o Cl@ve Permanente,
- completar la solicitú d'inscripción de forma guiada.

## 2. ¿Qué ye Vialaboris?

Vialaboris ye'l portal d'emplegu y formación de la Comunidá de Madrid. El buscador de cursos ta equí:

- https://vialaboris.comunidad.madrid/Formacion/

Pa inscribite suel facer falta identificase con certificáu dixital o Cl@ve.

## 3. Requisitos previos

1. **Python 3.9 o superior**.
2. Conexón a internet.
3. Instalar dependencies:

```bash
python3 -m pip install -r requirements.txt
```

4. (Opcional, recomendáu) Selenium pal mou navegador:

```bash
python3 -m pip install selenium
```

5. Pa certificados `.p12/.pfx` en mou HTTP: `openssl` instaláu.

## 4. Pasu a pasu

### Pasu 1: comprobar l'entornu

```bash
python3 vialaboris.py info
```

### Pasu 2: detectar certificaos dixitales

```bash
python3 vialaboris.py certificados
```

El programa busca en carpetes habituales, almacenes NSS/Firefox (Linux), almacén de Windows y llaveru de macOS.

Tamién pues indicar un certificáu a mano:

```bash
python3 vialaboris.py solicitar --metodo cert --modo http --cert-p12 /ruta/cert.p12 --curso-url "URL_DEL_CURS"
```

### Pasu 3: guetar cursos

```bash
python3 vialaboris.py listar --filtro "ingles"
```

Si nun sal resultados automáticos, usa'l buscador oficial na web.

### Pasu 4: solicitar un cursu

#### Opción A — Cl@ve Permanente (recomendada)

```bash
python3 vialaboris.py solicitar --metodo permanente --modo navegador --curso "ofimatica"
```

Va abrise'l navegador na pasarela oficial. Completa l'aniciu de sesión (y el 2FA si pidilu) y vuelve a la terminal pa calcar ENTER.

#### Opción B — Cl@ve PIN

```bash
python3 vialaboris.py solicitar --metodo pin --modo navegador --curso "soldadura"
```

Cl@ve PIN usa un códigu d'un solu usu na app móvil. El procesu ye interactivu.

#### Opción C — Certificáu dixital

```bash
python3 vialaboris.py solicitar --metodo cert --modo navegador --curso "alministrativu"
```

## 5. Mou HTTP vs mou navegador

| Mou | Cuándo usalu | Ventayes | Llendes |
|---|---|---|---|
| `navegador` | Cl@ve PIN, Cl@ve Permanente con 2FA, certificáu del navegador | Más fiable | Necesita Selenium/navegador |
| `http` | Automatización controlada, `.p12/.pfx` | Nun abre navegador | Puede fallar con CSRF/2FA/JS |

## 6. Seguridá

- Nun compartas el to `.p12/.pfx` nin la contraseña.
- Nun xubas certificaos al repositoriu.
- Usa `--dry-run` pa probar ensin unviar la inscripción.
- Comprueba que'l dominiu seya oficial.

## 7. Problemes comunes

- **Nun detecta certificaos**: pasa `--cert-p12` o importa'l certificáu nel sistema.
- **Nun confirma'l login**: usa `--modo navegador`.
- **Falta Selenium**: `pip install selenium`.
- **Nun apaez el cursu**: usa la web oficial y `--curso-url`.

## 8. Exerciciu práuticu

1. Executa `python3 vialaboris.py info`.
2. Executa `python3 vialaboris.py certificados --json`.
3. Gueta un cursu por palabra clave.
4. Llanza'l mou navegador con Cl@ve Permanente (ensin amosar credenciales).
5. Anota qué pasos foron automáticos y cuáles manuales.
