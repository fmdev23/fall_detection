@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "FD_VENV=%LOCALAPPDATA%\FallDetection\V2\venv"
if not exist "%FD_VENV%\Scripts\python.exe" set "FD_VENV=%~dp0venv"
set "FD_PYTHON=%FD_VENV%\Scripts\python.exe"
set "FD_PYTHONW=%FD_VENV%\Scripts\pythonw.exe"
if not exist "%FD_PYTHON%" (
    echo Chua co moi truong Python. Xem muc Cai dat trong README.md.
    if "%~1"=="" pause
    popd
    exit /b 1
)
"%FD_PYTHON%" -I -B -X utf8 -c "import tkinter; from importlib.util import find_spec; raise SystemExit(any(find_spec(name) is None for name in ('torch', 'torchvision', 'ultralytics', 'cv2', 'serial', 'numpy', 'PIL')))"
if errorlevel 1 (
    echo Moi truong thieu Tkinter hoac thu vien. Xem muc Cai dat trong README.md.
    if "%~1"=="" pause
    popd
    exit /b 1
)
set "YOLO_CONFIG_DIR=%FD_VENV%"
set "YOLO_OFFLINE=true"
set "YOLO_AUTOINSTALL=false"
if "%~1"=="" (
    if not exist "%FD_PYTHONW%" (
        echo Thieu pythonw.exe. Xem muc Cai dat trong README.md.
        pause
        popd
        exit /b 1
    )
    start "" "%FD_PYTHONW%" -B -s -X utf8 "%~dp0python_app\gui.py"
) else (
    "%FD_PYTHON%" -B -s -X utf8 "%~dp0python_app\gui.py" %*
)
set "APP_EXIT=%ERRORLEVEL%"
popd
exit /b %APP_EXIT%
