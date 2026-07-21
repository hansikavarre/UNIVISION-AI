@echo off
REM ============================================================
REM  UNIVISION AI - Demo Startup Script
REM  Double-click this file to launch all 5 port-forwards
REM  in separate windows automatically.
REM
REM  After running this, manually start in their own windows:
REM    1. python agent.py
REM    2. python load-test.py  (only when you want to trigger load live)
REM ============================================================

echo Starting Docker Desktop check...
echo Make sure Docker Desktop is already open and Engine is Running
echo before continuing.
pause

echo.
echo Starting Minikube...
start "Minikube Start" cmd /k "minikube start --driver=docker"

echo Waiting 15 seconds for Minikube to finish starting...
timeout /t 15 /nobreak

echo.
echo Launching port-forward terminals...

start "Student Service (5000)" cmd /k "kubectl port-forward svc/student-service 5000:5000"
timeout /t 2 /nobreak

start "Canteen Service (5001)" cmd /k "kubectl port-forward svc/canteen-service 5001:5001"
timeout /t 2 /nobreak

start "Notification Service (5002)" cmd /k "kubectl port-forward svc/notification-service 5002:5002"
timeout /t 2 /nobreak

start "Prometheus (9090)" cmd /k "kubectl port-forward svc/prometheus-kube-prometheus-prometheus 9090:9090"
timeout /t 2 /nobreak

start "Grafana (3000)" cmd /k "kubectl port-forward svc/prometheus-grafana 3000:80"
timeout /t 2 /nobreak

echo.
echo ============================================================
echo All 5 port-forwards launched in separate windows.
echo.
echo NEXT STEPS (do these manually in NEW windows):
echo   1. Set Twilio env vars, then run: python agent.py
echo   2. When ready to show live traffic, run: python load-test.py
echo ============================================================
pause