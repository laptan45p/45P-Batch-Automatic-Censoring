@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Run run.bat once, then close Veil before setup.
  pause
  exit /b 1
)
echo Close Veil before continuing. This installs dependencies in its .venv.
choice /C 12 /N /M "1 NVIDIA CUDA 12.8   2 CPU : "
if errorlevel 3 goto fail
if errorlevel 2 goto cpu
set "DEVICE=cuda"
set "BUILD=cu128"
goto select
:cpu
set "DEVICE=cpu"
set "BUILD=cpu"
:select
choice /C 1234 /N /M "1 Tiny   2 Small   3 Base+   4 Large : "
set "SIZE=%errorlevel%"
if %SIZE% GTR 4 goto fail
if %SIZE% LSS 1 goto fail
set SAM2_BUILD_CUDA=0
"%PY%" -c "import torch, torchvision, sys; sys.exit(0 if tuple(map(int,torch.__version__.split('+')[0].split('.')[:3])) >= (2,5,1) and ('%DEVICE%'=='cpu' or torch.cuda.is_available()) else 1)" >nul 2>&1
if not errorlevel 1 goto sam
"%PY%" -m pip install torch==2.7.1+%BUILD% torchvision==0.22.1+%BUILD% --extra-index-url https://download.pytorch.org/whl/%BUILD%
if errorlevel 1 goto fail
:sam
"%PY%" -m pip install "setuptools>=61,<81" wheel
if errorlevel 1 goto fail
"%PY%" -m pip install --no-build-isolation sam2==1.1.0
if errorlevel 1 goto fail
"%PY%" veil_sam2.py %SIZE% %DEVICE%
if errorlevel 1 goto fail
echo Restart run.bat and select SAM 2.1 with the installed model.
pause
exit /b 0
:fail
echo Setup failed. Check the error above. Use Python 3.10-3.13 and an up-to-date NVIDIA driver for CUDA.
pause
exit /b 1
