@echo off
cd /d "%~dp0frontend"
if not exist "node_modules" (
    echo Installing Node dependencies...
    npm install
)
echo Starting frontend on http://localhost:3000 ...
npm run dev
