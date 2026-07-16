# Start Smart Learning Platform

Write-Host "Starting Smart Learning Platform..."

# Start backend
Write-Host "Installing backend dependencies..."
Set-Location backend
pip install -r requirements.txt

Write-Host "Starting backend service..."
Start-Process -NoNewWindow -FilePath "uvicorn" -ArgumentList "main:app --host 0.0.0.0 --port 8000"

# Start frontend
Write-Host "Installing frontend dependencies..."
Set-Location ..\frontend
npm install

Write-Host "Starting frontend service..."
Start-Process -NoNewWindow -FilePath "cmd.exe" -ArgumentList "/c npm run dev"

# Show info
Set-Location ..
Write-Host "Smart Learning Platform started!"
Write-Host "Backend: http://localhost:8000"
Write-Host "Frontend: http://localhost:5173 (or other port if 5173 is in use)"