# Didactic Guide (English)

## 1. Goal

This guide explains how to use the **Vialaboris Madrid** project to:

- search for training courses on Vialaboris (Community of Madrid),
- detect digital certificates installed on your computer,
- start authentication with a digital certificate, Cl@ve PIN, or Cl@ve Permanente,
- complete the enrollment request in a guided way.

## 2. What is Vialaboris?

Vialaboris is the Community of Madrid's employment and training portal. The course search page is:

- https://vialaboris.comunidad.madrid/Formacion/

To enroll you usually need to authenticate with an accepted method (digital certificate or Cl@ve).

## 3. Prerequisites

1. **Python 3.9+**.
2. Internet connection.
3. Install dependencies:

```bash
python3 -m pip install -r requirements.txt
```

4. (Optional, recommended) Selenium for browser mode:

```bash
python3 -m pip install selenium
```

5. For `.p12/.pfx` certificate HTTP mode: `openssl` installed.

## 4. Step by step

### Step 1: Check the environment

```bash
python3 vialaboris.py info
```

### Step 2: Detect installed digital certificates

```bash
python3 vialaboris.py certificados
python3 vialaboris.py certificados --json
```

The detector checks common file locations, Linux NSS/Firefox stores, Windows certificate store, and macOS keychain.

You can also provide a certificate file explicitly:

```bash
python3 vialaboris.py solicitar --metodo cert --modo http --cert-p12 /path/cert.p12 --curso-url "COURSE_URL"
```

### Step 3: Search courses

```bash
python3 vialaboris.py listar --filtro "english"
```

If automatic extraction returns nothing, use the official search page directly.

### Step 4: Request enrollment

#### Option A — Cl@ve Permanente (recommended)

```bash
python3 vialaboris.py solicitar --metodo permanente --modo navegador --curso "office"
```

The browser opens the official login gateway. Complete login (and 2FA if requested), then return to the terminal and press ENTER.

#### Option B — Cl@ve PIN

```bash
python3 vialaboris.py solicitar --metodo pin --modo navegador --curso "welding"
```

Cl@ve PIN uses a one-time code from the mobile app. This flow is interactive by design.

#### Option C — Digital certificate

```bash
python3 vialaboris.py solicitar --metodo cert --modo navegador --curso "administrative"
```

## 5. HTTP mode vs browser mode

| Mode | Use when | Pros | Limits |
|---|---|---|---|
| `navegador` (browser) | Cl@ve PIN, Cl@ve Permanente with 2FA, browser/system cert selection | Most reliable, real interaction | Needs Selenium/browser |
| `http` | Controlled automation, `.p12/.pfx` mTLS | No browser | May fail on CSRF/2FA/JS flows |

## 6. Security best practices

- Never share your `.p12/.pfx` or passwords.
- Do not commit certificates to git.
- Use `--dry-run` for safe checks.
- Verify official domains only.

## 7. Troubleshooting

- **No certificates detected**: pass `--cert-p12` or import the cert into your OS/browser.
- **Login not confirmed automatically**: use `--modo navegador`.
- **Selenium missing**: `pip install selenium`.
- **Course not listed**: open the official site and use `--curso-url`.

## 8. Classroom exercise

1. Run `python3 vialaboris.py info`.
2. Run `python3 vialaboris.py certificados --json` and save the output.
3. Search for a course keyword.
4. Launch browser mode with Cl@ve Permanente (without exposing credentials).
5. Report which steps were automated and which required human action.
