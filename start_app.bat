@echo off
echo ========================================================
echo       Khoi dong Aetherius Agent (Local Development)
echo ========================================================
echo.
echo Luu y: Dam bao MongoDB, RabbitMQ, Redis da duoc chay trong Docker!
echo.

echo [1/3] Dang khoi dong FastAPI Backend (Port 8000)...
start "Aetherius Backend" cmd /k "cd backend && .venv\Scripts\activate && uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload"

timeout /t 2 /nobreak > nul

echo [2/3] Dang khoi dong AI Worker...
start "Aetherius AI Worker" cmd /k "cd ai-service && .venv\Scripts\activate && python -m src.worker"

timeout /t 2 /nobreak > nul

echo [3/3] Dang khoi dong Frontend UI (Port 5173)...
start "Aetherius Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo ========================================================
echo Tat ca cac dich vu da duoc mo trong cac cua so rieng biet!
echo.
echo - Frontend: http://localhost:5173
echo - Backend:  http://localhost:8000
echo.
echo Ban co the tat cac cua so cmd vua mo de dung dich vu.
echo ========================================================
pause
