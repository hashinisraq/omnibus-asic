<!---
This file is used to generate your project datasheet.
-->

## How it works

Omnibus is a programmable protocol emulator. It has no fixed UART, SPI or I2C block.
Instead it has 3 small pin engines. Each engine runs a protocol as a short program (up to
32 instructions of a 16-bit ISA) loaded by a host over SPI, so a new protocol is new
software, also after fabrication. The 3 engines run at the same time, each with its own
fractional clock divider, 4-deep TX and RX FIFOs, a CRC unit (polynomial and width set by
config) and a line coder (NRZ, NRZI, Manchester, bit stuffing and destuffing).

Shared between the engines: 8 flags for cooperation, a timestamp every engine can sample,
an interrupt output to the host, and per-engine pin ownership (an engine drives only the
output pins it is allowed to). A debug port lets the host single-step an engine,
force-execute an instruction and read its registers.

49 protocols have programs in the repository, among them UART (also 9-bit
multidrop), SPI (all modes, controller and target, 3-wire), I2C and SMBus, 1-Wire, SWD,
JTAG, MDIO, USB low speed, CAN, LIN, DMX512, DALI, I2S, PS/2, Wiegand, infrared, WS2812,
biphase mark, quadrature and a logic analyzer.

Full specification, programs and verification:
https://github.com/hashinisraq/omnibus-asic

## How to test

The host port is an SPI target, mode 0, 32-bit frames: `ui[0]` SCK, `ui[1]` CS_N
(active low), `ui[2]` MOSI, `uo[7]` MISO. Every frame also returns the chip status.

1. Hold `rst_n` low, then release it. Keep CS_N high when idle. Load the programs and
   configuration again after every power-up, reset or deselection of the project (reset
   clears the configuration, and nothing is kept while the project is deselected).
2. For an engine: write its program words, its configuration (clock divider, pin bases,
   shift settings) and enable it. The frame format and the register map are in
   `docs/isa.md` of the repository.
3. Write data into the engine's TX FIFO and read results from its RX FIFO; the protocol
   appears on the engine pins.

The easiest way is the Python host library of the repository (`host/protoemu.py`), which
runs on a PC or on the RP2350 of the demo board with MicroPython, for example:

```python
emu = ProtoEmu(SpiTransport(xfer))
UartTx(emu, 0, tx="uo0", baud=115200).write(b"Hello")
```

The same programs run on the cycle-accurate model and in the browser playground of the
repository, without hardware.

Engine pins: 0 to 4 are `ui[3]` to `ui[7]` (inputs), 5 to 11 are `uo[0]` to `uo[6]`
(outputs), 12 to 19 are `uio[0]` to `uio[7]` (bidirectional, open drain capable). With
interrupt routing on, `uo[6]` is the interrupt output.

## External hardware

None needed for the host port and push-pull protocols. Open-drain buses (I2C, SMBus,
1-Wire, PS/2) need pull-up resistors on the `uio` pins they use. Line levels other than
the chip's I/O voltage (RS-485, CAN, RS-232, USB) need the usual transceivers.
