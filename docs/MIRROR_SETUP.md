# Configuración de mirror bidireccional (GitHub <-> GitLab)

Este proyecto incluye dos mecanismos complementarios:

1. **GitHub Actions** (`.github/workflows/mirror-gitlab.yml`): cuando hay push en GitHub, empuja ramas/tags a GitLab.
2. **GitLab CI** (`.gitlab-ci.yml`, job `mirror_to_github`): cuando hay push en GitLab, empuja ramas/tags a GitHub.

Con ambos activos, el mirror es bidireccional.

## Requisitos

- Repositorio en GitHub: `BENDER35/vialaboris-madrid` (o el que uses)
- Repositorio en GitLab: `BENDER_5000/vialaboris-madrid`
- Token GitLab con permisos `api`, `write_repository`
- Token GitHub con permiso `repo` (y `workflow` si quieres actualizar workflows)

## Secrets / variables

### En GitHub (Settings > Secrets and variables > Actions)

- `GITLAB_MIRROR_TOKEN`: token de GitLab
- `GITLAB_MIRROR_REPO`: `BENDER_5000/vialaboris-madrid.git`

### En GitLab (Settings > CI/CD > Variables)

- `GITHUB_MIRROR_TOKEN`: token de GitHub (masked)
- `GITHUB_MIRROR_REPO`: `BENDER35/vialaboris-madrid`

## Script de ayuda

```bash
GITHUB_REPO="BENDER35/vialaboris-madrid" \
GITLAB_REPO="BENDER_5000/vialaboris-madrid" \
GITLAB_TOKEN="glpat-..." GITHUB_TOKEN="ghp_..." \
./scripts/setup_mirrors.sh
```

## Comprobación

1. Haz un commit y push a GitHub.
2. Verifica en GitLab que llega el commit.
3. Haz un commit en GitLab (o desde un mirror local) y verifica que llega a GitHub.
4. Revisa los logs de Actions / CI.

## Nota sobre bucles

Ambos trabajos usan `git push --prune` de refs heads/tags. Si solo se replican commits existentes, no se genera bucle infinito. Evita que ambos pipelines reescriban historial con amend en paralelo.
