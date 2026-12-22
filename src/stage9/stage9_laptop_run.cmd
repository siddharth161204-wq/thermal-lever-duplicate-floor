@echo off
rem Stage 9: the laptop step that opens the cells' temperatures and currents by window (predictions_stage9.md, pushed
rem before this step). DRAFT: the independent recomputation's laptop part is added to this file before the freeze.
rem Stage 8's reader checks the archive's size and SHA-256 and every entry it reads against manifest_files.csv, and
rem stops with a line starting STOP and exit code 3 before anything is written if one differs. It reads straight from
rem the zip, extracts nothing, installs nothing, and writes derived numbers only.
rem It writes into Downloads\stage9_run\main. One process, one thread.
setlocal
set "PY=%USERPROFILE%\Downloads\m50_stage5\python\python.exe"
set "ZIP=%USERPROFILE%\Downloads\Full factorial design of experiments dataset for parallel-connected lithium-ion cells imbalanced performance investigation.zip"
set "OUT=%USERPROFILE%\Downloads\stage9_run"
set OMP_NUM_THREADS=1
set OPENBLAS_NUM_THREADS=1
set MKL_NUM_THREADS=1
if not exist "%PY%" (echo Python not found at %PY% & pause & exit /b 1)
if not exist "%ZIP%" (echo Archive not found at %ZIP% & pause & exit /b 1)
for %%F in (s9_laptop.py s9_windows.py s8_read.py s8_test.py a0_structure.py a0_cellnames.py a0_read.py a0_processed.py manifest_files.csv table5_test_matrix.csv calibration.csv) do if not exist "%~dp0%%F" (echo %%F is not beside this file & pause & exit /b 1)
if exist "%OUT%" (echo %OUT% exists already; move it aside first & pause & exit /b 1)
mkdir "%OUT%"
"%PY%" -I "%~dp0s9_laptop.py" --archive "%ZIP%" --manifest "%~dp0manifest_files.csv" --table5 "%~dp0table5_test_matrix.csv" --calibration "%~dp0calibration.csv" --out "%OUT%\main" > "%OUT%\main.log" 2>&1
set "E1=%ERRORLEVEL%"
echo.
echo s9_laptop.py ended with exit code %E1%. Output and log in %OUT%
pause
