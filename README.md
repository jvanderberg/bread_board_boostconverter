# Boost Converter Firmware

Firmware for Raspberry Pi Pico to control a breadboard boost converter with various control strategies.

## Firmware Variants

- `main.c`  Proportional-Integral-Derivative voltage control 
- `mainbangbang.c` 'Bang-Bang' Hysteretic control with deadband
- `mainpot.c` Manual Potentiometer-controlled duty cycle 

## Schematic

![Schematic](schematic.png)

The schematic is a KiCad 10 project in [`kicad/`](kicad/). A PDF with part-property pop-ups is at
[`kicad/boost_converter.pdf`](kicad/boost_converter.pdf).

## Components Needed

| Ref | Part | Notes |
|-----|------|-------|
| U1 | RP2350B microcontroller board | The firmware reads feedback on GPIO40, which only the RP2350B has. See [Pin Assignments](#pin-assignments) for a Pico or Pico 2. |
| J1 | 3.3 V supply | A bench supply with a ~1 A current limit. Its GND must be common with the Pico GND. |
| Q1 | IRLZ44N logic-level N-channel MOSFET | Not a 2N7000: its Vgs(th) can be 3.0 V and its R_DS(on) is 5.3 Ω, too much for the ~0.6 A input current. |
| L1 | 100 µH inductor | Saturation current ≥ 1 A (peak inductor current is ~0.7 A at a 47 Ω load). |
| D1 | 1N5819 Schottky diode | |
| C1 | 47 µF electrolytic, input bulk | ≥ 10 V |
| C2 | 0.1 µF ceramic, input bypass | |
| C3 | 100 µF electrolytic, output | ≥ 35 V, to survive start-up overshoot |
| C4 | 0.1 µF ceramic, output bypass | |
| R1, R2 | 33 kΩ and 10 kΩ, voltage divider | 1 % resistors hold the setpoint to about ±1.5 % (5 % parts: about ±8 %) |
| R3 | Load resistor, 47 Ω to 1 kΩ | 9 V into 47 Ω is 1.7 W: use a ≥ 2 W resistor |
| R4 | 1 Ω current sense (low side, under the load) | 1 V/A at I_SENSE, for the scope. Short it if unused. |
| RV1 | 10 kΩ potentiometer | Manual duty control for `mainpot.c` |
| JP1 | Jumper wire | Selects the ADC source: the divider (1-2) or the pot (2-3) |

Plus a breadboard and jumper wires.

### Pin Assignments

- PWM output: GPIO15 -> MOSFET gate
- Voltage feedback: GPIO40 (ADC0 on the RP2350B) -> divider tap (FB), or the pot wiper for `mainpot.c`

On a Pico (RP2040) or Pico 2 (RP2350A), ADC0 is GPIO26. Wire the feedback there and set `FEEDBACK_PIN` / `POT_PIN`
to 26. Physical header pin 40 on those boards is VBUS, not GPIO40.

### PWM Settings

- Frequency: 100 kHz
- Resolution: 1250 counts (0-1249)
- Maximum duty: ~88% (1100 counts) safety limit in `main.c` and `mainbangbang.c` (not in `mainpot.c`)

### Voltage Divider (for feedback)

```
Vout ──[33kΩ]──┬──[10kΩ]──GND
               │
               └──► To GPIO40 (ADC0)
```

Ratio: 10k / (33k + 10k) = 0.233 (divide by 4.3). `main.c`'s `TARGET_ADC` of 2700 is 2.18 V at the ADC, which is
9.35 V out.

### Regenerating the schematic

The schematic is generated from [`tools/gen_schematic.py`](tools/gen_schematic.py) with
[kicad-skills](https://github.com/jvanderberg/kicad-skills) (revision pinned in `kicad-skills.lock`):

```bash
python3 tools/gen_schematic.py     # writes kicad/boost_converter.kicad_sch
tools/render_schematic.sh          # writes kicad/boost_converter.pdf and schematic.png
```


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

- Maximum duty cycle is limited to 88% in `main.c` and `mainbangbang.c`. `mainpot.c` maps the pot straight to duty, up to 99.9%: keep the pot below about 75%, because near full scale the MOSFET never turns off and the supply is shorted through the inductor
- Always have a load connected when running open-loop (`mainpot.c`)
- The MOSFET and diode will get warm under load - ensure adequate cooling for higher currents
- Double-check polarity of electrolytic capacitors before powering on
