@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3.12 -m venv .venv || goto fail
)
if not exist .venv\retrieval-ready (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
  echo ok>.venv\retrieval-ready
)
if not exist papers mkdir papers
if not exist papers\2102.09844.pdf (
  choice /m "Telecharger les deux articles QM9 pour la demonstration"
  if not errorlevel 2 .venv\Scripts\python.exe -m experiments.tables.demo
)
if exist models\sentence-transformers set "PAPERTRACE_MODELS=%CD%\models"
echo Ouvre http://127.0.0.1:8000 dans ton navigateur quand le serveur est pret.
.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
:fail
pause
