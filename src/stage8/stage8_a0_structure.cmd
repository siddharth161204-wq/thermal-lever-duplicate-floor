@echo off
rem Stage 8, Part A0: the structure listing of the dataset's archive (a0_structure.py, beside this file).
rem It reads the archive in place, extracts nothing, installs nothing and opens no measured value.
rem It writes structure.json and structure_summary.txt into Downloads\stage8_a0\structure.
setlocal
set "PY=%USERPROFILE%\Downloads\m50_stage5\python\python.exe"
set "ZIP=%USERPROFILE%\Downloads\Full factorial design of experiments dataset for parallel-connected lithium-ion cells imbalanced performance investigation.zip"
set "OUT=%USERPROFILE%\Downloads\stage8_a0\structure"
if not exist "%PY%" (echo Python not found at %PY% & pause & exit /b 1)
if not exist "%ZIP%" (echo Archive not found at %ZIP% & pause & exit /b 1)
"%PY%" -I "%~dp0a0_structure.py" "%ZIP%" "%OUT%"
echo.
echo a0_structure.py ended with exit code %ERRORLEVEL%. Output in %OUT%
pause
