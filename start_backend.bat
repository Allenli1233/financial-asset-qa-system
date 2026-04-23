@echo off
cd /d "%~dp0backend"
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)
call .venv\Scripts\activate
echo Installing dependencies...
pip install -r requirements.txt --quiet
if not exist ".env" (
    copy .env.example .env
    echo.
    echo !! Please edit backend\.env and set your OPENAI_API_KEY !!
    echo.
    pause
)
echo Starting backend on http://localhost:8000 ...
uvicorn app.main:app --reload --port 8000
