![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg)

# Omnibus: Programmable Protocol Emulator ASIC

An open-source, general-purpose **protocol emulator** for the
[Jane Street protocol emulator ASIC competition](https://blog.janestreet.com/protocol-emulator-asic-competition/),
built on [Tiny Tapeout](https://tinytapeout.com) (IHP 130 nm CMOS5L, 8x4 tiles).

**[Status](#status) · [Start here](#start-here) · [Playground](#playground) · [Protocols](#supported-protocols) ·
[Pinout](#pinout) · [Verification](#verification) · [Results](#implementation-results) ·
[Checklist](#competition-checklist) · [Release v1.0](https://github.com/hashinisraq/omnibus-asic/releases/tag/v1.0) ·
[Project page](https://hashinisraq.com/competitions/omnibus)**

| At a glance | |
|---|---|
| Engines | 3 independent pin engines, 32 instructions each, 1 instruction per tick |
| Protocols | 49 in the repository (UART, SPI, I2C, USB low speed, CAN, JTAG, SWD, PS/2, I2S, LIN, HDLC, DMX512, ...) |
| Clock / process | 30 MHz, IHP SG13CMOS5L, 8x4 Tiny Tapeout tiles |
| Physical | frozen; DRC, LVS, antenna clean; 0 setup / hold violations at all corners |
| Verification | RTL vs golden model every clock, formal proofs, gate level with SDF, mutation testing, sigrok decoding |
| Try it | [browser playground](#playground), no install |
| Project page | [hashinisraq.com/competitions/omnibus](https://hashinisraq.com/competitions/omnibus): 3-minute explainer video, interactive 3D layout, diagrams |

Instead of hardwired UART/SPI/I2C blocks, the chip contains small **programmable pin
engines**. Each protocol is a short program (2-32 instructions) loaded by a host over
SPI - so new protocols can be added **after fabrication**.

- **3 engines** running different protocols at the same time, cycle-exact timing (1 instruction per tick)
- 16-bit custom ISA: 8 opcodes (`JMP WAIT IN OUT PUSH/PULL MOV SET SYS`), side-set + delay
- Per-engine fractional clock divider, 4-deep TX/RX FIFOs, autopull/autopush
- Hardware **CRC unit** (configurable polynomial/width) and cross-engine flags
- Per-engine **line coder**: NRZ / NRZI / Manchester, bit stuffing and destuffing (USB, HDLC, CAN), line-error resync
- **Pin ownership**: per-engine output enables, ALLOW masks, release, conflict and denial reporting
- **Interrupts** to the host (one IRQ pin, per-source enable and acknowledge) and a **shared
  timestamp** every engine can sample (`in ts`), for time-tagged capture across engines
- 32 instructions per engine in a latch-based instruction memory with per-row clock gating
- Debug port: host can single-step, force-execute instructions and read PC/X/Y/OSR/ISR/CRC
- Host interface: SPI target (mode 0), 32-bit frames; every frame also returns status

![Block diagram](docs/images/architecture.svg)

Full specification: [docs/isa.md](docs/isa.md). State machines and data paths as diagrams: [docs/state_machines.md](docs/state_machines.md).
Competition write-up: [docs/writeup.md](docs/writeup.md).

## Status

| Milestone | State | Report |
|---|---|---|
| M3: interrupts | closed | [docs/m3_report.md](docs/m3_report.md) |
| M4: shared timestamp | closed at review on the d55 implementation; §4 latency-bound wording and T_TS_FRAC **open** (original text not recovered) | [docs/m4_report.md](docs/m4_report.md) |
| M5: physical headroom | R1c-g (latch instruction memory, clock-gated rows) adopted onto `main`; Gate A qualified pass (Yosys `$dlatch` limit on one equivalence check), Gate B pass, Gate C review with 6 findings open | [docs/m5_r1cg_adoption_report.md](docs/m5_r1cg_adoption_report.md), [docs/m5_adopt_report.md](docs/m5_adopt_report.md) |
| Confirmation GDS on `main` | run 50306161965: same design as the approved run 49976671319 (netlist, LEF, OASIS identical; GDS identical apart from dates) | [docs/m5_confirm_gds.md](docs/m5_confirm_gds.md) |
| Batch C protocols | 8 protocols added (programs and tests only) | [docs/protocols_c_report.md](docs/protocols_c_report.md) |
| **Freeze** | R1c-g physical implementation frozen; evidence of record run 49976671319, confirmation run 50306161965; reproduced on main by every later run (latest 50720909895); one commit re-authored afterwards with identical trees (freeze report section 5) | [docs/freeze_report.md](docs/freeze_report.md) |
| **Final validation** | whole regression, formal, coverage and mutation re-run on the final commit (`5a9a017` / `3f52833`); final CI builds 50646823034 and 50720909895 reproduce the record run | [docs/final_validation.md](docs/final_validation.md) |
| **Release `v1.0`** | final release on `41ca631`: CI artifacts of the final build (run 51065049898) and the final validation archives | [releases/v1.0](https://github.com/hashinisraq/omnibus-asic/releases/tag/v1.0) |
| Release | `freeze-r1cg`: GDS, LEF, netlist, reports and evidence archives of the frozen design | [releases/freeze-r1cg](https://github.com/hashinisraq/omnibus-asic/releases/tag/freeze-r1cg) |
| Documentation after `v1.0` | waveforms of every protocol, GTKWave screenshots, state machine diagrams; documentation and tools only, design sources unchanged; test, docs and gds (with precheck and gate level) green on `7ddbf08`, gds run 52068567862 | [docs/waveforms.md](docs/waveforms.md), [docs/gtkwave.md](docs/gtkwave.md), [docs/state_machines.md](docs/state_machines.md) |

**Physical implementation frozen** (review, Dec 19, 2026): [docs/freeze_report.md](docs/freeze_report.md), with its open items (Gate C findings, §4 / T_TS_FRAC, physical risks). Repository history was rewritten once on Dec 17, 2026;
older commit IDs in the reports map through
[docs/evidence/history_rewrite](docs/evidence/history_rewrite/README.md).

## Start here

No hardware needed: the examples run on the cycle-accurate model through the same SPI
frame protocol as the chip.

```bash
python3 examples/01_uart_hello.py       # UART TX at 115200
python3 examples/02_i2c_registers.py    # I2C register write/read
python3 examples/03_three_protocols.py  # UART + I2C + SPI on 3 engines at once
python3 examples/04_new_protocol.py     # a new protocol (PWM) written in 7 instructions
python3 examples/05_logic_analyzer.py   # the chip captures its own UART output and decodes it
```

### Playground

In a browser: **[▶ open the playground](https://raw.githack.com/hashinisraq/omnibus-asic/main/playground/dist/playground.html)**
(no install; or open `playground/dist/playground.html` locally, it is one file and works offline).
Write a program, press Run, see the pins. It runs a JavaScript port of the golden model that is
checked clock by clock against the Python model (`playground/crosscheck.py`).

- 18 ready examples (UART, SPI, PWM, WS2812, Manchester, USB, DMX512, Modbus, DShot, I2S,
  Wiegand, DALI, biphase mark, 9-bit UART, 595/165 expander, LIN, HDLC) or your own program
- pin waveforms with a cycle and time cursor (30 MHz), zoom, RX FIFO and assembled words
- **Copy link** saves the program, config and TX words in the URL; **Download VCD** opens in
  GTKWave or PulseView; instruction set quick reference built in

![Playground](docs/images/playground.jpg)

```python
from protoemu import ProtoEmu, SimTransport      # real chip: SpiTransport(xfer)
from drivers import UartTx, I2CController

emu = ProtoEmu(SimTransport())
UartTx(emu, 0, tx="uo0", baud=115200).write(b"Hello")
i2c = I2CController(emu, 1, sda="uio0", scl="uio1", freq=400000)
```

The [user guide](docs/user_guide.md) covers the demo board (RP2350, MicroPython), the host
API, the ready-made drivers and how to add a protocol that does not exist yet.

## Supported protocols

A pin waveform of every protocol below, recorded clock by clock from the golden model in the test that verifies it: **[docs/waveforms.md](docs/waveforms.md)**.
The same protocols on the **RTL**, as GTKWave screenshots of the passing lockstep tests (25 tests, recorded on Ubuntu under WSL2): **[docs/gtkwave.md](docs/gtkwave.md)**.

![UART TX 8N1](docs/images/waves/uart_tx_8n1.svg)
![I2C controller](docs/images/waves/i2c_controller_write_then_read_with_repeated_start.svg)

| Protocol | Program | Instr. | Verified against |
|---|---|---|---|
| UART TX 8N1 | [uart_tx.asm](programs/uart_tx.asm) | 4 | independent decoder (model, RTL lockstep, full chip over SPI) |
| UART RX 8N1 | [uart_rx.asm](programs/uart_rx.asm) | 10 | waveform generator, incl. framing-error recovery |
| UART 8E1/8O1 TX + RX | [uart_tx_parity.asm](programs/uart_tx_parity.asm), [uart_rx_parity.asm](programs/uart_rx_parity.asm) | 7 + 15 | decoder and generator incl. parity-error injection (parity from the CRC unit) |
| UART + RS-485 driver enable | [uart_tx_rs485.asm](programs/uart_tx_rs485.asm) | 12 | DE timing checked against the TX waveform |
| SPI controller mode 0, streaming | [spi_mode0.asm](programs/spi_mode0.asm) | 2 | loopback (model, lockstep, full chip) |
| SPI controller modes 0-3 + CS | [spi_mode{0..3}_cs.asm](programs/) | 12 | behavioral SPI target, all four modes |
| SPI target | [spi_target.asm](programs/spi_target.asm) | 14 | mode-0 controller model |
| I2C controller | [i2c_controller.asm](programs/i2c_controller.asm) | 23 | behavioral target with clock stretching **and** third-party RTL target (OpenCores `i2cSlave`, local check) |
| SMBus with hardware PEC | [i2c_controller_pec.asm](programs/i2c_controller_pec.asm) | 32 | SMBus target model: Write Byte with PEC generated by the CRC unit, Read Byte with PEC checked (CRC reads 0) |
| I2C target (peripheral) | [i2c_target.asm](programs/i2c_target.asm) | 32 | I2C controller model: writes, read with repeated START, NACK of a foreign address; register map in host software, SCL stretched while the host replies |
| SWD (ARM debug) | [bidir_shift.asm](programs/bidir_shift.asm) | 14 | SW-DP model: line reset, DPIDR read, CTRL/STAT power-up, AP access, parity |
| MDIO (Ethernet PHY) | [bidir_shift.asm](programs/bidir_shift.asm) | 14 | clause-22 PHY model: read/write, turnaround |
| JTAG | [jtag.asm](programs/jtag.asm) | 2 | IEEE 1149.1 TAP model (IDCODE read) |
| 1-Wire | [onewire.asm](programs/onewire.asm) | 27 | DS18B20-style device: reset/presence, READ ROM, Dallas CRC-8 checked by the CRC unit |
| PS/2 (device to host) | [ps2_rx.asm](programs/ps2_rx.asm) | 11 | keyboard waveform incl. parity-error injection (parity from the CRC unit) |
| NEC infrared TX | [ir_tx.asm](programs/ir_tx.asm) | 9 | 38 kHz carrier into an IR-receiver model, decoded by the capture program |
| Pulse capture / NEC RX | [pulse_capture.asm](programs/pulse_capture.asm) | 13 | NEC frame decode from captured mark/space lengths |
| Manchester TX + RX | [manchester_tx.asm](programs/manchester_tx.asm), [manchester_rx.asm](programs/manchester_rx.asm) | 6 + 6 | loopback plus an independent waveform decoder |
| WS2812 / NeoPixel | [ws2812.asm](programs/ws2812.asm) | 4 | pulse-width decoder (800 kHz, fractional divider) |
| USB low speed TX (1.5 Mbit/s) | [usb_ls_tx.asm](programs/usb_ls_tx.asm) | 24 | independent receiver: NRZI decode, bit destuffing, EOP length, CRC16 (DATA0 + ACK packets) |
| CAN 2.0 TX (500 kbit/s) | [can_tx.asm](programs/can_tx.asm) | 24 | CAN node model: ACK, missing ACK, arbitration lost to a lower ID (bit monitoring) |
| CAN bus monitor | [can_rx.asm](programs/can_rx.asm) | 12 | resynchronising sampler, frames decoded and CRC-15 checked from the sampled stream |
| USB low speed TX, hardware line coder | [usb_ls_tx_lc.asm](programs/usb_ls_tx_lc.asm) | 14 | same independent receiver; NRZI and stuffing in the line coder |
| USB low speed RX | [usb_ls_rx.asm](programs/usb_ls_rx.asm) | 7 | packets from the TX program looped back (SYNC to CRC, end of packet) |
| HDLC / SDLC TX + RX | [hdlc_tx.asm](programs/hdlc_tx.asm), [hdlc_rx.asm](programs/hdlc_rx.asm) | 21 + 7 | independent decoder (flags, zero deletion, FCS-16) and loopback, frames containing 0x7E and 1-runs |
| CAN monitor, hardware destuffing | [can_rx_lc.asm](programs/can_rx_lc.asm) | 7 | CAN TX program plus node model; destuffed frame parsed and CRC-15 checked |
| Manchester TX at up to f_clk / 2 | [manchester_tx_lc.asm](programs/manchester_tx_lc.asm) | 1 | independent waveform decoder |
| DMX512-A (stage lighting) | [dmx512_tx.asm](programs/dmx512_tx.asm) | 17 | independent decoder (BREAK, MAB, 8N2 slots) and sigrok `dmx512` |
| LIN 2.x master (automotive) | [lin_master.asm](programs/lin_master.asm) | 14 | decoder; sigrok `lin`: break, sync, protected ID parity, data, enhanced checksum |
| MIDI | [uart_tx.asm](programs/uart_tx.asm) at 31,250 baud | 4 | **no new program**; sigrok `midi`: note on / note off |
| Modbus RTU | [modbus_rtu_tx.asm](programs/modbus_rtu_tx.asm) | 24 | **CRC-16 computed and appended by the engine**; spec example CRC; sigrok `modbus`: CRC correct |
| Wiegand 26 (access control) | [wiegand_tx.asm](programs/wiegand_tx.asm) | 12 | decoder incl. both parity bits; sigrok `wiegand` |
| DALI forward frame (lighting) | [dali_tx.asm](programs/dali_tx.asm) | 8 | bi-phase by the line coder; decoder; sigrok `dali` |
| I2S stereo 16-bit (audio) | [i2s_tx.asm](programs/i2s_tx.asm) | 9 | decoder; sigrok `i2s` left / right samples |
| Quadrature encoder | [quadrature.asm](programs/quadrature.asm) | 11 | encoder model forwards / backwards, host count |
| PWM / servo / pulse generator | [pwm.asm](programs/pwm.asm) | 8 | exact high / low times; sigrok `pwm` duty cycle |
| DShot600 (drone ESC) | [dshot.asm](programs/dshot.asm) | 9 | pulse classifier and DShot CRC |
| Microwire (93C46 EEPROM) | [microwire.asm](programs/microwire.asm) | 12 | 93C46 model: EWEN, WRITE, READ; sigrok `microwire` + `eeprom93xx` |
| RC-5 infrared | [ir_tx.asm](programs/ir_tx.asm) + [pulse_capture.asm](programs/pulse_capture.asm) | 9 + 13 | **no new program** (the NEC programs, other host data); sigrok `ir_rc5` |
| CRC-8/16 streaming | [crc_stream.asm](programs/crc_stream.asm) | 4 | CRC-8/SMBUS check value |
| Logic analyzer (1-16 channels, edge trigger) | [logic_analyzer.asm](programs/logic_analyzer.asm) | 3 | captures a UART frame from another engine with no wire (uo is fed back), decoded on the host |
| Biphase-mark code TX + RX (S/PDIF / AES3 channel code) | [bmc_tx.asm](programs/bmc_tx.asm), [bmc_rx.asm](programs/bmc_rx.asm) | 6 + 9 | interval decoder and reference waveform; RX tolerates a cell of -12 % to +12 %; TX to RX loopback |
| I2S receiver (target, 16-bit stereo) | [i2s_rx.asm](programs/i2s_rx.asm) | 6 | reference I2S waveform (also decoded by sigrok `i2s`) and loopback from `i2s_tx.asm` |
| UART 9-bit multidrop TX + RX, **address match in the engine** | [uart9_tx.asm](programs/uart9_tx.asm), [uart9_rx.asm](programs/uart9_rx.asm) | 4 + 29 | sigrok `uart` with 9 data bits; RX passes only its own address and data to the host (multidrop filter model) |
| PS/2 host-to-device (commands to keyboard / mouse) | [ps2_tx.asm](programs/ps2_tx.asm) | 25 | PS/2 device model: request to send, device clock, odd parity (from the CRC unit), ACK; wrong parity is not acknowledged |
| SPI 3-wire, half duplex, with CS | [spi_3wire.asm](programs/spi_3wire.asm) | 22 | register-file target on one SDIO line: writes, reads with turnaround, never both sides driving; sigrok `spi` |
| DMX512-A receiver | [dmx512_rx.asm](programs/dmx512_rx.asm) | 12 | BREAK / MAB / slots, with and without mark between slots; loopback from `dmx512_tx.asm` |
| GPIO expander: 74HC595 + 74HC165 chains | [shift_io.asm](programs/shift_io.asm) | 16 | 595 / 165 chain models (2 chips each): latch only at group end, inputs loaded per group; sigrok `spi` |
| Wiegand receiver (timestamped bits) | [wiegand_rx.asm](programs/wiegand_rx.asm) | 15 | frames split by the shared timestamp; parity checked; sigrok `wiegand`; loopback from `wiegand_tx.asm` |

### The competition's protocol list

| Asked for in the brief | Status | Program(s) |
|---|---|---|
| UART | supported: TX, RX, parity, RS-485 driver enable, 9-bit multidrop | `uart_*.asm`, `uart9_*.asm` |
| SPI | supported: controller modes 0-3 with CS, streaming, target, 3-wire | `spi_*.asm` |
| I2C | supported: controller (100 / 400 kHz, clock stretching), target, SMBus with PEC | `i2c_*.asm` |
| USB low speed (stretch goal) | supported: TX and RX at 1.5 Mbit/s, NRZI and bit stuffing in hardware; CRC16 by the host | `usb_ls_*.asm` |
| 10 Mbit Ethernet (stretch goal) | **not supported** (see below) | |
| JTAG | supported | `jtag.asm` |
| SWD | supported | `bidir_shift.asm` |
| PS/2 | supported: device to host and host to device | `ps2_rx.asm`, `ps2_tx.asm` |
| CAN bus | supported: TX with arbitration and ACK check, listen-only monitor (with hardware destuffing); stuffing and CRC-15 on TX by the host; no error frames or counters | `can_*.asm` |

### Rates at 30 MHz

Upper bounds from each program's ticks per bit with CLKDIV = 1 (one tick per clock); the
settings used in the tests are lower and are given in the tests and in [docs/isa.md §10](docs/isa.md).

| Protocol | Ticks per bit | Upper bound at 30 MHz | Common settings |
|---|---|---|---|
| UART, LIN, Modbus RTU, HDLC | 8 | 3.75 Mbit/s | 9600 baud to 1 Mbaud |
| SPI controller | 4 (SCK = tick / 4) | 7.5 MHz SCK | 1 to 5 MHz |
| I2C controller | 18 per SCL period | 1.67 MHz SCL | 100 kHz, 400 kHz, 1 MHz |
| Manchester, line coder | 2 | 15 Mbit/s | |
| CAN | 10 | 3 Mbit/s | 125 kbit/s to 1 Mbit/s |
| USB low speed | 8 | fixed 1.5 Mbit/s | 1.5 Mbit/s |

A continuous stream is limited by the host link and the 4-deep FIFOs: about 1 Mbit/s of
payload at 30 MHz (frames that fit in the FIFOs go at the full line rate).

### Not supported, and why

| Protocol | Why not |
|---|---|
| 10BASE-T Ethernet | 10 Mbit/s Manchester needs 50 ns half bits, 1.5 clocks at 30 MHz: the fractional divider can only approximate it with a 33 ns jitter step, and receiving needs several samples per half bit (60 MHz or more). A 1,518-byte frame also needs about 1.2 MB/s through the host link and FIFOs. It also needs link pulses and an analog magnetics interface. |
| USB full speed (12 Mbit/s) and faster | same sampling limit (2.5 clocks per bit at 30 MHz); differential receivers are analog |
| CAN FD data phase | CRC-17 / CRC-21 are wider than the 16-bit CRC unit, and the 2 to 8 Mbit/s data phase is beyond the receive sampling budget |
| Ethernet MII / RMII, SDIO high speed, MIPI, HDMI / DVI, PCIe | clock rates of 25 MHz to GHz, or analog differential signalling |
| Protocols with CRC-32 in hardware | the CRC unit is 1 to 16 bits; the host computes wider CRCs (as for USB CRC16 and HDLC FCS-16 today) |
| A full CAN node (error frames, error counters, retransmission) | not written: 32 instructions and two 16-bit scratch registers are not enough for counting frame bits, a run length and the next bit together |
| Analog-level interfaces (RS-232 levels, RS-485, CAN, current loops) | need the usual external transceivers; the logic side is supported |
| The 20 flexibility-trial candidates | deliberately not written yet: three are drawn after the design freeze and written under fixed rules ([docs/flexibility_trial.md](docs/flexibility_trial.md)) |

Flexibility highlights:

- **One program, several protocols**: SWD and MDIO both run `bidir_shift.asm`; MIDI is the UART
  program at 31,250 baud; RC-5 runs on the NEC infrared programs. The host builds the frames.
- **Hardware reused for jobs it was not designed for**: the CRC unit in 1-bit mode is a
  running XOR, which checks PS/2 and UART parity and generates UART parity bits.
- JTAG, SWD, MDIO, 1-Wire, PS/2, IR, Manchester, USB, HDLC and CAN all run on hardware with no
  protocol-specific logic. The line coder is generic too: one mode table (NRZ / NRZI /
  Manchester) plus a stuffing rule (after N ones, or after N equal bits) covers USB, HDLC and
  CAN, and a stuff error doubles as flag / end-of-packet detection.
- **Split between engine and host**: the engine does the hard real-time part (bit timing,
  NRZI and bit stuffing, arbitration and the ACK check for CAN, clock stretching for the I2C
  target); the host does the parts that are not time critical (USB CRC16, HDLC FCS, the I2C
  target register map). Limits are listed in [docs/isa.md §10.10-10.11](docs/isa.md).
- **Protocols nobody chose**: a [pre-registered flexibility trial](docs/flexibility_trial.md)
  draws 3 protocols from a published list of 20 with a public random beacon after the design
  freeze, and reports every result, failures included.

## Pinout

| Pin | Function |
|---|---|
| `ui[0]` / `ui[1]` / `ui[2]` | host SPI SCK / CS_N / MOSI |
| `uo[7]` | host SPI MISO |
| `ui[7:3]` | engine pins 0–4 (inputs) |
| `uo[6:0]` | engine pins 5–11 (outputs) |
| `uio[7:0]` | engine pins 12–19 (bidirectional, open-drain capable) |

Any engine can drive any engine pin. The host controls who may: each engine has an ALLOW
mask (config register 11, every pin allowed after reset), and a CTRL write can release an
engine's pins. Two engines owning the same pin are latched in PIN_CONFLICT, and a drive outside
ALLOW sets PIN_DENIED in ERR. Details: [docs/isa.md](docs/isa.md) section 9.4.

Interrupts: each engine has a sticky IRQ bit (set by `irq`, a line-coder stuff error or a
Manchester violation; cleared by W1C or restart). IRQ_CFG (global register 7) selects which
engines and whether any ERR bit raise IRQ_OUT, and can route IRQ_OUT to `uo[6]` (pin 11) with
either polarity, so a host can wait on a pin in place of polling. Details:
[docs/isa.md](docs/isa.md) section 9.5.

Timestamp: one 16-bit counter shared by all engines and the host, advancing once every
TS_DIV + 1 clocks (global register 1; a write clears it). Engines capture it with `in ts, n`
at the clock the instruction completes, so edges seen by several engines can be compared on
one time base; the host reads it with `RD_GLB 0`. Details: [docs/isa.md](docs/isa.md)
section 9.6.

## Repository layout

| Path | Contents |
|---|---|
| `src/` | RTL: `project.v` (top), `pe_host_spi.v`, `pe_core.v`, `pe_engine.v` |
| `programs/` | protocol programs (assembly) |
| `model/` | `asm.py` assembler, `sim.py` cycle-accurate golden model, `protocols.py` reference devices, model tests |
| `verif/` | lockstep RTL-vs-model testbench (cocotb), `formal/` proofs, `coverage/`, `mutation/`, `sigrok/`, `i2c_rtl/` harness for a local third-party RTL check, `golden/` program manifest, `baseline/` regression baseline |
| `test/` | Tiny Tapeout full-chip tests over SPI (also run as gate-level tests) |
| `host/` | host driver `protoemu.py` (simulator or real SPI), protocol drivers `drivers.py`, MicroPython program export, driver tests |
| `examples/` | runnable examples (UART, I2C, three protocols at once, a new protocol, logic analyzer) |
| `playground/` | browser playground: `emu.js` (JavaScript port of assembler and model), `index.html`, `presets.py` (examples), `dist/playground.html` (single file), cross-check against the Python model |
| `tools/` | `render_layout.py`: layout picture from the GDS; `render_waves.py`: the protocol waveforms in `docs/waveforms.md`; `gtkwave_shots.py`: RTL waveforms in GTKWave, `docs/gtkwave.md` |
| `docs/` | `writeup.md` competition write-up, `isa.md` specification, `state_machines.md` diagrams, `verification.md`, `user_guide.md`, `flexibility_trial.md`, `info.md` datasheet page, `ppa_plan.md` area/timing plan and measured deltas |

## Verification

Full write-up: [docs/verification.md](docs/verification.md).

| Layer | Result |
|---|---|
| Golden model (`model/sim.py`) vs independent reference devices (`model/protocols.py`) | 46 protocol and feature tests plus 17 Batch C protocol tests (`model/test_batch_c.py`), 13 global-register tests, 15 pin-ownership tests, 11 IRQ tests, 11 timestamp tests, golden program manifest (54 programs, 684 words) |
| RTL lockstep: pins, flags, ERR, PIN_CONFLICT, raw pin ownership of every engine, IRQ state, timestamp state, host reads and every engine register compared **every clock** | 43 tests with 3 and with 4 engines (three replay all 15 pin-ownership, 11 IRQ and 11 timestamp scenarios), 0 mismatches |
| Constrained random lockstep (random programs, configs, pins, host traffic, line coder) | 100 seeds x 4,000 cycles, plus 8 seeds x 3,000 cycles with global-register traffic, invalid commands and SPI aborts, plus 8 seeds x 3,000 cycles with random ALLOW, releases and conflict / error clears; 0 mismatches |
| Full chip over the SPI host port, RTL and **gate level** | 10 tests incl. 3 protocols on 3 engines at once, the global registers, pin ownership, IRQ, the timestamp, the pin-11 handover (safe sequence) and diagnostic handovers |
| Gate level **with post-route SDF delays** at the fast, typical and slow corners, glitch monitor on all outputs | pin-handover tests pass at all 3 corners, 0 glitches |
| SPI host-port timing at the documented bounds (random clock phase), below-bound sensitivity; on-die T_IO share from post-route data | pass; on-die T_IO 0.7 to 1.8 ns (physical T_IO measured at bring-up) |
| **Formal proofs** (Yosys + Z3, k-induction, unbounded): host port frame decode and abort, host-bus stability and exclusivity, FIFO order and limits, line-coder stuffing, pin ownership (ALLOW masking, release, PIN_CONFLICT, PIN_DENIED, raw readback), flags, ERR / BAD_CMD / global register reads, interrupts, the timestamp (next state, tick gap, prescaler, `in ts` capture, divider phase) and a structural check that every engine reads the one TS; plus unbounded equivalence with the approved Step 1 core under the compatibility constraints, with the engines' timestamp value tied off (IN source 7 now returns TS; scope in docs/m4_report.md), and a structural check of the host bus | all proved |
| **Code coverage** (Verilator, whole lockstep suite) | line 99.1-100 %, branch 100 %, toggle 92.6-95.6 % on the final RTL (one line reported unreached is attributed elsewhere by Verilator, its branch is taken; untoggled bits are high divider bits and bits constant by design; [docs/verification.md](docs/verification.md) 6) |
| **Mutation testing**: one bug inserted at a time, do the tests notice? | final RTL: 183 of 198 valid mutants killed (92.4 %); all 15 survivors pass every formal proof and were checked by hand: no visible effect; 2 test gaps found and closed |
| **Independent decoding** with sigrok (shares no code with this project) | 28 of 31 cases, 3 decoder limits (listed in [docs/protocols_c_report.md](docs/protocols_c_report.md)) |
| Third-party RTL: I2C program vs OpenCores `i2cSlave` over host SPI | passes (local check, source not redistributed) |
| Host driver (`host/`) on the model behind the SPI frame protocol | 10 tests incl. all examples, the IRQ API and the timestamp API |
| Browser playground model (`playground/emu.js`) vs Python model: random programs and configs, plus every host command (global registers, pin ownership, invalid commands, W1C, each error) through the same cycle function | 521 scenarios (300 random, 100 random host-command, 121 directed incl. every timestamp scenario), 445,021 clocks, 0 mismatches |
| **Latch instruction memory** (R1c-g): phase-accurate proof, negative controls, equivalence and compatibility | pe_imem proof (BMC 8, k-induction 8); 10 / 10 negative controls caught; engine equivalence to the flip-flop design (N = 3 and 4); compatibility proof with the flip-flop memory substituted; routed SDF simulation at 3 corners |
| Verilator `-Wall` lint | clean |

## How to run

Requires Python 3.9+, Icarus Verilog and cocotb (Linux or WSL).

```bash
# golden model + assembler self-tests
cd model && python3 test_model.py

# RTL vs model lockstep (all tests, or a longer random run)
cd verif && make
make TESTCASE=test_random_lockstep SEEDS=100 CYCLES=4000

# full chip over host SPI
cd test && make

# I2C program vs third-party RTL target (needs verif/third_party/i2cSlave, not in the repo)
cd verif/i2c_rtl && make

# host driver tests and examples
python3 host/test_host.py
python3 examples/03_three_protocols.py

# browser playground: rebuild the single-file page, cross-check JS vs Python model (needs node)
python3 playground/presets.py
python3 playground/crosscheck.py 300

# formal proofs, coverage, mutation testing, sigrok decoding (see docs/verification.md)
verif/formal/run_formal.sh               # needs yosys, yosys-smtbmc, z3
verif/coverage/run_coverage.sh           # needs verilator
python3 verif/mutation/mutate.py -j 4 --results results_final.json   # hours
bash verif/baseline/run_final.sh <commit>   # final regression of one commit (also run_final_extra.sh)
python3 verif/sigrok/run_sigrok.py       # needs sigrok-cli

# regression baseline: golden manifest of all assembled programs, then the whole local suite
python3 -I verif/golden/check_golden.py  # 54 programs, 684 words, see verif/baseline/BASELINE.md
bash verif/baseline/run_baseline.sh      # RUN_COVERAGE=1 RUN_SIGROK=1 for the slow parts

# assemble a program
python3 model/asm.py programs/uart_tx.asm
```

## Implementation results

Tiny Tapeout / LibreLane run on `main` (commit `cbe93c8`, `9198afd` after the history rewrite, CI run 50306161965, LibreLane
3.1.0rc1), the same design as the approved R1c-g run 49976671319: `gds`, `precheck` and
gate-level tests (10/10) pass; Magic DRC, LVS and antenna checks pass.
Details: [docs/m5_confirm_gds.md](docs/m5_confirm_gds.md), [docs/m5_headroom.md](docs/m5_headroom.md).
`src/config.json` keeps its original comment from the R1c-g experiment ("measurement only"); the setting it
describes is the adopted, frozen configuration. The file is left unchanged because its sha256 is part of the
freeze record ([docs/freeze_report.md](docs/freeze_report.md)).

| Item | Value |
|---|---|
| Process / area | IHP SG13CMOS5L, 8x4 tiles (about 1.0 mm²) |
| Engines | 3, 32 instructions each |
| Utilisation | 41.6 % (38,246 standard cells without fill, 1,719 flip-flops, 1,552 latches, 96 clock gates, wire length 2.47 m) |
| Clock (sign-off) | 30 MHz, all corners (CLOCK_PERIOD 33.333 ns), 0 setup and 0 hold violations in all corners |
| Setup slack at 30 MHz | slow +11.03 ns, typical +12.95 ns, fast +14.10 ns (worst of all paths, post-route STA) |
| Hold slack | slow +0.58 ns, typical +0.27 ns, fast +0.068 ns |
| Fmax estimate (LibreLane) | slow 45.6 MHz, typical 72.2 MHz, fast 110.9 MHz |
| Electrical warnings | max slew / cap / fanout flow warnings (232 / 70 / 61 at the worst corner), no clock nets; analysed per net in [docs/m5_headroom.md](docs/m5_headroom.md) 5.2.12, residual risk retained |

Layout of the frozen design (from the GDS of run 50306161965; every standard cell at its placed
position, coloured by type; `tools/render_layout.py`). The three cyan blocks are the
instruction memories of the three engines, with their row clock gates in yellow.

![Layout](docs/layout.jpg)

## Competition checklist

| The brief asks for | Where it is |
|---|---|
| Public repository, open source | this repository, Apache-2.0 |
| IHP CMOS5L via Tiny Tapeout, 8x4 tiles, `rst_n` to a known state | `info.yaml`, `src/project.v` |
| RTL | `src/` |
| Tests | `test/` (full chip over SPI, also gate level), `verif/` (lockstep, random, formal, coverage, mutation, sigrok, SDF), `model/` |
| Passing GDS and precheck from the Tiny Tapeout flow | final build: CI run 51065049898 on `41ca631` (release `v1.0`), the same design as the freeze evidence of record, run 49976671319; [docs/final_validation.md](docs/final_validation.md), [docs/freeze_report.md](docs/freeze_report.md) |
| Gate-level simulation (recommended) | CI `gl_test` 10/10, plus routed SDF simulation at 3 corners ([docs/verification.md](docs/verification.md)) |
| Architecture and instruction set documentation | [docs/isa.md](docs/isa.md), block diagram above, state machines and data paths in [docs/state_machines.md](docs/state_machines.md) |
| Reprogrammable after fabrication, with the software side | programs are loaded over SPI; assembler `model/asm.py`, host library `host/`, browser playground `playground/` |
| Protocols: UART, SPI, I2C; stretch goals low-speed USB and 10 Mbit Ethernet; suggested JTAG, SWD, PS/2, CAN | UART, SPI (modes 0-3), I2C (100 / 400 kHz) supported; low-speed USB supported; 10 Mbit Ethernet **not supported** (reasons in [Not supported, and why](#not-supported-and-why)); JTAG, SWD, PS/2, CAN supported; 49 protocols in all, with a waveform of each one that drives pins: [docs/waveforms.md](docs/waveforms.md) |
| Example programs | `programs/` (54 programs), `examples/` (runnable scripts), 18 playground examples |
| Write-up of the verification approach | [docs/writeup.md](docs/writeup.md), [docs/verification.md](docs/verification.md) |
| Description of AI tools used and how | [docs/writeup.md](docs/writeup.md) section 9 |
| Program loading by the demo board's microcontroller | MicroPython host library on the RP2350 over the SPI host port: [docs/user_guide.md](docs/user_guide.md) section 4 |
| External parts documented | pull-ups for open-drain protocols (I2C, 1-Wire, PS/2) and bus transceivers (CAN, RS-485, USB): [docs/info.md](docs/info.md) |
| Video or demo (optional) | browser playground; 3-minute explainer video and interactive 3D layout on the [project page](https://hashinisraq.com/competitions/omnibus) |
| Submission form | to be filed when the organizers publish it (deadline Jan 18, 2027, 23:59 AoE) |

## Credits

- Built with the [Tiny Tapeout](https://tinytapeout.com) IHP Verilog template and LibreLane flow.
- OpenCores I2C slave by Steve Fielding (LGPL-2.1) was used locally as an independent test
  device; it is not included in this repository.
- Architecture inspired by RP2040 PIO and TI PRU (see the competition brief).

Author: [Hashin Israq](https://hashinisraq.com) - Apache-2.0.
