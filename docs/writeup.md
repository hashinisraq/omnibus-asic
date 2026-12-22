# Omnibus (programmable protocol emulator): write-up

Entry for the Jane Street protocol emulator ASIC competition. Tiny Tapeout, IHP SG13CMOS5L,
8x4 tiles. Author: Hashin Israq. Repository: this one. License: Apache-2.0.

## 1. The idea

A protocol emulator has to speak protocols that are not known when the chip is made. Fixed
UART, SPI and I2C blocks cannot do that, so this chip has none. It has **3 small programmable
pin engines**. A protocol is a program of 1 to 32 instructions plus a few config fields,
loaded over a 4-wire SPI host port. Each engine runs its own protocol at the same time as
the others, with cycle-exact timing: one instruction per tick, a tick set by a 16.8-bit
fractional divider.

The design question was where to put the line between hardware and software. The rule used:
hardware does what must happen on an exact clock edge, or what would cost a program many
instructions per bit; everything else is software (engine program or host).

## 2. Architecture

![Block diagram](images/architecture.svg)

| Block | What it does | Why it is there |
|---|---|---|
| Engine core | 16-bit ISA, 8 opcodes (`JMP WAIT IN OUT PUSH/PULL MOV SET SYS`), X/Y scratch, 16-bit shift registers, side-set and delay fields | bit timing and framing for any protocol |
| FIFOs | 4-deep TX and RX per engine, autopull / autopush | the host is slow and not real time |
| CRC unit | per engine, polynomial and width 1-16 set by config, snoops the shift path | CRC-8/15/16, parity (width 1), Modbus and SMBus PEC done on the wire |
| Line coder | per engine: NRZ / NRZI / Manchester, bit stuffing and destuffing after N ones or N equal bits, differential output, line-error resync | USB, HDLC, CAN, DALI need these on every bit; in software they cost 10 extra instructions |
| Flags | 8 shared flags, set / clear / wait | engines cooperate (for example a clock engine and a data engine) |
| Timestamp | one shared counter with its own divider; every engine can sample it (`in ts`) | time-tagged capture, events on several engines on one time base |
| Interrupts | sticky per-engine IRQ (`irq` event) and error interrupt, routed to one output pin with set polarity | the host does not need to poll |
| Pin ownership | per-engine output enables masked by host-set ALLOW, release, conflict and denial reporting | engines cannot fight over a pin by mistake |
| Instruction memory | 32 words per engine in latches with one clock gate per row | the flip-flop version left too little routing headroom |
| Pins | 20 engine pins: 5 inputs, 7 outputs, 8 bidirectional with open drain; outputs fed back to the inputs | open-drain buses, and one engine can watch another |
| Host port | SPI target, 32-bit frames, every frame also returns the status | one simple protocol for program load, config, FIFOs and debug |
| Debug | force-execute an instruction, single-step, read PC/X/Y/OSR/ISR/CRC/flags | bring-up and teaching |

The ISA borrows the good ideas of RP2040 PIO (side-set, delay, autopull) and adds what PIO
does not have: the CRC unit, the line coder, a `pin equals line level` jump for coded lines,
and a debug port. Full specification: [isa.md](isa.md).

## 3. Protocols

49 entries in the README table, from UART, SPI (4 modes, controller and target), I2C
(controller, target, SMBus with PEC), SWD, MDIO, JTAG and 1-Wire to USB low speed (TX and RX),
CAN 2.0, HDLC, DMX512, LIN, Modbus RTU, DALI, I2S, DShot, Wiegand, Microwire, infrared (NEC,
RC-5), quadrature, PWM, a logic analyzer, and the Batch C additions (biphase mark, I2S
receive, UART 9-bit multidrop with the address match in the engine, PS/2 host-to-device,
SPI 3-wire, DMX512 receive, a 74HC595 / 74HC165 GPIO expander, Wiegand receive). Several share one program: SWD and MDIO run the
same 14-instruction program; MIDI is the UART program at another baud rate; RC-5 runs on the
NEC programs. That is the point: the hardware is generic, the protocol knowledge lives in the
program and the host.

Three things the chip can do that are worth a look:

- **CRC on the wire.** Modbus RTU: the engine sends the frame and appends the CRC itself
  (`mov osr, ::crc`), no host arithmetic.
- **USB in 14 instructions.** NRZI, bit stuffing and the SE0 end of packet come from the line
  coder, so the program only moves bits.
- **The chip as its own logic analyzer.** Engine 1 samples the pin that engine 0 drives,
  without a wire, and the host decodes the capture (`examples/05_logic_analyzer.py`).

## 4. Verification

The approach: one golden model, everything else checked against it, and the golden model
itself checked against references that share no code with it.

| Layer | Result |
|---|---|
| Golden model vs independent reference devices | 46 tests plus 17 Batch C protocol tests |
| RTL vs model in lockstep, every register and pin compared every clock | 43 tests including the random runs, 0 mismatches (at 3 and 4 engines) |
| Constrained random lockstep (random programs, configs, pins, host traffic) | 100 seeds x 4,000 clocks, 0 mismatches |
| Full chip over the SPI host port, RTL and gate level | 10 tests |
| Formal proofs (k-induction, unbounded): host frame decode, FIFOs, line-coder stuffing, pin ownership, flags, interrupts, timestamp | all proved (formal suite 13 of 14: one equivalence check cannot run on the latch memory, a Yosys `$dlatch` limit, covered by a compensating proof with the memory substituted) |
| Latch instruction memory | phase-accurate proof (BMC and k-induction), 10 of 10 negative controls caught, equivalence with the flip-flop design, routed SDF simulation at 3 corners |
| Code coverage | line 99.1-100 %, branch 100 %, toggle 92.6-95.6 % (final RTL) |
| Mutation testing | final RTL: 183 of 198 valid mutants killed (92.4 %); the 15 survivors pass every formal proof and have no visible effect; 2 test gaps found and closed |
| Independent decoders (sigrok) | 28 of 31 cases; 3 are decoder limits, documented |
| Browser model vs Python model | 521 scenarios (300 random, 100 random host-command, 121 directed), 0 mismatches |

Details: [verification.md](verification.md); the final run of every check on the final commit: [final_validation.md](final_validation.md).

## 5. Silicon results

Frozen implementation (R1c-g, latch instruction memory; CI run 49976671319, confirmed
identical on `main` by run 50306161965): `gds`, precheck, DRC, LVS, antenna and gate-level
tests (10 of 10) pass; 41.6 % utilisation; 30 MHz in all corners with setup slack
+11.03 / +12.95 / +14.10 ns and hold slack +0.58 / +0.27 / +0.068 ns (slow / typ / fast);
Fmax estimate 45.6 / 72.2 / 110.9 MHz. Open items and residual risks, among them the narrow
+68 ps fast-corner hold margin and the max slew / cap / fanout flow warnings, are listed in
[freeze_report.md](freeze_report.md).

## 6. Flexibility, tested honestly

A list of protocols picked by the author shows what the author expected to work. The
[flexibility trial](flexibility_trial.md) removes that choice: 3 protocols are drawn from a
list of 20, published before the draw, with a public random beacon after the design freeze.
Hardware frozen, 4 hours per protocol, the check written before the program, every result
published, failures included.

## 7. Using it

- No hardware: `python3 examples/01_uart_hello.py`, or open the browser playground
  (`playground/dist/playground.html`) and write a program.
- With the chip: any SPI host. The [user guide](user_guide.md) covers an RP2350 board with
  MicroPython, the Python host API and ready-made drivers (UART, SPI, I2C).

## 8. Limits

- 32 instructions per engine and 4-deep FIFOs: long frames need the host to keep up (the
  limits are measured and listed in isa.md §10.10-10.13).
- 30 MHz clock: protocols faster than about 15 Mbit/s per pin are out of reach.
- 3 engines, not 4: 4 did not fit 8x4 tiles with the flip-flop instruction memory; the
  latch memory of the frozen design was chosen for routing headroom, not a 4th engine.
- Analog-level protocols (true differential receivers, current loops) need external parts.

## 9. Use of AI

The author conceived, designed and directed this project and made every engineering
decision. An AI assistant, Claude (Anthropic), was used as a tool throughout the work.

- **Author**: the choice of entry and the concept; the architecture and the split between
  hardware and software; every scope and trade-off decision (engine count, line coder,
  instruction memory, which protocols, what goes in hardware); the verification strategy and
  the acceptance criteria for each milestone; running every flow on his own machines and in
  CI (simulation, formal, coverage, mutation, sigrok, LibreLane / GDS, precheck); debugging
  the physical design and choosing the final implementation; review and approval of every
  change; the board work and the submission.
- **Claude (Anthropic)**: drafts of code and documentation written to the author's
  specifications (RTL, models, protocol programs, tests, scripts, documents), analysis of
  logs and reports supplied by the author, and help with finding bugs. No change was accepted
  without the author's review and a passing regression.

The safeguard against a wrong design and a wrong test that agree: the reference devices in
`model/protocols.py` are written from the protocol specifications and share no code with the
engine model; sigrok decoders are a fully independent third party; the formal proofs and the
mutation testing check the tests themselves.
