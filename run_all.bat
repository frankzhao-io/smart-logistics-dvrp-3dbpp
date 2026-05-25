@echo off
rem =====================================================================
rem  SmartLogistics-DVRP-3DBPP One-Click Execution Script (Windows)
rem =====================================================================
echo =====================================================================
echo  [SmartLogistics-DVRP-3DBPP] Starting automated build and run pipeline...
echo =====================================================================

set PAUSE_CMD=pause
if "%1"=="nopause" set PAUSE_CMD=rem

rem 1. Create necessary directories
if not exist "bin" mkdir bin
if not exist "docs" mkdir docs

rem 2. Compile C++ Core
echo.
echo [Step 1/3] Compiling C++ Core Engine...
where cmake >nul 2>nul
if %ERRORLEVEL% equ 0 goto use_cmake

where g++ >nul 2>nul
if %ERRORLEVEL% equ 0 goto use_gpp

echo [ERROR] Neither CMake nor g++ compiler was found in PATH!
echo Please install MinGW-w64 and add g++ to your environment variables.
%PAUSE_CMD%
exit /b 1

:use_cmake
echo -> Found CMake, building via CMake...
if not exist "core\build" mkdir core\build
cd core\build
cmake -G "MinGW Makefiles" ..
cmake --build . --config Release
cd ..\..
goto check_binary

:use_gpp
echo -> CMake not found, but g++ is available. Compiling directly with g++...
g++ -std=c++2a -O3 -Icore/include core/src/main.cpp core/src/Packager.cpp core/src/Router.cpp -o bin\SmartLogisticsCore.exe
goto check_binary

:check_binary
if not exist "bin\SmartLogisticsCore.exe" (
    echo [ERROR] C++ Compilation failed! bin\SmartLogisticsCore.exe not found.
    %PAUSE_CMD%
    exit /b 1
)
echo -> C++ Core built successfully!

rem 3. Run Pytest Suite
echo.
echo [Step 2/3] Running automated integration tests (pytest)...
set PYTHON_EXE=python
if exist ".venv\Scripts\python.exe" (
    echo -> Found virtual environment .venv, using it.
    set PYTHON_EXE=".venv\Scripts\python.exe"
) else (
    echo -> [WARNING] .venv not found, falling back to system default python...
)

set PYTHONPATH=.
%PYTHON_EXE% -m pytest -v tests/
if %ERRORLEVEL% neq 0 (
    echo.
    echo [WARNING] Some tests did not pass. Please check the logs above!
) else (
    echo -> Congratulations! All 13 tests passed successfully - 100%%!
)

rem 4. Run Simulator Demo
echo.
echo [Step 3/3] Running dynamic simulation and visualization demo...
%PYTHON_EXE% run_demo.py
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Demo run failed!
    %PAUSE_CMD%
    exit /b 1
)

echo.
echo =====================================================================
echo  SUCCESS! Pipeline executed successfully!
echo  Generated artifacts:
echo  1. 3D Truck Loading Visual: docs\loading_truck_1.png
echo  2. Interactive detouring map: docs\delivery_map.html (Double-click to open)
echo =====================================================================
%PAUSE_CMD%
