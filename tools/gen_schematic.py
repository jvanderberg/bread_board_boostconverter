#!/usr/bin/env python3
"""Generate the KiCad 10 schematic of the breadboard boost converter.

  python3 tools/gen_schematic.py

Writes kicad/boost_converter.kicad_pro (if missing), kicad/boost_converter.kicad_sym (the MCU board symbol, registered
in kicad/sym-lib-table) and kicad/boost_converter.kicad_sch. The intended netlist is NETS below (also used by
`netspec.py check tools/gen_schematic.py kicad/boost_converter.kicad_sch`).

The schematic documents the breadboard build: no PCB, so parts carry no footprints.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kskills  # noqa: E402,F401  (puts kicad-skills on sys.path, checks the pinned revision)

from kicad_sexpr import Project  # noqa: E402
from schgen import Sch, find_merges, kicad_symbol_dir  # noqa: E402
from symgen import IN, OUT, PI, PO, ic, save_library  # noqa: E402

ROOT = os.path.dirname(HERE)
PROJ = os.path.join(ROOT, 'kicad')
NAME = 'boost_converter'

# Intended connectivity (REF.PIN, pin numbers as in the symbols).
NETS = {
    'VIN': ['J1.1', 'C1.1', 'C2.1', 'L1.1'],
    'SW': ['L1.2', 'Q1.2', 'D1.2'],
    'VOUT': ['D1.1', 'C3.1', 'C4.1', 'R1.1', 'R3.1'],
    'FB': ['R1.2', 'R2.1', 'JP1.1'],
    'I_SENSE': ['R3.2', 'R4.1'],
    'PWM': ['U1.2', 'Q1.1'],
    'ADC0': ['U1.1', 'JP1.2'],
    'POT': ['RV1.2', 'JP1.3'],
    '+3V3_PICO': ['U1.3', 'RV1.1'],
    'GND': ['J1.2', 'C1.2', 'C2.2', 'Q1.3', 'C3.2', 'C4.2', 'R2.2', 'R4.2', 'RV1.3', 'U1.4'],
}

GENERIC = 'generic breadboard part, no specific manufacturer part'


def mcu_symbol():
    """The microcontroller board, drawn with only the pins this circuit uses (numbered by function)."""
    return ic('MCU_Board_RP2350B', 15.24,
              left=[('GPIO40/ADC0', ['1'], IN)],
              right=[None, ('GPIO15/PWM', ['2'], OUT)],
              top=[('3V3', ['3'], PO)],
              bottom=[('GND', ['4'], PI)],
              desc='RP2350B microcontroller board (GPIO40 is ADC0 only on the RP2350B package)',
              datasheet='https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf')


def build():
    pro = os.path.join(PROJ, NAME + '.kicad_pro')
    if not os.path.exists(pro):
        Project.new(pro).save()
    lib_path = os.path.join(PROJ, NAME + '.kicad_sym')
    save_library({'MCU_Board_RP2350B': mcu_symbol()}, lib_path, 'BoostConverter', project_dir=PROJ)

    s = Sch(NAME, paper='A4', title='Breadboard Boost Converter', rev='1', date='2026-12-28')
    kd = kicad_symbol_dir()
    for lib in ('Device', 'Diode', 'Transistor_FET', 'Connector_Generic', 'Jumper', 'power'):
        s.lib(lib, '%s/%s.kicad_sym' % (kd, lib))
    s.lib('BoostConverter', lib_path)

    rail = 60.96          # VIN / SW / VOUT rail
    cap_gnd = 71.12       # ground symbols under the capacitors

    # ---------------------------------------------------------------- input: 3.3 V supply and input capacitors
    j1 = s.add('Connector_Generic:Conn_01x02', 'J1', '3.3V IN', 30.48, rail, mirror='y',
               fields={'Description': '3.3 V supply input (bench supply). Its GND must be common with the Pico GND.',
                       '_ref_at': (30.48, 55.88), '_val_at': (30.48, 68.58), '_just': 'center'})
    c1 = s.add('Device:C_Polarized', 'C1', '47µF', 48.26, 64.77,
               fields={'Description': 'Input bulk capacitor, electrolytic, >= 10 V'})
    c2 = s.add('Device:C', 'C2', '0.1µF', 58.42, 64.77,
               fields={'Description': 'Input bypass capacitor, ceramic'})
    l1 = s.add('Device:L', 'L1', '100µH', 73.66, rail, rot=90,
               fields={'Description': 'Power inductor ~100 µH, saturation current >= 1 A (about 0.7 A peak at a 47 ohm load)'})
    s.wire(j1.p(1), l1.p(1))
    s.tap(c1.p(1), c2.p(1))
    s.wire(j1.p(2), (38.1, 63.5), (38.1, cap_gnd))
    s.power('GND', 38.1, cap_gnd)
    for c in (c1, c2):
        s.wire(c.p(2), (c.x, cap_gnd))
        s.power('GND', c.x, cap_gnd)
    flag_vin = s.add('power:PWR_FLAG', '#FLG01', 'PWR_FLAG', 41.91, rail, in_bom=False, on_board=False)
    s.tap(flag_vin.p(1))
    s.label('VIN', 63.5, rail)
    s.add('power:PWR_FLAG', '#FLG02', 'PWR_FLAG', 25.4, 81.28, in_bom=False, on_board=False)
    s.power('GND', 25.4, 81.28)

    # ---------------------------------------------------------------- switch and rectifier
    q1 = s.add('Transistor_FET:IRLZ44N', 'Q1', 'IRLZ44N', 83.82, 78.74,
               fields={'Description': 'Logic-level N-MOSFET low-side switch, driven at 3.3 V gate. Do not substitute '
                                      'a 2N7000: Vgs(th) up to 3.0 V and 5.3 ohm R_DS(on) cannot carry ~0.6 A',
                       'MPN': 'IRLZ44N'})
    d1 = s.add('Diode:1N5819', 'D1', '1N5819', 99.06, rail, rot=180,
               fields={'Description': 'Schottky rectifier 40 V 1 A', 'MPN': '1N5819',
                       '_ref_at': (99.06, 57.15), '_val_at': (99.06, 64.77), '_just': 'center'})
    s.wire(l1.p(2), d1.p('A'))
    s.wire(q1.p('D'), (86.36, rail))
    s.wire(q1.p('S'), (86.36, 86.36))
    s.power('GND', 86.36, 86.36)
    s.label('SW', 91.44, rail)

    # ---------------------------------------------------------------- output: capacitors, divider, load
    c3 = s.add('Device:C_Polarized', 'C3', '100µF', 111.76, 64.77,
               fields={'Description': 'Output bulk capacitor, electrolytic, >= 35 V (start-up overshoot)'})
    c4 = s.add('Device:C', 'C4', '0.1µF', 124.46, 64.77,
               fields={'Description': 'Output bypass capacitor, ceramic'})
    r1 = s.add('Device:R', 'R1', '33k', 139.7, 64.77, fields={'Description': 'Feedback divider, top'})
    r2 = s.add('Device:R', 'R2', '10k', 139.7, 74.93, fields={'Description': 'Feedback divider, bottom'})
    r3 = s.add('Device:R', 'R3', 'R_LOAD 47-1k', 154.94, 64.77,
               fields={'Description': 'Load resistor, 47 ohm to 1 kohm (check its power rating: 9 V into 47 ohm '
                                      'is 1.7 W)'})
    r4 = s.add('Device:R', 'R4', '1', 154.94, 74.93,
               fields={'Description': 'Load current sense, 1 ohm low side: 1 V/A at I_SENSE'})
    s.wire(d1.p('K'), (170.18, rail))
    s.tap(c3.p(1), c4.p(1), r1.p(1), r3.p(1))
    for c in (c3, c4):
        s.wire(c.p(2), (c.x, cap_gnd))
        s.power('GND', c.x, cap_gnd)
    for top, bot, net in ((r1, r2, 'FB'), (r3, r4, 'I_SENSE')):
        s.wire(top.p(2), bot.p(1))
        mid = (top.x, 69.85)
        s.wire(mid, (top.x + 7.62, mid[1]))
        s.label(net, top.x + 7.62, mid[1])
        s.wire(bot.p(2), (bot.x, 81.28))
        s.power('GND', bot.x, 81.28)
    s.label('VOUT', 170.18, rail)

    # ---------------------------------------------------------------- controller, feedback select, pot
    u1 = s.add('BoostConverter:MCU_Board_RP2350B', 'U1', 'Pico (RP2350B)', 58.42, 118.11)
    jp1 = s.add('Jumper:Jumper_3_Bridged12', 'JP1', 'FB_SEL', 33.02, 116.84, rot=90,
                fields={'Description': 'Feedback source jumper wire: 1-2 divider (main.c, mainbangbang.c), '
                                       '2-3 potentiometer (mainpot.c)',
                        '_ref_at': (35.56, 121.92), '_val_at': (35.56, 124.46),
                        '_just': 'right'})   # KiCad mirrors justification on a 90-degree symbol
    rv1 = s.add('Device:R_Potentiometer', 'RV1', '10k', 22.86, 106.68,
                fields={'Description': 'Manual duty-cycle control for mainpot.c',
                        '_ref_at': (19.05, 105.41), '_val_at': (19.05, 107.95), '_just': 'right'})
    s.wire(u1.p(2), (78.74, u1.p(2)[1]), q1.p('G'))
    s.label('PWM', 78.74, 101.6, rot=90)
    s.wire(jp1.p(2), u1.p(1))
    s.wire(jp1.p(1), (33.02, 124.46), (27.94, 124.46))
    s.label('FB', 27.94, 124.46, rot=180)
    s.wire(rv1.p(2), (33.02, 106.68), jp1.p(3))
    s.label('POT', 27.94, 106.68)
    s.wire(rv1.p(1), (22.86, 96.52), (71.12, 96.52), u1.p(3))
    s.label('+3V3_PICO', 45.72, 96.52)
    s.wire(rv1.p(3), (22.86, 113.03))
    s.power('GND', 22.86, 113.03)
    s.wire(u1.p(4), (71.12, 132.08))
    s.power('GND', 71.12, 132.08)

    # ---------------------------------------------------------------- notes
    notes = [
        'Notes',
        '1. U1 is an RP2350B board: the firmware reads feedback on GPIO40 (ADC0 on RP2350B). On a',
        '   Pico (RP2040) or Pico 2 (RP2350A), ADC0 is GPIO26: wire it there and set FEEDBACK_PIN 26.',
        '2. R1/R2 divide VOUT by 4.3: main.c TARGET_ADC 2700 = 2.18 V at ADC0 = 9.35 V out.',
        '3. JP1 is a jumper wire: 1-2 (divider) for main.c and mainbangbang.c, 2-3 (pot) for mainpot.c.',
        '4. main.c and mainbangbang.c limit duty to 88 %. mainpot.c does not: keep the pot below',
        '   about 75 % and never run it without R3 connected.',
        '5. R4 measures load current for the scope: 1 V/A at I_SENSE. Short it if unused.',
        '6. Ratings: L1 Isat >= 1 A, C3 >= 35 V, R3 >= 2 W for 47 ohm (9 V / 47 ohm = 1.7 W).',
    ]
    for k, line in enumerate(notes):
        s.text(line, 101.6, 104.14 + 3.81 * k, size=1.524 if k == 0 else 1.27, bold=k == 0)

    for ref in ('J1', 'C1', 'C2', 'C3', 'C4', 'L1', 'R1', 'R2', 'R3', 'R4', 'RV1', 'JP1'):
        s.accept_missing(ref, 'Datasheet', GENERIC)

    problems = s.collisions()
    merges = find_merges(s, NETS)
    if problems or merges:
        raise SystemExit('refusing to write:\n  collisions: %s\n  merges: %s' % (problems, merges))
    out = os.path.join(PROJ, NAME + '.kicad_sch')
    s.write(out)
    print('wrote', out)


if __name__ == '__main__':
    build()
