# AutoFlow AI Startup Script
Write-Host "Starting Backend on port 8000..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:/Users/ISF/Downloads/ET/backend'; python app.py"

Write-Host "Starting Frontend dev server on 5173..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'c:/Users/ISF/Downloads/ET/frontend'; npm run dev"

Write-Host "Open http://localhost:5173 - Fixed wide dashboard + 400px chatbot!" -ForegroundColor Yellow

