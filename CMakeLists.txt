# == DO NOT EDIT THE FOLLOWING LINES for the Raspberry Pi Pico VS Code Extension to work ==
if(WIN32)
    set(USERHOME $ENV{USERPROFILE})
else()
    set(USERHOME $ENV{HOME})
endif()
set(sdkVersion 2.1.1)
set(toolchainVersion 14_2_Rel1)
set(picotoolVersion 2.1.1)
set(picoVscode ${USERHOME}/.pico-sdk/cmake/pico-vscode.cmake)
if (EXISTS ${picoVscode})
    include(${picoVscode})
endif()
# ====================================================================================

# Board configuration - change to "pico" for original Pico (RP2040)
set(PICO_BOARD pico2 CACHE STRING "Board type")

cmake_minimum_required(VERSION 3.13)

include(pico_sdk_import.cmake)

project(boost_converter C CXX ASM)

set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)

pico_sdk_init()

# ============================================================================
# Select which firmware to build by uncommenting ONE of the following sections
# ============================================================================

# Option 1: PID Voltage Control (recommended)
add_executable(boost_converter main.c)

# Option 2: Bang-Bang (Hysteretic) Control
# add_executable(boost_converter mainbangbang.c)

# Option 3: Manual Potentiometer Control
# add_executable(boost_converter mainpot.c)

# Option 4: CV/CC (Constant Voltage / Constant Current)
# add_executable(boost_converter mainpidcvcc.c)

# ============================================================================

target_link_libraries(boost_converter
    pico_stdlib
    hardware_adc
    hardware_pwm
)

# Enable USB serial output for debugging
pico_enable_stdio_usb(boost_converter 1)
pico_enable_stdio_uart(boost_converter 0)

pico_add_extra_outputs(boost_converter)
