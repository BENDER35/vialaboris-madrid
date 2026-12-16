#!/data/data/com.termux/files/usr/bin/bash
# Menú interactivo para Termux (Android)

set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$SCRIPT_DIR"

PY=python
command -v python3 >/dev/null 2>&1 && PY=python3

pause(){ echo; read -r -p "Pulsa ENTER para continuar..." _ || true; }

open_url(){
  local url="$1"
  if command -v termux-open-url >/dev/null 2>&1; then
    termux-open-url "$url" >/dev/null 2>&1 || true
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$url" >/dev/null 2>&1 || true
  else
    echo "Abre esta URL manualmente: $url"
  fi
}

while true; do
  clear || true
  echo "======================================="
  echo "  Vialaboris Madrid - Termux (Android) "
  echo "======================================="
  echo "1) Ver info"
  echo "2) Detectar certificados"
  echo "3) Listar/buscar cursos"
  echo "4) Abrir portal de formación"
  echo "5) Abrir login Cl@ve (navegador)"
  echo "6) Solicitar (Cl@ve Permanente, modo http best-effort)"
  echo "7) Solicitar (Certificado P12, modo http best-effort)"
  echo "8) Salir"
  echo
  read -r -p "Elige opción: " opt || exit 0
  case "$opt" in
    1) $PY vialaboris.py info; pause ;;
    2) $PY vialaboris.py certificados; pause ;;
    3) read -r -p "Filtro (ej. ingles): " f || true; $PY vialaboris.py listar --filtro "$f"; pause ;;
    4) open_url "https://vialaboris.comunidad.madrid/Formacion/"; echo "Portal abierto."; pause ;;
    5) open_url "https://vialaboris.comunidad.madrid/Account/Login/ExternalLogin?returnUrl=%2F&provider=https%3A%2F%2Faccede.comunidad.madrid%2Foauth2%2Ftoken%2F"; echo "Login abierto."; pause ;;
    6)
      read -r -p "Usuario/DNI/NIE: " u || true
      read -r -p "Curso (texto) o vacío: " c || true
      read -r -p "URL del curso (opcional): " url || true
      cmd=($PY vialaboris.py solicitar --metodo permanente --modo http --usuario "$u")
      [ -n "$c" ] && cmd+=(--curso "$c")
      [ -n "$url" ] && cmd+=(--curso-url "$url")
      "${cmd[@]}" || true
      pause ;;
    7)
      read -r -p "Ruta al .p12/.pfx: " p12 || true
      read -r -p "Curso (texto) o vacío: " c || true
      read -r -p "URL del curso (opcional): " url || true
      cmd=($PY vialaboris.py solicitar --metodo cert --modo http --cert-p12 "$p12")
      [ -n "$c" ] && cmd+=(--curso "$c")
      [ -n "$url" ] && cmd+=(--curso-url "$url")
      "${cmd[@]}" || true
      pause ;;
    8) exit 0 ;;
    *) echo "Opción no válida"; sleep 1 ;;
  esac
done
