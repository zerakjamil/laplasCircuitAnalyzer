@echo off
setlocal

echo =============================================
echo Building LaplaceCircuit.exe with PyInstaller
echo =============================================

python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller

if not exist "assets\icon.png" (
  echo Missing required icon source: assets\icon.png
  exit /b 1
)

if not exist "assets\icon.ico" (
  echo Generating assets\icon.ico from assets\icon.png...
  python -c "from PIL import Image; img=Image.open(r'assets/icon.png').convert('RGBA'); img.save(r'assets/icon.ico', format='ICO', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])"
  if errorlevel 1 (
    echo Failed to generate assets\icon.ico
    exit /b 1
  )
)

pyinstaller --noconfirm --clean --onefile --windowed --name="LaplaceCircuit" ^
  --icon="assets\icon.ico" ^
  --add-data "assets\icon.png;assets" ^
  --hidden-import=scipy.signal ^
  --hidden-import=scipy.special ^
  --hidden-import=scipy.linalg ^
  --hidden-import=scipy.integrate ^
  --hidden-import=scipy.fft ^
  --hidden-import=matplotlib.backends.backend_qt5agg ^
  --hidden-import=PyQt5.QtCore ^
  --hidden-import=PyQt5.QtGui ^
  --hidden-import=PyQt5.QtWidgets ^
  main.py

if errorlevel 1 (
  echo Build failed.
  exit /b 1
)

echo.
echo Build complete: dist\LaplaceCircuit.exe
echo This executable can run on Windows without Python installed.

endlocal
