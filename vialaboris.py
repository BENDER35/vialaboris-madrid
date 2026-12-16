#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vialaboris Madrid - Solicitud de cursos (Comunidad de Madrid)
Soporta autenticación por:
  - Certificado digital (auto-detección en almacenes del sistema)
  - Cl@ve PIN
  - Cl@ve Permanente

Uso:
  python vialaboris.py listar [--filtro TEXTO] [--familia FAMILIA]
  python vialaboris.py solicitar --curso ID_O_CODIGO --metodo cert|pin|permanente [opciones]
  python vialaboris.py certificados
  python vialaboris.py info

Más información: ver README.md
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import platform
import re
import subprocess
import sys
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse, parse_qs

# Optional dependencies handled gracefully
try:
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.ssl_ import create_urllib3_context
except Exception:
    requests = None  # type: ignore

BASE_URL = "https://vialaboris.comunidad.madrid"
FORMACION_URL = f"{BASE_URL}/Formacion/"
LOGIN_URL = f"{BASE_URL}/Account/Login/ExternalLogin?returnUrl=%2F&provider=https%3A%2F%2Faccede.comunidad.madrid%2Foauth2%2Ftoken%2F"
ACCEDE_PROVIDER = "https://accede.comunidad.madrid/oauth2/token/"
CLAVE_URL = "https://clave.gob.es/"
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 VialaborisScript/1.0"

CONFIG_DIR = Path(os.environ.get("VIALABORIS_CONFIG", Path.home() / ".config" / "vialaboris"))
CONFIG_FILE = CONFIG_DIR / "config.json"


def eprint(*a: Any) -> None:
    print(*a, file=sys.stderr)


def info(msg: str) -> None:
    print(f"[INFO] {msg}")


def warn(msg: str) -> None:
    print(f"[AVISO] {msg}")


def ok(msg: str) -> None:
    print(f"[OK] {msg}")


def fail(msg: str) -> None:
    print(f"[ERROR] {msg}")


def ensure_requests() -> None:
    if requests is None:
        fail("Falta la dependencia 'requests'. Instálala con: pip install requests")
        sys.exit(2)


def load_config() -> Dict[str, Any]:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_config(cfg: Dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


# ---------------------- Certificate detection ----------------------

@dataclass
class CertificateInfo:
    source: str          # system/windows/nss/firefox/pkcs12/path
    name: str
    subject: str = ""
    issuer: str = ""
    serial: str = ""
    not_after: str = ""
    path: str = ""       # file path if applicable
    store: str = ""      # store name/location
    has_private_key: bool = False
    usable_for_auth: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _run(cmd: List[str], timeout: int = 15) -> Tuple[int, str, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except FileNotFoundError:
        return 127, "", f"command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except Exception as ex:
        return 1, "", str(ex)


def _parse_openssl_x509_text(text: str, source: str, path: str = "", store: str = "") -> CertificateInfo:
    subject = issuer = serial = not_after = ""
    for line in text.splitlines():
        line = line.strip()
        if line.lower().startswith("subject:") or line.lower().startswith("subject="):
            subject = line.split(":", 1)[-1].split("=", 1)[-1].strip() if ":" in line else line.split("=", 1)[-1].strip()
        elif line.lower().startswith("issuer:") or line.lower().startswith("issuer="):
            issuer = line.split(":", 1)[-1].split("=", 1)[-1].strip() if ":" in line else line.split("=", 1)[-1].strip()
        elif line.lower().startswith("serial:") or "serial number" in line.lower():
            serial = line.split(":", 1)[-1].strip() if ":" in line else line
        elif "not after" in line.lower():
            not_after = line.split(":", 1)[-1].strip() if ":" in line else line
    # friendly name from subject CN
    name = subject
    m = re.search(r"CN\s*=\s*([^,/]+)", subject)
    if m:
        name = m.group(1).strip()
    return CertificateInfo(
        source=source, name=name or Path(path).name or "certificado", subject=subject,
        issuer=issuer, serial=serial, not_after=not_after, path=path, store=store,
        has_private_key=path.lower().endswith((".p12", ".pfx")),
        usable_for_auth=bool(path) and path.lower().endswith((".p12", ".pfx", ".pem", ".crt"))
    )


def detect_cert_files() -> List[CertificateInfo]:
    """Detect certificate files in common locations."""
    certs: List[CertificateInfo] = []
    home = Path.home()
    candidates: List[Path] = []
    search_dirs = [
        home / ".config" / "vialaboris",
        home / "Descargas",
        home / "Downloads",
        home / "Documentos",
        home / "Documents",
        home / ".afirma" / "certificates",
        home / ".local" / "share" / "certificates",
        Path("/usr/local/share/ca-certificates"),
        # Termux / Android common locations
        home / "storage" / "downloads",
        home / "storage" / "shared" / "Download",
        home / "storage" / "shared" / "Downloads",
        home / "storage" / "shared" / "Documents",
        Path("/sdcard/Download"),
        Path("/sdcard/Downloads"),
        Path("/sdcard/Documents"),
        Path("/storage/emulated/0/Download"),
        Path("/storage/emulated/0/Downloads"),
        Path("/storage/emulated/0/Documents"),
    ]
    # Windows common locations
    if platform.system().lower() == "windows":
        appdata = os.environ.get("APPDATA", "")
        userprofile = os.environ.get("USERPROFILE", str(home))
        search_dirs += [
            Path(userprofile) / "Desktop",
            Path(userprofile) / "Downloads",
            Path(userprofile) / "Documents",
            Path(appdata) / "Adobe" / "Acrobat" / "Security",
        ]
    exts = {".p12", ".pfx", ".pemt", ".pem", ".crt", ".cer"}
    seen: set = set()
    for d in search_dirs:
        if not d.exists() or not d.is_dir():
            continue
        try:
            for p in d.rglob("*"):
                if not p.is_file():
                    continue
                # skip huge dirs by depth-ish heuristic (rglob already walks)
                if p.suffix.lower() in {".p12", ".pfx"}:
                    rp = str(p.resolve())
                    if rp in seen:
                        continue
                    seen.add(rp)
                    certs.append(_inspect_cert_file(p))
        except PermissionError:
            continue
        except Exception:
            continue
    # Also check explicit env var
    extra = os.environ.get("VIALABORIS_CERT_PATH")
    if extra:
        p = Path(extra)
        if p.exists() and str(p.resolve()) not in seen:
            certs.append(_inspect_cert_file(p))
    return certs


def _inspect_cert_file(path: Path) -> CertificateInfo:
    source = "pkcs12" if path.suffix.lower() in {".p12", ".pfx"} else "file"
    # Try to extract metadata with openssl (non-interactive; may fail for encrypted p12 without pass)
    rc, out, err = _run(["openssl", "pkcs12", "-info", "-in", str(path), "-nokeys", "-passin", "pass:"], timeout=10)
    text = out + "\n" + err
    if "subject" in text.lower() or "issuer" in text.lower():
        ci = _parse_openssl_x509_text(text, source=source, path=str(path))
        ci.has_private_key = True
        ci.usable_for_auth = True
        return ci
    # Fallback: try x509 for pem/crt
    if path.suffix.lower() in {".pem", ".crt", ".cer"}:
        rc2, out2, _ = _run(["openssl", "x509", "-in", str(path), "-noout", "-subject", "-issuer", "-serial", "-enddate"], timeout=10)
        if rc2 == 0 and out2.strip():
            return _parse_openssl_x509_text(out2, source=source, path=str(path))
    return CertificateInfo(
        source=source, name=path.name, path=str(path),
        has_private_key=path.suffix.lower() in {".p12", ".pfx"},
        usable_for_auth=path.suffix.lower() in {".p12", ".pfx", ".pem"}
    )

def detect_linux_nss_certs() -> List[CertificateInfo]:
    """Detect certs from NSS databases (Firefox/Chrome on Linux)."""
    certs: List[CertificateInfo] = []
    home = Path.home()
    nss_dirs: List[Path] = []
    # Firefox profiles
    for base in [home / ".mozilla" / "firefox", home / "snap" / "firefox" / "common" / ".mozilla" / "firefox"]:
        if base.exists():
            for p in base.glob("*.default*"):
                if (p / "cert9.db").exists() or (p / "cert8.db").exists():
                    nss_dirs.append(p)
    # System/shared nss
    for p in [home / ".pki" / "nssdb", Path("/etc/pki/nssdb")]:
        if p.exists():
            nss_dirs.append(p)
    # Chrome/Chromium use NSS on linux sometimes
    for base in [home / ".pki" / "nssdb"]:
        if base.exists() and base not in nss_dirs:
            nss_dirs.append(base)

    seen = set()
    for db in nss_dirs:
        rc, out, err = _run(["certutil", "-L", "-d", f"sql:{db}"], timeout=10)
        if rc != 0:
            rc, out, err = _run(["certutil", "-L", "-d", str(db)], timeout=10)
        if rc != 0:
            continue
        for line in out.splitlines():
            line = line.rstrip()
            if not line or line.startswith("Certificate Nickname") or line.startswith("SSL,"):
                continue
            # split nickname from trust attrs (last columns)
            m = re.match(r"^(.+?)\s{2,}([CTucPp,]+)\s*$", line)
            nick = m.group(1).strip() if m else line.strip()
            trust = m.group(2).strip() if m else ""
            if not nick or nick in seen:
                continue
            seen.add(nick)
            # Filter likely personal certs (have 'u' trust) or show all
            has_private = "u" in trust.lower()
            # get details
            rc2, out2, _ = _run(["certutil", "-L", "-d", f"sql:{db}", "-n", nick], timeout=10)
            if rc2 != 0:
                rc2, out2, _ = _run(["certutil", "-L", "-d", str(db), "-n", nick], timeout=10)
            subject = issuer = serial = not_after = ""
            for l in out2.splitlines():
                ls = l.strip()
                if ls.startswith("Subject:"):
                    # "Subject: "CN=...""
                    subject = ls.split("Subject:", 1)[1].strip().strip('"')
                elif ls.startswith("Issuer:"):
                    issuer = ls.split("Issuer:", 1)[1].strip().strip('"')
                elif ls.startswith("Serial Number:"):
                    serial = ls.split("Serial Number:", 1)[1].strip()
                elif "Not After" in ls:
                    not_after = ls.split(":", 1)[-1].strip()
            name = nick
            mcn = re.search(r"CN\s*=\s*([^,]+)", subject)
            if mcn:
                name = mcn.group(1).strip()
            certs.append(CertificateInfo(
                source="nss", name=name, subject=subject, issuer=issuer,
                serial=serial, not_after=not_after, path=str(db), store=f"NSS:{db}",
                has_private_key=has_private, usable_for_auth=has_private
            ))
    return certs


def detect_windows_certs() -> List[CertificateInfo]:
    """Detect certs from Windows certificate store via PowerShell/certutil."""
    certs: List[CertificateInfo] = []
    if platform.system().lower() != "windows":
        return certs
    ps = r"""
$stores = @('Cert:\CurrentUser\My','Cert:\LocalMachine\My')
foreach ($s in $stores) {
  if (Test-Path $s) {
    Get-ChildItem -Path $s | ForEach-Object {
      $obj = [PSCustomObject]@{
        Subject=$_.Subject; Issuer=$_.Issuer; Thumbprint=$_.Thumbprint;
        NotAfter=$_.NotAfter.ToString('yyyy-MM-dd'); HasPrivateKey=$_.HasPrivateKey;
        SerialNumber=$_.SerialNumber; Store=$s;
        FriendlyName=$_.FriendlyName
      }
      $obj | ConvertTo-Json -Compress
    }
  }
}
"""
    rc, out, err = _run(["powershell", "-NoProfile", "-Command", ps], timeout=20)
    if rc != 0:
        rc, out, err = _run(["pwsh", "-NoProfile", "-Command", ps], timeout=20)
    if rc != 0:
        # fallback to certutil
        rc2, out2, _ = _run(["certutil", "-store", "-user", "My"], timeout=20)
        if rc2 == 0:
            # very rough parse
            blocks = re.split(r"={10,}", out2)
            for b in blocks:
                msub = re.search(r"Subject:\s*(.+)", b)
                miss = re.search(r"Issuer:\s*(.+)", b)
                mser = re.search(r"Serial Number:\s*(.+)", b)
                if msub:
                    subject = msub.group(1).strip()
                    name_m = re.search(r"CN=([^,]+)", subject)
                    certs.append(CertificateInfo(
                        source="windows", name=name_m.group(1).strip() if name_m else subject,
                        subject=subject, issuer=miss.group(1).strip() if miss else "",
                        serial=mser.group(1).strip() if mser else "",
                        store="Cert:\\CurrentUser\\My", has_private_key=True, usable_for_auth=True
                    ))
        return certs
    for line in out.splitlines():
        line = line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
            subject = obj.get("Subject", "")
            name = obj.get("FriendlyName") or ""
            if not name:
                m = re.search(r"CN=([^,]+)", subject)
                name = m.group(1).strip() if m else subject
            certs.append(CertificateInfo(
                source="windows", name=name, subject=subject,
                issuer=obj.get("Issuer", ""), serial=obj.get("SerialNumber", obj.get("Thumbprint", "")),
                not_after=obj.get("NotAfter", ""), store=obj.get("Store", ""),
                has_private_key=bool(obj.get("HasPrivateKey")), usable_for_auth=bool(obj.get("HasPrivateKey"))
            ))
        except Exception:
            continue
    return certs


def detect_macos_certs() -> List[CertificateInfo]:
    """Detect identities from macOS Keychain."""
    certs: List[CertificateInfo] = []
    if platform.system().lower() != "darwin":
        return certs
    rc, out, _ = _run(["security", "find-identity", "-v", "-p", "codesigning"], timeout=15)
    # also try without policy for all identities
    rc2, out2, _ = _run(["security", "find-identity", "-v"], timeout=15)
    combined = (out + "\n" + out2).splitlines()
    seen = set()
    for line in combined:
        m = re.search(r'^\s*\d+\)\s+([A-F0-9]+)\s+"([^"]+)"', line)
        if not m:
            continue
        fp, name = m.group(1), m.group(2)
        if fp in seen:
            continue
        seen.add(fp)
        certs.append(CertificateInfo(
            source="macos-keychain", name=name, subject=name, serial=fp,
            store="keychain", has_private_key=True, usable_for_auth=True
        ))
    return certs


def detect_all_certificates() -> List[CertificateInfo]:
    certs: List[CertificateInfo] = []
    # 1. explicit/configured file
    # 2. common file locations
    certs.extend(detect_cert_files())
    # 3. OS stores
    system = platform.system().lower()
    if system == "windows":
        certs.extend(detect_windows_certs())
    elif system == "darwin":
        certs.extend(detect_macos_certs())
    else:
        certs.extend(detect_linux_nss_certs())
    # de-dup by (name, serial, path)
    uniq: List[CertificateInfo] = []
    seen = set()
    for c in certs:
        k = (c.name.strip().lower(), c.serial.strip().lower(), c.path.strip().lower(), c.store.strip().lower())
        if k in seen:
            continue
        seen.add(k)
        uniq.append(c)
    return uniq

# ---------------------- HTTP / Portal client ----------------------

class TLSClientCertAdapter(HTTPAdapter):
    """Mount adapter that can use a PKCS12 cert via temp PEM extraction."""

    def __init__(self, cert_file: Optional[str] = None, key_file: Optional[str] = None,
                 pkcs12_path: Optional[str] = None, pkcs12_password: Optional[str] = None, **kwargs):
        self.cert_file = cert_file
        self.key_file = key_file
        self.pkcs12_path = pkcs12_path
        self.pkcs12_password = pkcs12_password
        self._tmp_files: List[str] = []
        super().__init__(**kwargs)

    def init_poolmanager(self, *args, **kwargs):
        ctx = create_urllib3_context()
        if self.pkcs12_path:
            cert_path, key_path = _extract_pkcs12_to_pem(self.pkcs12_path, self.pkcs12_password or "")
            self._tmp_files.extend([cert_path, key_path])
            ctx.load_cert_chain(certfile=cert_path, keyfile=key_path)
        elif self.cert_file:
            ctx.load_cert_chain(certfile=self.cert_file, keyfile=self.key_file)
        kwargs["ssl_context"] = ctx
        return super().init_poolmanager(*args, **kwargs)

    def cleanup(self):
        for p in self._tmp_files:
            try:
                os.remove(p)
            except Exception:
                pass


def _extract_pkcs12_to_pem(p12_path: str, password: str) -> Tuple[str, str]:
    """Extract cert and key from PKCS12 to temp PEM files. Returns (cert_path, key_path)."""
    import tempfile
    pw = password or ""
    # cert
    rc, cert_out, cert_err = _run([
        "openssl", "pkcs12", "-in", p12_path, "-clcerts", "-nokeys",
        "-passin", f"pass:{pw}", "-legacy"
    ], timeout=20)
    if rc != 0:
        # retry without -legacy for newer openssl combos
        rc, cert_out, cert_err = _run([
            "openssl", "pkcs12", "-in", p12_path, "-clcerts", "-nokeys",
            "-passin", f"pass:{pw}"
        ], timeout=20)
    if rc != 0:
        raise RuntimeError(f"No se pudo extraer el certificado del P12: {cert_err.strip() or cert_out.strip()}")
    # key
    rc, key_out, key_err = _run([
        "openssl", "pkcs12", "-in", p12_path, "-nocerts", "-nodes",
        "-passin", f"pass:{pw}", "-legacy"
    ], timeout=20)
    if rc != 0:
        rc, key_out, key_err = _run([
            "openssl", "pkcs12", "-in", p12_path, "-nocerts", "-nodes",
            "-passin", f"pass:{pw}"
        ], timeout=20)
    if rc != 0:
        raise RuntimeError(f"No se pudo extraer la clave privada del P12: {key_err.strip() or key_out.strip()}")
    # strip bag attributes, keep PEM blocks
    def extract_pem(text: str) -> str:
        blocks = re.findall(r"-----BEGIN [A-Z0-9 ]+-----.*?-----END [A-Z0-9 ]+-----", text, re.S)
        return "\n".join(blocks) + "\n" if blocks else text

    cert_pem = extract_pem(cert_out)
    key_pem = extract_pem(key_out)
    if "BEGIN" not in cert_pem or "BEGIN" not in key_pem:
        raise RuntimeError("El archivo P12 no contiene certificado/clave extraíble. Comprueba la contraseña.")
    fd_c, cert_path = tempfile.mkstemp(prefix="vialaboris_cert_", suffix=".pem")
    fd_k, key_path = tempfile.mkstemp(prefix="vialaboris_key_", suffix=".pem")
    os.write(fd_c, cert_pem.encode("utf-8"))
    os.close(fd_c)
    os.write(fd_k, key_pem.encode("utf-8"))
    os.close(fd_k)
    os.chmod(cert_path, 0o600)
    os.chmod(key_path, 0o600)
    return cert_path, key_path


class VialaborisClient:
    def __init__(self, timeout: int = 30, verbose: bool = False):
        ensure_requests()
        self.timeout = timeout
        self.verbose = verbose
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.9,en;q=0.5",
        })
        self._cert_adapter: Optional[TLSClientCertAdapter] = None

    def log(self, *a: Any) -> None:
        if self.verbose:
            eprint("[DEBUG]", *a)

    def close(self) -> None:
        if self._cert_adapter:
            self._cert_adapter.cleanup()
        self.session.close()

    def configure_client_cert(self, p12_path: Optional[str] = None, p12_password: Optional[str] = None,
                              cert_path: Optional[str] = None, key_path: Optional[str] = None) -> None:
        """Configure mTLS client certificate for the session."""
        adapter = TLSClientCertAdapter(
            cert_file=cert_path, key_file=key_path,
            pkcs12_path=p12_path, pkcs12_password=p12_password
        )
        self._cert_adapter = adapter
        self.session.mount("https://", adapter)
        # requests also needs cert set for some cases; but adapter ssl_context handles it
        self.log("Certificado cliente configurado")

    def get(self, url: str, **kw) -> "requests.Response":
        kw.setdefault("timeout", self.timeout)
        kw.setdefault("allow_redirects", True)
        r = self.session.get(url, **kw)
        self.log("GET", url, "->", r.status_code, "final:", r.url)
        return r

    def post(self, url: str, **kw) -> "requests.Response":
        kw.setdefault("timeout", self.timeout)
        kw.setdefault("allow_redirects", True)
        r = self.session.post(url, **kw)
        self.log("POST", url, "->", r.status_code, "final:", r.url)
        return r

    # ---------- Public scraping ----------

    def fetch_courses(self) -> List[Dict[str, Any]]:
        """Fetch course catalog from the public Formación page.
        The page embeds course/family/area data in JS arrays and also renders cards.
        We extract what we can reliably from the HTML.
        """
        r = self.get(FORMACION_URL)
        r.raise_for_status()
        html = r.text
        courses: List[Dict[str, Any]] = []
        # Extract familia/area option mappings for context
        families: Dict[str, str] = {}
        for m in re.finditer(r'<option\s+value="(\{[^}]+\})"[^>]*label="([^"]+)"', html):
            families[m.group(1)] = m.group(2)
        # Try to extract course cards/items. The portal renders them dynamically, but often
        # includes JSON in data attributes or script blocks.
        # Look for embedded JSON objects with course-like fields
        json_blocks = re.findall(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', html, re.S | re.I)
        for block in json_blocks:
            try:
                data = json.loads(block)
                if isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and any(k in item for k in ("name", "title", "codigo", "cr962_name")):
                            courses.append(item)
            except Exception:
                pass
        # Also try to parse visible course entries from links/forms
        # Look for "Inscrib" links or course detail URLs
        for m in re.finditer(r'href="(/Formacion/[^"]+)"[^>]*>([^<]{5,200})</a>', html, re.I):
            url, name = m.group(1), self._clean(m.group(2))
            if name.lower() in ("formación", "formacion"):
                continue
            courses.append({"name": name, "url": urljoin(BASE_URL, url), "source": "html-link"})
        # Extract any cr962 entity references
        for m in re.finditer(r'data-entity="([^"]+)"[^>]*data-id="([^"]+)"[^>]*>(.*?)</[^>]+>', html, re.S | re.I):
            courses.append({"entity": m.group(1), "id": m.group(2), "name": self._clean(m.group(3))})
        # Extract option labels that look like course names (from the search select)
        for m in re.finditer(r'<option\s+value="(\{[^}]+\})"\s+label="([^"]{5,})"', html):
            val, label = m.group(1), self._clean(m.group(2))
            # heuristic: course-like entries are longer and not family names in our map
            if val not in families and len(label) > 10:
                courses.append({"name": label, "id": val, "source": "form-option"})
        # De-dup
        uniq = []
        seen = set()
        for c in courses:
            k = json.dumps(c, sort_keys=True, ensure_ascii=False)
            if k in seen:
                continue
            seen.add(k)
            uniq.append(c)
        return uniq

    def _clean(self, s: str) -> str:
        s = re.sub(r'<[^>]+>', ' ', s)
        s = re.sub(r'\s+', ' ', s).strip()
        return s

    def search_courses(self, query: Optional[str] = None, family: Optional[str] = None) -> List[Dict[str, Any]]:
        """Best-effort course search. Returns extracted courses filtered locally."""
        courses = self.fetch_courses()
        if query:
            q = query.lower().strip()
            courses = [c for c in courses if q in json.dumps(c, ensure_ascii=False).lower()]
        if family:
            f = family.lower().strip()
            courses = [c for c in courses if f in json.dumps(c, ensure_ascii=False).lower()]
        return courses

    # ---------- Auth flows (best-effort, interactive-safe) ----------

    def start_login(self) -> "requests.Response":
        """Start the login flow via the portal's external login link."""
        return self.get(LOGIN_URL)

    def login_with_certificate(self, p12_path: Optional[str] = None, p12_password: Optional[str] = None,
                                cert_path: Optional[str] = None, key_path: Optional[str] = None) -> Dict[str, Any]:
        """Attempt certificate-based login.

        This configures the client TLS certificate and follows the portal login redirect.
        Real mTLS flows (FNMT/DNIe via middleware) depend on the system/browser stack;
        for P12/PFX files we perform mTLS directly.
        For system-store certs on Windows/macOS, we delegate to the native browser flow (see docs).
        """
        result = {"ok": False, "method": "certificado", "steps": []}
        if p12_path:
            self.configure_client_cert(p12_path=p12_path, p12_password=p12_password)
            result["steps"].append(f"Certificado P12 cargado: {p12_path}")
        elif cert_path:
            self.configure_client_cert(cert_path=cert_path, key_path=key_path)
            result["steps"].append(f"Certificado PEM cargado: {cert_path}")
        else:
            result["error"] = "No se proporcionó certificado. Usa --cert-p12 RUTA o --cert-pem RUTA."
            return result

        try:
            r = self.start_login()
            result["steps"].append(f"Login redirect -> {r.status_code} {r.url}")
            # If we landed back on vialaboris and see sign-out/profile markers, assume logged in
            if r.status_code == 200 and self._looks_logged_in(r.text, r.url):
                result["ok"] = True
                result["final_url"] = r.url
                result["message"] = "Sesión iniciada (detección heurística)."
            else:
                result["ok"] = False
                result["final_url"] = r.url
                result["message"] = (
                    "Se completó el intercambio TLS pero no se pudo confirmar la sesión automáticamente. "
                    "Es posible que el portal requiera selección interactiva de certificado en navegador. "
                    "Usa --modo navegador o la versión con Selenium."
                )
                # Save debug snapshot
                snap = CONFIG_DIR / "last_login_response.html"
                try:
                    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
                    snap.write_text(r.text[:200000], encoding="utf-8")
                    result["debug_snapshot"] = str(snap)
                except Exception:
                    pass
        except Exception as ex:
            result["error"] = str(ex)
        return result

    def login_with_clave_permanente(self, username: str, password: str) -> Dict[str, Any]:
        """Attempt Cl@ve Permanente login via the Cl@ve gateway.

        NOTE: The real Cl@ve flow involves redirects and anti-CSRF tokens that change.
        This method performs a best-effort form submission. For robust automation,
        use --modo navegador (Selenium) which drives the real UI.
        """
        result = {"ok": False, "method": "clave_permanente", "steps": []}
        try:
            r = self.start_login()
            result["steps"].append(f"Inicio login -> {r.status_code} {r.url}")
            # We need to land on a Cl@ve page. Follow until we see a form.
            if "clave.gob.es" not in r.url and "accede.comunidad.madrid" not in r.url:
                result["message"] = "No se llegó a la pasarela Cl@ve/Accede. URL final: " + r.url
                result["final_url"] = r.url
                return result
            # Try to find a login form
            form = self._extract_form(r.text, r.url)
            if not form:
                result["message"] = "No se encontró formulario de login en la pasarela. Usa --modo navegador."
                result["final_url"] = r.url
                return result
            # Fill common field names
            data = dict(form.get("inputs", {}))
            for k in list(data.keys()):
                lk = k.lower()
                if lk in ("username", "user", "dni", "nif", "nie", "documento", "id", "login", "name"):
                    data[k] = username
                if lk in ("password", "pass", "pin", "clave", "secret"):
                    data[k] = password
            # also try common names
            for candidate in ("username", "NIF", "nif", "dni"):
                if candidate not in data:
                    data.setdefault(candidate, username)
            for candidate in ("password", "clave"):
                if candidate not in data:
                    data.setdefault(candidate, password)
            action = form.get("action") or r.url
            method = (form.get("method") or "post").lower()
            result["steps"].append(f"Enviando formulario a {action} ({method})")
            if method == "post":
                r2 = self.post(action, data=data)
            else:
                r2 = self.get(action, params=data)
            result["steps"].append(f"Respuesta -> {r2.status_code} {r2.url}")
            if self._looks_logged_in(r2.text, r2.url):
                result["ok"] = True
                result["message"] = "Sesión iniciada (detección heurística)."
            else:
                result["message"] = "No se pudo confirmar login automático. Puede requerir 2FA/OTP o flujo navegador."
                result["final_url"] = r2.url
        except Exception as ex:
            result["error"] = str(ex)
        return result

    def login_with_clave_pin(self, username: str, pin: str) -> Dict[str, Any]:
        """Cl@ve PIN requires the Cl@ve PIN app to generate a PIN. 
        This is inherently interactive/2FA; we guide the user and support browser mode."""
        return {
            "ok": False,
            "method": "clave_pin",
            "message": (
                "Cl@ve PIN es un sistema de un solo uso generado desde la app Cl@ve PIN. "
                "No es automatizable de forma segura solo con usuario/contraseña. "
                "Usa --modo navegador para completar el flujo en el navegador, "
                "o usa --metodo permanente si dispones de Cl@ve Permanente."
            ),
            "steps": [
                "1. Abre la app Cl@ve PIN en tu móvil.",
                "2. Obtén el PIN de un solo uso.",
                "3. Ejecuta este script con --modo navegador --metodo pin para introducirlo en la pasarela."
            ]
        }

    def _extract_form(self, html: str, base_url: str) -> Optional[Dict[str, Any]]:
        # find first form with a password-like or dni-like input
        forms = re.findall(r'<form([^>]*)>(.*?)</form>', html, re.S | re.I)
        for attrs, body in forms:
            action_m = re.search(r'action=["\']([^"\']*)["\']', attrs, re.I)
            method_m = re.search(r'method=["\']([^"\']*)["\']', attrs, re.I)
            action = urljoin(base_url, action_m.group(1)) if action_m else base_url
            method = method_m.group(1) if method_m else "post"
            inputs = {}
            for inp in re.finditer(r'<input([^>]*)>', body, re.I):
                a = inp.group(1)
                nm = re.search(r'name=["\']([^"\']+)["\']', a, re.I)
                if not nm:
                    continue
                val_m = re.search(r'value=["\']([^"\']*)["\']', a, re.I)
                inputs[nm.group(1)] = val_m.group(1) if val_m else ""
            if inputs:
                return {"action": action, "method": method, "inputs": inputs}
        return None

    def _looks_logged_in(self, html: str, url: str) -> bool:
        indicators = ["cerrar sesi", "sign out", "mi perfil", "mis cursos", "mi area", "logout"]
        low = (html or "").lower()
        if "vialaboris.comunidad.madrid" in url.lower():
            if any(x in low for x in indicators):
                return True
        return False

    # ---------- Enrollment (best-effort) ----------

    def enroll_course(self, course_code: str, dry_run: bool = False) -> Dict[str, Any]:
        """Attempt to enroll in a course. 
        Requires an authenticated session. Since Vialaboris is a Power Pages portal,
        the actual enrollment is performed via portal web API/forms; this method
        attempts to locate the course and trigger the enrollment action.
        """
        result = {"ok": False, "course": course_code, "steps": []}
        # Load formation page and look for course reference
        r = self.get(FORMACION_URL)
        result["steps"].append(f"Cargada página de formación: {r.status_code}")
        if not self._looks_logged_in(r.text, r.url):
            result["message"] = (
                "No hay sesión autenticada detectada. Inicia sesión primero con --metodo cert/pin/permanente. "
                "Para inscripción real, se recomienda --modo navegador."
            )
            return result
        # Try to find a course link/code
        html = r.text
        # search for the code in page
        if course_code.lower() in html.lower():
            result["steps"].append("Código/nombre encontrado en la página de formación.")
        else:
            result["steps"].append("No se encontró el código en la página pública (puede requerir búsqueda autenticada).")
        # Power Pages enrollment typically posts to /_services/ or an entity form endpoint.
        # Without a specific course entity ID we cannot safely POST blindly.
        result["message"] = (
            "La inscripción automática directa requiere el ID interno de la acción formativa en el portal. "
            "Opciones: 1) Usa --modo navegador para seleccionar e inscribirte manualmente con sesión abierta. "
            "2) Indica la URL directa del curso con --curso-url. "
            "3) Usa la API de Power Pages si conoces el entity ID (ver docs)."
        )
        if dry_run:
            result["ok"] = True
            result["message"] = "[DRY-RUN] " + result["message"]
        return result

    def enroll_by_url(self, course_url: str, dry_run: bool = False) -> Dict[str, Any]:
        result = {"ok": False, "course_url": course_url, "steps": []}
        r = self.get(course_url)
        result["steps"].append(f"Curso cargado: {r.status_code} {r.url}")
        if dry_run:
            result["ok"] = True
            result["message"] = "[DRY-RUN] Página del curso accesible. Revisa e inscribe desde el navegador."
            return result
        # Look for an enrollment form/button action
        forms = re.findall(r'<form([^>]*)>(.*?)</form>', r.text, re.S | re.I)
        enroll_forms = []
        for attrs, body in forms:
            if re.search(r'inscri|solicit|enroll', attrs + body, re.I):
                enroll_forms.append(self._extract_form(f"<form{attrs}>{body}</form>", course_url))
        if not enroll_forms:
            result["message"] = (
                "No se encontró un formulario de inscripción automático en la página. "
                "Abre la URL en el navegador con la sesión iniciada para completar la inscripción."
            )
            return result
        # Submit the first plausible form (best effort)
        form = enroll_forms[0]
        if not form:
            result["message"] = "Formulario detectado pero no parseable."
            return result
        action = form.get("action") or course_url
        data = form.get("inputs", {})
        r2 = self.post(action, data=data)
        result["steps"].append(f"POST inscripción -> {r2.status_code} {r2.url}")
        if r2.status_code < 400:
            result["ok"] = True
            result["message"] = "Solicitud enviada (verifica en el portal que la inscripción quedó registrada)."
        else:
            result["message"] = f"El portal respondió con estado {r2.status_code}."
        return result


# ---------------------- Browser mode (Selenium) ----------------------

def run_browser_mode(method: str, course: Optional[str], course_url: Optional[str],
                     username: Optional[str], p12_path: Optional[str], headless: bool = False) -> int:
    """Open a real browser for flows that require real user interaction (Cl@ve PIN, AutoFirma, etc.)."""
    try:
        from selenium import webdriver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
    except Exception:
        fail("El modo navegador requiere Selenium. Instálalo con: pip install selenium")
        eprint("También necesitas un driver (chromedriver/geckodriver) o Selenium 4.6+ con Selenium Manager.")
        return 2

    info("Abriendo navegador para autenticación interactiva...")
    driver = None
    try:
        # Try Chrome/Chromium first, then Firefox
        try:
            opts = webdriver.ChromeOptions()
            if headless:
                opts.add_argument("--headless=new")
            opts.add_argument("--start-maximized")
            driver = webdriver.Chrome(options=opts)
        except Exception:
            opts = webdriver.FirefoxOptions()
            if headless:
                opts.add_argument("-headless")
            driver = webdriver.Firefox(options=opts)

        driver.get(LOGIN_URL)
        info("Se ha abierto la pasarela de acceso.")
        if method == "pin":
            info("Selecciona Cl@ve PIN en la pasarela e introduce el PIN de tu app.")
        elif method == "permanente":
            info("Selecciona Cl@ve Permanente e introduce tus credenciales.")
            if username:
                info(f"Usuario sugerido: {username}")
        elif method == "cert":
            info("Selecciona acceso con certificado digital y elige tu certificado en el diálogo del navegador/sistema.")
            if p12_path:
                warn("Nota: para usar un P12 en navegador, impórtalo antes en el almacén del navegador/SO.")

        print()
        print("Completa el login en el navegador. Cuando hayas iniciado sesión, pulsa ENTER aquí...")
        try:
            input()
        except EOFError:
            pass

        # Navigate to formation
        if course_url:
            driver.get(course_url)
        else:
            driver.get(FORMACION_URL)
        if course:
            info(f"Busca el curso: {course}")
            # Try to use the search box if present
            try:
                search = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='search'], input[name*='search'], input[placeholder*='Buscar']"))
                )
                search.clear()
                search.send_keys(course)
                info("Se ha rellenado el buscador. Revisa los resultados y completa la inscripción manualmente.")
            except Exception:
                info("No se pudo rellenar el buscador automáticamente. Busca el curso manualmente.")

        print("Cuando termines la inscripción, pulsa ENTER para cerrar el navegador...")
        try:
            input()
        except EOFError:
            time.sleep(2)
        ok("Flujo navegador finalizado.")
        return 0
    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass

# ---------------------- CLI ----------------------

def cmd_list(args: argparse.Namespace) -> int:
    client = VialaborisClient(timeout=args.timeout, verbose=args.verbose)
    try:
        courses = client.search_courses(query=args.filtro, family=args.familia)
        if args.json:
            print(json.dumps(courses, ensure_ascii=False, indent=2))
            return 0
        if not courses:
            warn("No se pudieron extraer cursos automáticamente del portal.")
            print("Puedes abrir el buscador directamente en:")
            print(f"  {FORMACION_URL}")
            print()
            print("Sugerencia: usa --modo navegador --metodo permanente --curso \"NOMBRE\" para búsqueda guiada.")
            return 0
        print(f"Se encontraron {len(courses)} resultados (extracción best-effort):")
        for i, c in enumerate(courses, 1):
            name = c.get("name") or c.get("title") or c.get("cr962_name") or "(sin nombre)"
            url = c.get("url") or ""
            extra = c.get("codigo") or c.get("id") or ""
            line = f"{i:3}. {name}"
            if extra:
                line += f"  [{extra}]"
            if url:
                line += f"\n     {url}"
            print(line)
        return 0
    finally:
        client.close()


def cmd_certificados(args: argparse.Namespace) -> int:
    certs = detect_all_certificates()
    if args.json:
        print(json.dumps([c.to_dict() for c in certs], ensure_ascii=False, indent=2))
        return 0
    if not certs:
        warn("No se detectaron certificados.")
        print("Ubicaciones comprobadas: ~/.config/vialaboris, ~/Descargas, ~/Documents, almacenes NSS/Windows/macOS.")
        print("Puedes indicar uno manualmente con --cert-p12 /ruta/al/certificado.p12")
        return 0
    print(f"Certificados detectados: {len(certs)}")
    print()
    for i, c in enumerate(certs, 1):
        flag = " [CON CLAVE PRIVADA]" if c.has_private_key else ""
        print(f"{i:2}. {c.name}{flag}")
        print(f"    Origen: {c.source}   Store: {c.store or '-'}")
        if c.subject:
            print(f"    Subject: {c.subject}")
        if c.issuer:
            print(f"    Emisor:  {c.issuer}")
        if c.not_after:
            print(f"    Caduca:  {c.not_after}")
        if c.path:
            print(f"    Ruta:    {c.path}")
        print()
    usable = [c for c in certs if c.usable_for_auth]
    if usable:
        ok(f"{len(usable)} certificado(s) potencialmente usables para autenticación.")
    else:
        warn("No se detectaron certificados con clave privada utilizable automáticamente.")
        print("Si tienes un .p12/.pfx, indícalo con --cert-p12.")
    return 0


def cmd_info(_: argparse.Namespace) -> int:
    print("Vialaboris Madrid - Script de solicitud de cursos")
    print(f"Portal: {BASE_URL}")
    print(f"Formación: {FORMACION_URL}")
    print(f"Sistema: {platform.system()} {platform.release()} ({platform.machine()})")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Config: {CONFIG_FILE}")
    print()
    print("Métodos de autenticación soportados:")
    print("  - cert       : Certificado digital (P12/PFX o almacén del sistema/navegador)")
    print("  - pin        : Cl@ve PIN (requiere modo navegador; PIN de un solo uso desde app)")
    print("  - permanente : Cl@ve Permanente (usuario + contraseña; 2FA puede requerir navegador)")
    print()
    print("Notas importantes:")
    print("  - El portal Vialaboris usa Power Pages + Accede/Cl@ve. Algunos flujos (PIN/2FA)")
    print("    requieren interacción humana. El modo --modo navegador es el más robusto.")
    print("  - Para certificado en fichero, se recomienda .p12/.pfx con clave privada.")
    print("  - Nunca compartas tu certificado ni tu contraseña. El script no los envía a terceros.")
    return 0


def prompt_secret(prompt: str) -> str:
    try:
        return getpass.getpass(prompt)
    except Exception:
        return input(prompt)


def resolve_cert_arg(args: argparse.Namespace) -> Optional[CertificateInfo]:
    # explicit file
    if getattr(args, "cert_p12", None):
        p = Path(args.cert_p12).expanduser()
        if not p.exists():
            fail(f"No existe el fichero: {p}")
            return None
        return _inspect_cert_file(p)
    if getattr(args, "cert_pem", None):
        p = Path(args.cert_pem).expanduser()
        if not p.exists():
            fail(f"No existe el fichero: {p}")
            return None
        return CertificateInfo(source="file", name=p.name, path=str(p), usable_for_auth=True)
    # auto-detect
    certs = detect_all_certificates()
    usable = [c for c in certs if c.usable_for_auth]
    if not usable:
        return None
    if len(usable) == 1:
        info(f"Usando certificado detectado: {usable[0].name}")
        return usable[0]
    # interactive selection
    print("Se han detectado varios certificados. Elige uno:")
    for i, c in enumerate(usable, 1):
        print(f"  {i}. {c.name} ({c.source}) {c.path or c.store}")
    try:
        sel = input("Número (Enter para cancelar): ").strip()
    except EOFError:
        return None
    if not sel:
        return None
    try:
        idx = int(sel) - 1
        if 0 <= idx < len(usable):
            return usable[idx]
    except Exception:
        pass
    fail("Selección no válida.")
    return None


def cmd_solicitar(args: argparse.Namespace) -> int:
    method = args.metodo.lower()
    if method not in ("cert", "pin", "permanente"):
        fail("Método no válido. Usa: cert, pin o permanente")
        return 2

    # Browser mode is the safest for real portal flows
    if args.modo == "navegador":
        username = args.usuario
        return run_browser_mode(method, args.curso, args.curso_url, username, args.cert_p12, headless=args.headless)

    client = VialaborisClient(timeout=args.timeout, verbose=args.verbose)
    try:
        if method == "cert":
            cert = resolve_cert_arg(args)
            if not cert:
                fail("No se encontró certificado usable. Usa --cert-p12 o importa uno en el sistema.")
                return 2
            password = args.cert_password
            if cert.path.lower().endswith((".p12", ".pfx")) and password is None:
                password = prompt_secret("Contraseña del certificado (.p12/.pfx): ")
            if cert.path.lower().endswith((".p12", ".pfx")):
                res = client.login_with_certificate(p12_path=cert.path, p12_password=password)
            else:
                res = client.login_with_certificate(cert_path=cert.path, key_path=args.cert_key)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            if not res.get("ok"):
                warn("Si el login por certificado no se confirma automáticamente, usa --modo navegador.")
                # still attempt enrollment if user insists? no.
                if not args.force:
                    return 1
        elif method == "permanente":
            username = args.usuario or input("Usuario/DNI/NIE: ").strip()
            password = args.clave or prompt_secret("Contraseña Cl@ve Permanente: ")
            res = client.login_with_clave_permanente(username, password)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            if not res.get("ok"):
                warn("Si falla el login automático, usa --modo navegador (recomendado para Cl@ve).")
                if not args.force:
                    return 1
        elif method == "pin":
            # PIN cannot be automated safely; guide or switch to browser
            res = client.login_with_clave_pin(args.usuario or "", "")
            print(json.dumps(res, ensure_ascii=False, indent=2))
            warn("Usa: python vialaboris.py solicitar --metodo pin --modo navegador --curso \"...\"")
            return 1

        # Enrollment
        if args.curso_url:
            enr = client.enroll_by_url(args.curso_url, dry_run=args.dry_run)
        elif args.curso:
            enr = client.enroll_course(args.curso, dry_run=args.dry_run)
        else:
            info("Sesión/login procesado. No se indicó --curso ni --curso-url.")
            return 0
        print(json.dumps(enr, ensure_ascii=False, indent=2))
        return 0 if enr.get("ok") else 1
    finally:
        client.close()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="vialaboris.py",
        description="Solicita cursos de Vialaboris (Comunidad de Madrid) por certificado, Cl@ve PIN o Cl@ve Permanente."
    )
    p.add_argument("--verbose", action="store_true", help="Mostrar información de depuración")
    p.add_argument("--timeout", type=int, default=30, help="Timeout HTTP en segundos (default: 30)")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="Mostrar información del entorno y del script")
    p_info.set_defaults(func=cmd_info)

    p_cert = sub.add_parser("certificados", help="Detectar certificados digitales instalados")
    p_cert.add_argument("--json", action="store_true", help="Salida en JSON")
    p_cert.set_defaults(func=cmd_certificados)

    p_list = sub.add_parser("listar", help="Listar/buscar cursos (best-effort)")
    p_list.add_argument("--filtro", help="Texto a buscar")
    p_list.add_argument("--familia", help="Familia profesional")
    p_list.add_argument("--json", action="store_true", help="Salida en JSON")
    p_list.set_defaults(func=cmd_list)

    p_sol = sub.add_parser("solicitar", help="Iniciar login y solicitar inscripción")
    p_sol.add_argument("--metodo", required=True, choices=["cert", "pin", "permanente"], help="Método de autenticación")
    p_sol.add_argument("--modo", choices=["http", "navegador"], default="navegador",
                       help="Modo de ejecución. 'navegador' es el más robusto (default). 'http' es best-effort.")
    p_sol.add_argument("--curso", help="Nombre o código del curso a buscar")
    p_sol.add_argument("--curso-url", help="URL directa del curso en Vialaboris")
    p_sol.add_argument("--usuario", help="Usuario/DNI/NIE (para Cl@ve)")
    p_sol.add_argument("--clave", help="Contraseña Cl@ve Permanente (si se omite, se pedirá)")
    p_sol.add_argument("--cert-p12", help="Ruta a certificado .p12/.pfx")
    p_sol.add_argument("--cert-password", help="Contraseña del .p12/.pfx (si se omite, se pedirá)")
    p_sol.add_argument("--cert-pem", help="Ruta a certificado PEM")
    p_sol.add_argument("--cert-key", help="Ruta a clave PEM")
    p_sol.add_argument("--dry-run", action="store_true", help="No enviar la inscripción, solo simular")
    p_sol.add_argument("--force", action="store_true", help="Continuar aunque el login no se confirme")
    p_sol.add_argument("--headless", action="store_true", help="Navegador headless (solo modo navegador)")
    p_sol.set_defaults(func=cmd_solicitar)

    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
