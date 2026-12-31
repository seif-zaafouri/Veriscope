@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3.12 -m venv .venv || goto fail
)
if not exist .venv\veriscope-ready (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
  echo ok>.venv\veriscope-ready
)
if not exist papers mkdir papers
if not exist papers\2102.09844.pdf (
  choice /m "Download both QM9 papers for the optional comparison"
  if not errorlevel 2 .venv\Scripts\python.exe -m experiments.tables.demo
)
if exist models\sentence-transformers set "VERISCOPE_MODELS=%CD%\models"
echo Open http://127.0.0.1:8000 when the server is ready.
.venv\Scripts\python.exe -m uvicorn veriscope.api.app:app --host 127.0.0.1 --port 8000
:fail
pause
