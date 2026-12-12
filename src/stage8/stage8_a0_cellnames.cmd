@echo off
rem Stage 8, Part A0: the cells' names of each processed module file (a0_cellnames.py, with a0_structure.py beside it).
rem It reads the archive in place, extracts nothing, installs nothing and opens no measured value.
rem It writes cells_name.csv and cells_name.json into Downloads\stage8_a0\cells_name.
setlocal
set "PY=%USERPROFILE%\Downloads\m50_stage5\python\python.exe"
set "ZIP=%USERPROFILE%\Downloads\Full factorial design of experiments dataset for parallel-connected lithium-ion cells imbalanced performance investigation.zip"
set "OUT=%USERPROFILE%\Downloads\stage8_a0\cells_name"
if not exist "%PY%" (echo Python not found at %PY% & pause & exit /b 1)
if not exist "%ZIP%" (echo Archive not found at %ZIP% & pause & exit /b 1)
if not exist "%~dp0a0_structure.py" (echo a0_structure.py is not beside this file & pause & exit /b 1)
"%PY%" -I "%~dp0a0_cellnames.py" "%ZIP%" "%OUT%"
echo.
echo a0_cellnames.py ended with exit code %ERRORLEVEL%. Output in %OUT%
pause
