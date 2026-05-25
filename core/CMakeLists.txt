cmake_minimum_required(VERSION 3.15)
project(SmartLogisticsCore CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Source files
set(SOURCES
    src/main.cpp
    src/Packager.cpp
    src/Router.cpp
)

# Header include paths
include_directories(include)

# Executable target
add_executable(SmartLogisticsCore ${SOURCES})

# Set binary output path to a bin folder at the root project level
set_target_properties(SmartLogisticsCore PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/../bin"
)
