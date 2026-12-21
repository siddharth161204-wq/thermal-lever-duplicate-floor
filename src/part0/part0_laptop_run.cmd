@echo off
rem Brief 39, Part 0 (DECISIONS.md D135): test 32's position 4, post hoc. Reads Y1's and the nineteen P cells' C/20 and
rem pulse files and the processed files of the six NMC tests at 25 C, straight from the zip, each checked against
rem manifest_files.csv; extracts nothing, installs nothing, and writes derived numbers only.
rem Beside this file: p0_laptop.py, s8_read.py, s8_test.py, a0_cellnames.py, a0_processed.py, a0_structure.py,
rem a0_read.py, manifest_files.csv, table5_test_matrix.csv and calibration.csv. It writes into Downloads\part0_run.
setlocal
set "PY=%USERPROFILE%\Downloads\m50_stage5\python\python.exe"
set "ZIP=%USERPROFILE%\Downloads\Full factorial design of experiments dataset for parallel-connected lithium-ion cells imbalanced performance investigation.zip"
set "OUT=%USERPROFILE%\Downloads\part0_run"
set OMP_NUM_THREADS=1
set OPENBLAS_NUM_THREADS=1
set MKL_NUM_THREADS=1
if not exist "%PY%" (echo Python not found at %PY% & exit /b 1)
if not exist "%ZIP%" (echo Archive not found at %ZIP% & exit /b 1)
for %%F in (p0_laptop.py s8_read.py s8_test.py a0_cellnames.py a0_processed.py a0_structure.py a0_read.py manifest_files.csv table5_test_matrix.csv calibration.csv) do if not exist "%~dp0%%F" (echo %%F is not beside this file & exit /b 1)
if exist "%OUT%" (echo %OUT% exists already; move it aside first & exit /b 1)
mkdir "%OUT%"
"%PY%" -I "%~dp0p0_laptop.py" --archive "%ZIP%" --manifest "%~dp0manifest_files.csv" --table5 "%~dp0table5_test_matrix.csv" --calibration "%~dp0calibration.csv" --out "%OUT%" > "%OUT%\part0.log" 2>&1
set "E1=%ERRORLEVEL%"
echo p0_laptop.py ended with exit code %E1%. Output and log in %OUT%
exit /b %E1%
