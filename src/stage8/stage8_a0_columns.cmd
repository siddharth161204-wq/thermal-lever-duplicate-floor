@echo off
rem Stage 8, Part A0: the columns Part A0 may open, from each module test (a0_processed.py, a0_read.py, a0_compare.py,
rem with a0_structure.py and a0_cellnames.py beside them). It reads the archive in place, extracts nothing and installs
rem nothing. It opens the test time, the step time, the step and cycle indices, the module voltage and total current
rem and the ambient thermocouple, and no cell temperature and no cell current.
rem It writes into Downloads\stage8_a0\columns: processed\, raw\ and compare.csv.
setlocal
set "PY=%USERPROFILE%\Downloads\m50_stage5\python\python.exe"
set "ZIP=%USERPROFILE%\Downloads\Full factorial design of experiments dataset for parallel-connected lithium-ion cells imbalanced performance investigation.zip"
set "OUT=%USERPROFILE%\Downloads\stage8_a0\columns"
if not exist "%PY%" (echo Python not found at %PY% & pause & exit /b 1)
if not exist "%ZIP%" (echo Archive not found at %ZIP% & pause & exit /b 1)
for %%F in (a0_structure.py a0_cellnames.py a0_read.py a0_processed.py a0_compare.py) do if not exist "%~dp0%%F" (echo %%F is not beside this file & pause & exit /b 1)
"%PY%" -I "%~dp0a0_processed.py" "%ZIP%" "%OUT%\processed"
set "E1=%ERRORLEVEL%"
"%PY%" -I "%~dp0a0_read.py" "%ZIP%" "%OUT%\raw"
set "E2=%ERRORLEVEL%"
set "E3=not run"
if exist "%OUT%\processed\series" if exist "%OUT%\raw\series" (
  "%PY%" -I "%~dp0a0_compare.py" "%OUT%\processed" "%OUT%\raw" "%OUT%\compare.csv"
  call set "E3=%%ERRORLEVEL%%"
)
echo.
echo a0_processed.py ended with exit code %E1%, a0_read.py with %E2%, a0_compare.py with %E3%. Output in %OUT%
pause
