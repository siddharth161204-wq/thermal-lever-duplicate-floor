@echo off
rem Stage 8, Part A0: the Hall sensors' calibration files and the ambient thermocouple's course within the steps
rem (a0_calibration.py and a0_ambient.py, with a0_structure.py, a0_cellnames.py, a0_read.py and a0_processed.py beside
rem them). It extracts nothing and installs nothing. a0_calibration.py reads the eight calibration files in the archive
rem and no other entry. a0_ambient.py does not open the archive: it reads the series the columns pass left in
rem Downloads\stage8_a0\columns\processed\series, and of them the test time, the step and cycle indices and the ambient
rem thermocouple. No cell temperature and no cell current of a module test is opened.
rem It writes into Downloads\stage8_a0: calibration\ and ambient\.
setlocal
set "PY=%USERPROFILE%\Downloads\m50_stage5\python\python.exe"
set "ZIP=%USERPROFILE%\Downloads\Full factorial design of experiments dataset for parallel-connected lithium-ion cells imbalanced performance investigation.zip"
set "OUT=%USERPROFILE%\Downloads\stage8_a0"
if not exist "%PY%" (echo Python not found at %PY% & pause & exit /b 1)
if not exist "%ZIP%" (echo Archive not found at %ZIP% & pause & exit /b 1)
if not exist "%OUT%\columns\processed\series" (echo The series of the columns pass are not in %OUT%\columns\processed\series & pause & exit /b 1)
for %%F in (a0_structure.py a0_cellnames.py a0_read.py a0_processed.py a0_calibration.py a0_ambient.py) do if not exist "%~dp0%%F" (echo %%F is not beside this file & pause & exit /b 1)
"%PY%" -I "%~dp0a0_calibration.py" "%ZIP%" "%OUT%\calibration"
set "E1=%ERRORLEVEL%"
"%PY%" -I "%~dp0a0_ambient.py" "%OUT%\columns\processed\series" "%OUT%\ambient"
set "E2=%ERRORLEVEL%"
echo.
echo a0_calibration.py ended with exit code %E1%, a0_ambient.py with %E2%. Output in %OUT%\calibration and %OUT%\ambient
pause
