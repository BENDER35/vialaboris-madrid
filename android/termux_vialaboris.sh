#!/data/data/com.termux/files/usr/bin/bash
# Vialaboris Madrid - Lanzador para Termux (Android)
# Instala dependencias básicas y ejecuta el script en modo navegador/HTTP según disponibilidad.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$SCRIPT_DIR"

echo "== Vialaboris Madrid (Termux) =="

if ! command -v python >/dev/null 2>&1; then
  echo "Instalando Python..."
  pkg update -y || true
  pkg install -y python
fi

# openssl útil para certificados p12
if ! command -v openssl >/dev/null 2>&1; then
  echo "Instalando openssl..."
  pkg install -y openssl-tool || pkg install -y openssl || true
fi

# termux-api opcional (para abrir URLs / detectar cosas del sistema)
if ! command -v termux-open-url >/dev/null 2>&1; then
  echo "(Opcional) Puedes instalar Termux:API con: pkg install termux-api"
fi

python -m pip install --upgrade pip >/dev/null 2>&1 || true
python -m pip install -r requirements.txt

echo
if command -v termux-open-url >/dev/null 2>&1; then
  echo "Abriendo portal de formación en el navegador Android..."
  termux-open-url "https://vialaboris.comunidad.madrid/Formacion/" || true
fi

echo
echo "Ejemplos:"
echo "  python vialaboris.py info"
echo "  python vialaboris.py certificados"
echo "  python vialaboris.py listar --filtro ingles"
echo "  python vialaboris.py solicitar --metodo permanente --modo http --usuario 12345678Z"
echo
echo "Nota: En Termux, los flujos Cl@ve PIN/2FA suelen requerir navegador Android."
echo "Este lanzador abre el portal; puedes usar el modo http para intentos controlados"
echo "o completar el login en el navegador y usar --curso-url."

exec python vialaboris.py "$@"
