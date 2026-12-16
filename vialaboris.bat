@echo off
setlocal
REM Vialaboris Madrid - Lanzador Windows
REM Uso: vialaboris.bat listar --filtro "ingles"
REM      vialaboris.bat certificados
REM      vialaboris.bat solicitar --metodo permanente --curso "NOMBRE"

set SCRIPT_DIR=%~dp0
where python >nul 2>nul
if %errorlevel%==0 (
  python "%SCRIPT_DIR%vialaboris.py" %*
  exit /b %errorlevel%
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%SCRIPT_DIR%vialaboris.py" %*
  exit /b %errorlevel%
)
echo [ERROR] No se encontro Python. Instala Python 3 desde https://www.python.org/downloads/
exit /b 1
