#!/usr/bin/env bash
# =====================================================================
#  SmartLogistics-DVRP-3DBPP One-Click Execution Script (Linux/macOS)
# =====================================================================
set -e

echo "====================================================================="
echo " [SmartLogistics-DVRP-3DBPP] Starting automated build and run pipeline..."
echo "====================================================================="

# 1. Create necessary directories
mkdir -p bin docs

# 2. Compile C++ Core
echo ""
echo "[Step 1/3] Compiling C++ Core Engine..."
if command -v cmake >/dev/null 2>&1; then
    echo "-> Found CMake, building via CMake..."
    mkdir -p core/build
    cd core/build
    cmake ../..
    cmake --build . --config Release
    cd ../..
else
    COMPILER=""
    if command -v g++ >/dev/null 2>&1; then
        COMPILER="g++"
    elif command -v clang++ >/dev/null 2>&1; then
        COMPILER="clang++"
    fi

    if [ -n "$COMPILER" ]; then
        echo "-> CMake not found, but $COMPILER is available. Compiling directly..."
        $COMPILER -std=c++20 -O3 -Icore/include core/src/main.cpp core/src/Packager.cpp core/src/Router.cpp -o bin/SmartLogisticsCore
    else
        echo "[ERROR] Neither CMake, g++ nor clang++ was found!"
        echo "Please install a C++ compilation environment."
        exit 1
    fi
fi

if [ ! -f "bin/SmartLogisticsCore" ] && [ -f "bin/SmartLogisticsCore.exe" ]; then
    cp bin/SmartLogisticsCore.exe bin/SmartLogisticsCore
fi

if [ ! -f "bin/SmartLogisticsCore" ]; then
    echo "[ERROR] C++ Compilation failed! bin/SmartLogisticsCore not found."
    exit 1
fi
echo "-> C++ Core built successfully!"

# 3. Resolve Python Executable
PYTHON_EXE="python3"
if [ -f ".venv/bin/python" ]; then
    echo "-> Found virtual environment .venv, using .venv/bin/python..."
    PYTHON_EXE=".venv/bin/python"
elif [ -f ".venv/bin/python3" ]; then
    echo "-> Found virtual environment .venv, using .venv/bin/python3..."
    PYTHON_EXE=".venv/bin/python3"
else
    echo "-> [WARNING] .venv not found, using system default python3..."
fi

# 4. Run Pytest Suite
echo ""
echo "[Step 2/3] Running automated integration tests (pytest)..."
export PYTHONPATH=.
$PYTHON_EXE -m pytest -v tests/ || {
    echo ""
    echo "[WARNING] Some tests did not pass. Please check the logs above!"
}

# 5. Run Simulator Demo
echo ""
echo "[Step 3/3] Running dynamic simulation and visualization demo..."
$PYTHON_EXE run_demo.py

echo ""
echo "====================================================================="
echo " SUCCESS! Pipeline executed successfully!"
echo " Generated artifacts:"
echo " 1. 3D Truck Loading Visual: docs/loading_truck_1.png"
echo " 2. Interactive detouring map: docs/delivery_map.html (Double-click to open)"
echo "====================================================================="
