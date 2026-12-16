#!/usr/bin/env bash
set -euo pipefail

# Configura remotos y variables necesarias para mirror bidireccional.
# Requisitos: gh, glab, git. Tokens con permisos repo (GitHub) y api/write_repository (GitLab).
#
# Uso:
#   GITHUB_REPO="BENDER35/vialaboris-madrid" \
#   GITLAB_REPO="BENDER_5000/vialaboris-madrid" \
#   GITLAB_TOKEN="..." GITHUB_TOKEN="..." \
#   ./scripts/setup_mirrors.sh

GITHUB_REPO="${GITHUB_REPO:-BENDER35/vialaboris-madrid}"
GITLAB_REPO="${GITLAB_REPO:-BENDER_5000/vialaboris-madrid}"

echo "== Configurando remotos locales =="
git remote remove origin 2>/dev/null || true
git remote remove github 2>/dev/null || true
git remote remove gitlab 2>/dev/null || true

git remote add origin "https://github.com/${GITHUB_REPO}.git"
git remote add gitlab "https://gitlab.com/${GITLAB_REPO}.git"
git remote -v

echo "== Configurando secrets en GitHub (para push a GitLab) =="
if [[ -n "${GITLAB_TOKEN:-}" ]]; then
  gh secret set GITLAB_MIRROR_TOKEN --repo "$GITHUB_REPO" --body "$GITLAB_TOKEN"
  gh secret set GITLAB_MIRROR_REPO --repo "$GITHUB_REPO" --body "$GITLAB_REPO.git"
  echo "GitHub secrets configurados."
else
  echo "GITLAB_TOKEN no proporcionado; omito secrets de GitHub."
fi

echo "== Configurando variables en GitLab (para push a GitHub) =="
if [[ -n "${GITHUB_TOKEN:-}" ]]; then
  glab variable set GITHUB_MIRROR_TOKEN --project "$GITLAB_REPO" --value "$GITHUB_TOKEN" --masked --protected=false || true
  glab variable set GITHUB_MIRROR_REPO --project "$GITLAB_REPO" --value "$GITHUB_REPO" --protected=false || true
  echo "GitLab variables configuradas."
else
  echo "GITHUB_TOKEN no proporcionado; omito variables de GitLab."
fi

echo "Listo. El workflow de GitHub empuja a GitLab y el CI de GitLab empuja a GitHub."
