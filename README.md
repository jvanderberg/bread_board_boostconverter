# Boost Converter Firmware

Firmware for Raspberry Pi Pico to control a breadboard boost converter with various control strategies.

## Firmware Variants

- `main.c`  Proportional-Integral-Derivative voltage control 
- `mainbangbang.c` 'Bang-Bang' Hysteretic control with deadband
- `mainpot.c` Manual Potentiometer-controlled duty cycle 

## Hardware Configuration

## Components Needed

- Raspberry Pi Pico (RP2040 or RP2350)
- N-channel MOSFET (logic level, e.g., IRLZ44N or 2N7000)
- Inductor (~100µH)
- Schottky diode (e.g., 1N5819)
- Electrolytic capacitors (100µF output, 47µF input)
- Ceramic capacitors (0.1µF for bypassing)
- Resistors: 33k, 10k (voltage divider), 1Ω (current sense)
- Potentiometer (10k) for manual control experiments
- Breadboard and jumper wires
- Various load resistors (47 - 1000 Ohm)


![Circuit Diagram](circuit_diagram.png)

### Pin Assignments

PWM Output - GPIO15 -> Connect to MOSFET gate
Voltage Feedback - GPIO40 (ADC0) -> Connect to voltage divider (or to middle pin of potentiometer for `mainpot.c`)

### PWM Settings

- Frequency: 100 kHz
- Resolution: 1250 counts (0-1249)
- Maximum duty: ~88% (1100 counts) - safety limit

### Voltage Divider (for feedback)

```
Vout ──┬──[33kΩ]──┬──[10kΩ]──GND
       │          │
       │          └──► To GPIO40
       │
    (9V target)    (2.1V at ADC)
```

Ratio: 10k / (33k + 10k) = 0.233 (divide by 4.3)


## Prerequisites

1. **Pico SDK** - Install from https://github.com/raspberrypi/pico-sdk
2. **ARM Toolchain** - `arm-none-eabi-gcc`
3. **CMake** - Version 3.13 or higher

### VS Code with Pico Extension (Recommended)

If using VS Code with the Raspberry Pi Pico extension:
1. The SDK and toolchain are managed automatically
2. Just open this folder and use the build button

### Manual SDK Setup

```bash
# Clone the SDK
git clone https://github.com/raspberrypi/pico-sdk.git
cd pico-sdk
git submodule update --init

# Set environment variable
export PICO_SDK_PATH=/path/to/pico-sdk
```

## Building

### Select Firmware Variant

Edit `CMakeLists.txt` and uncomment the desired firmware:

```cmake
# Option 1: PID Voltage Control (recommended)
add_executable(boost_converter main.c)

# Option 2: Bang-Bang (Hysteretic) Control
# add_executable(boost_converter mainbangbang.c)

# Option 3: Manual Potentiometer Control
# add_executable(boost_converter mainpot.c)

```

### Build Commands

```bash
# Create build directory
mkdir build && cd build

# Configure (for Pico 2 / RP2350)
cmake ..

# Or for original Pico (RP2040)
cmake -DPICO_BOARD=pico ..

# Build
make -j4
```

This produces `boost_converter.uf2` in the build directory.

## Uploading to Pico

### Method 1: BOOTSEL Button

1. Hold BOOTSEL button on Pico
2. Connect USB cable (while holding button)
3. Release button - Pico appears as USB drive
4. Drag `boost_converter.uf2` to the drive
5. Pico reboots and runs the firmware

### Method 2: picotool (if already running)

```bash
# Reset into BOOTSEL mode and upload
picotool load -f build/boost_converter.uf2
picotool reboot
```

## Serial Monitor

The firmware outputs debug information via USB serial at 115200 baud.

### Linux/macOS

```bash
# Find the port
ls /dev/tty.usbmodem*  # macOS
ls /dev/ttyACM*        # Linux

# Connect with screen
screen /dev/tty.usbmodem14201 115200

# Or with minicom
minicom -D /dev/ttyACM0 -b 115200
```

### Windows

Use PuTTY or the Arduino Serial Monitor:
- Port: COMx (check Device Manager)
- Baud: 115200

### Example Output

**PID Mode (main.c):**
```
raw:2650 filt:2648 Vout:8.95V Duty:523 (41.8%) err:52 I:1850.3
raw:2702 filt:2699 Vout:9.12V Duty:518 (41.4%) err:1 I:1848.2
```

**Bang-Bang Mode (mainbangbang.c):**
```
ADC: 2580  Vout: 8.87V  Duty: 550 (44.0%)
ADC: 2620  Vout: 9.01V  Duty: 540 (43.2%)
```

## Tuning PID Gains

The PID parameters in `main.c` may need adjustment for your specific inductor and capacitor values.

```c
#define KP 4.5f    // Proportional gain
#define KI 0.01f   // Integral gain
#define KD 0.0f    // Derivative gain (usually 0)
```

**Tuning process:**
1. Start with Ki = 0, Kd = 0
2. Increase Kp until output oscillates, then reduce by 50%
3. Slowly increase Ki to eliminate steady-state error
4. Add Kd only if needed to reduce overshoot

## Safety Notes

- Maximum duty cycle is limited to 88%
- Always have a load connected when running open-loop (`mainpot.c`)
- The MOSFET and diode will get warm under load - ensure adequate cooling for higher currents
- Double-check polarity of electrolytic capacitors before powering on
