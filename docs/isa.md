# Protocol Emulator: ISA and host interface specification

Project: `tt_um_hashinisraq_protoemu` · Target: Tiny Tapeout IHP CMOS5L, 8x4 tiles
Status: decisions locked: 16-bit data, 3 engines on silicon (core supports N=1..4), 32-bit host frames.
Golden model: `model/sim.py` is the executable reference for every rule below.

---

## 1. Overview

The chip contains **N programmable engines** (silicon: N = 3; the RTL and model support N = 1..4). Each engine is a tiny
processor that runs a short program (≤ 32 instructions) and controls pins with
cycle-exact timing. Protocols (UART, SPI, I2C, …) are programs, not hardware.

A host (RP2350 on the demo board) talks to the chip over a fixed SPI link to:
load programs, write config registers, push/pull data through FIFOs, and debug.

Design principles:
1. **One instruction = one tick** (plus optional delay). Timing is fully deterministic.
2. **Bit timing comes from a per-engine clock divider**, so programs stay short.
3. **Generic helpers, not protocol blocks** (CRC unit, flags; line coder = stretch).
4. **Observable for verification**: host can read PC/X/Y, single-step, force-execute.

---

## 2. Programmer-visible state (per engine)

| Name | Width | Description |
|---|---|---|
| PC | 5 | Program counter (0–31) |
| X, Y | 16 | Scratch registers / loop counters |
| OSR | 16 | Output shift register (data → pins) |
| ISR | 16 | Input shift register (pins → data) |
| OSR_CNT, ISR_CNT | 5 | Bits shifted out / in since last reload |
| TX FIFO | 4 × 16 | Host → engine |
| RX FIFO | 4 × 16 | Engine → host |
| CRC | 16 | CRC accumulator (helper unit) |
| IMEM | 32 × 16 | Instruction memory |

Shared between engines: **FLAGS[7:0]** (sync between engines, readable by host).

---

## 3. Instruction format (16 bits)

```
 15   13 12        8 7                 0
+-------+-----------+-------------------+
|  OP   |  SD (5)   |    ARGS (8)       |
+-------+-----------+-------------------+
```

- **OP** (3 bits): opcode, see §4
- **SD** (5 bits): side-set + delay, see §5
- **ARGS** (8 bits): opcode-specific

---

## 4. Instructions

| OP | Mnemonic | ARGS layout | Summary |
|---|---|---|---|
| 000 | `JMP` | cond[7:5] addr[4:0] | Conditional jump |
| 001 | `WAIT` | pol[7] src[6:5] idx[4:0] | Stall until condition true |
| 010 | `IN` | src[7:5] count[4:0] | Shift `count` bits from src into ISR |
| 011 | `OUT` | dst[7:5] count[4:0] | Shift `count` bits from OSR to dst |
| 100 | `PUSH`/`PULL` | dir[7] if[6] blk[5] — | Move ISR→RX FIFO / TX FIFO→OSR |
| 101 | `MOV` | dst[7:5] op[4:3] src[2:0] | Copy with optional invert/bit-reverse |
| 110 | `SET` | dst[7:5] data[4:0] | Write 5-bit immediate |
| 111 | `SYS` | sub[7:5] — idx[2:0] | Flags, CRC control |

`count` = 1–16 (encoding 0 means 16; 17–31 are treated as 16).

### 4.1 JMP cond

| cond | Syntax | Jump if |
|---|---|---|
| 000 | (none) | always |
| 001 | `!x` | X == 0 |
| 010 | `x--` | X != 0, then X = X − 1 (decrement always) |
| 011 | `!y` | Y == 0 |
| 100 | `y--` | Y != 0, then Y = Y − 1 |
| 101 | `x!=y` | X != Y |
| 110 | `pin` | JMP_PIN is high; with LINECODE on: JMP_PIN equals the line level (§8.1) |
| 111 | `!osre` | OSR not empty (OSR_CNT < PULL_THRESH), or a TX stuff bit is pending |

### 4.2 WAIT pol, src, idx

| src | Syntax | Waits for |
|---|---|---|
| 00 | `pin n` | pin (IN_BASE + n) == pol |
| 01 | `gpio n` | absolute engine pin n == pol |
| 10 | `flag n` | FLAGS[n] == pol (if pol=1, flag auto-clears on match) |
| 11 | — | reserved |

### 4.3 IN src / OUT dst / MOV / SET operands

| Code | IN src | OUT dst | MOV dst | MOV src | SET dst |
|---|---|---|---|---|---|
| 000 | PINS | PINS | PINS | PINS | PINS |
| 001 | X | X | X | X | X |
| 010 | Y | Y | Y | Y | Y |
| 011 | NULL (zeros) | NULL (discard) | PINDIRS | NULL | — |
| 100 | ISR | PINDIRS | CRC (load) | STATUS | PINDIRS |
| 101 | OSR | PC | PC | ISR | — |
| 110 | CRC | ISR | ISR | OSR | — |
| 111 | TS (timestamp, §9.6) | — | OSR | CRC | — |

MOV op: `00` none, `01` invert (`~`), `10` bit-reverse (`::`), `11` reserved.
STATUS = all ones if TX FIFO empty, else zeros.

### 4.4 PUSH / PULL

- `PUSH [iffull] [block|noblock]` — dir=0. ISR → RX FIFO, ISR cleared.
  `iffull`: only if ISR_CNT ≥ PUSH_THRESH. `block`: stall while RX FIFO full.
- `PULL [ifempty] [block|noblock]` — dir=1. TX FIFO → OSR.
  `ifempty`: only if OSR_CNT ≥ PULL_THRESH. `noblock` on empty FIFO: OSR ← X.

### 4.5 SYS sub-ops

| sub | Syntax | Action |
|---|---|---|
| 000 | `flag set n` | FLAGS[n] = 1 |
| 001 | `flag clr n` | FLAGS[n] = 0 |
| 010 | `crc reset` | CRC = CRC_INIT |
| 011 | `crc on` | CRC snoops shifted bits (OUT or IN, per CRC_CFG) — see §6 CRC pipeline |
| 100 | `crc off` | stop snooping |
| 101 | `irq` | IRQ event: sets the sticky IRQ bit of this engine when it completes (§9.5) |
| 110 | `lc reset [0\|1]` | line coder: line level = idx[0], run count, stuff and Manchester state cleared |
| 111 | — | reserved |

---

## 5. Side-set and delay (SD field)

Config: `SIDE_COUNT` (0–2 pins), `SIDE_OPT` (0/1).

| SIDE_OPT | SD bit usage |
|---|---|
| 0 | top SIDE_COUNT bits = side values, rest = delay |
| 1 | SD[4] = side enable, next SIDE_COUNT bits = side values, rest = delay |

Examples: SIDE_COUNT=0 → delay 0–31. SIDE_COUNT=1, OPT=1 → delay 0–7.
Side-set pins update **when the instruction issues**, even if it then stalls.
Delay ticks start **after** a stall resolves.

Assembler syntax: `OUT pins, 1  side 0 [3]`

---

## 6. Execution model

- Engine advances only on its **tick**: fractional clock divider
  `tick_rate = f_clk / (CLKDIV_INT + CLKDIV_FRAC/256)`.
- Each instruction takes **1 + delay** ticks unless stalled.
- Stalls: `WAIT`, blocking `PUSH`/`PULL`, autopull with empty FIFO, autopush with full FIFO.
- **Wrap**: after executing the instruction at WRAP_TOP, PC ← WRAP_BOTTOM (zero cost).
- **Autopull/autopush**: when enabled, OSR refills / ISR flushes automatically at threshold.
- Pin conflicts: if two engines drive the same pin, the higher-numbered engine wins.
- Inputs pass through a 2-flop synchronizer (2-cycle latency, documented in timing).
- **CRC pipeline**: bits fed by an OUT/IN are absorbed into the CRC on the **next
  clock**. An instruction that reads CRC (`MOV`/`IN` from CRC) sees the value before
  that clock's update, so at CLKDIV=1 leave one instruction between the last feeding
  instruction and the CRC read. `crc reset` / `MOV crc, …` override a pending update.
  (Removes the 16-step CRC chain from the execute critical path.)

---

## 7. Config registers (per engine, 16-bit, written by host)

| Addr | Name | Fields |
|---|---|---|
| 0x0 | CLKDIV_INT | [15:0] integer divider (0 = 65536) |
| 0x1 | CLKDIV_FRAC | [7:0] fractional part /256 |
| 0x2 | PINCTRL0 | OUT_BASE[4:0] OUT_COUNT[9:5] IN_BASE[14:10] |
| 0x3 | PINCTRL1 | SET_BASE[4:0] SET_COUNT[7:5] SIDE_BASE[12:8] SIDE_COUNT[14:13] SIDE_OPT[15] |
| 0x4 | EXECCTRL | JMP_PIN[4:0] OUT_SHR[5] IN_SHR[6] AUTOPULL[7] AUTOPUSH[8] SIDE_PINDIR[9] |
| 0x5 | THRESH | PULL_THRESH[4:0] PUSH_THRESH[9:5] |
| 0x6 | WRAP | WRAP_BOTTOM[4:0] WRAP_TOP[9:5] |
| 0x7 | CRC_POLY | [15:0] polynomial (normal form) |
| 0x8 | CRC_INIT | [15:0] initial value |
| 0x9 | CRC_CFG | WIDTH[4:0] (1–16) REFLECT[5] SNOOP_SRC[6] (0=OUT, 1=IN) |
| 0xA | LINECODE | MODE[1:0] (0 off, 1 NRZ, 2 NRZI, 3 Manchester) STUFF_N[5:2] (0 = no stuffing) STUFF_ANY[6] LC_DIFF[7] (§8.1) |
| 0xB | ALLOW | [14:0] bit k = the engine may own pin 5+k effectively (§9.4); reset 0x7FFF; [15] not stored |

OUT_SHR / IN_SHR: 1 = shift right (LSB first), 0 = shift left (MSB first).

---

## 8. Pin map (engine pin index → chip pin)

| Engine pin | Chip pin | Direction |
|---|---|---|
| 0–4 | ui[3]–ui[7] | input only |
| 5–11 | uo[0]–uo[6] | output only |
| 12–19 | uio[0]–uio[7] | bidirectional (open-drain capable via PINDIRS) |
| — | ui[0..2], uo[7] | reserved: host SPI (SCK, CS_N, MOSI, MISO) |

### 8.1 Line coder (LINECODE register)

A small encoder/decoder between the shift registers and the pins, per engine. It only acts
on `OUT pins, 1` and `IN pins, 1`; every other instruction is unchanged, and MODE 0 is the
original behaviour.

| MODE | `OUT pins, 1` drives | `IN pins, 1` returns |
|---|---|---|
| 1 NRZ | the bit | the pin |
| 2 NRZI | toggles the line on 0, holds on 1 (USB convention) | 1 if the pin equals the last sample, else 0 |
| 3 Manchester | two OUTs per bit: first half = ~bit, second half = bit (IEEE 802.3) | two INs per bit: bit = second-half sample |

- **Bit stuffing** (MODE 1, 2; STUFF_N ≠ 0). STUFF_ANY 0: after STUFF_N consecutive 1s a 0
  is inserted (USB 6, HDLC 5). STUFF_ANY 1: after STUFF_N equal bits the complement is
  inserted (CAN 5). The count covers data bits since `lc reset`.
- **Slip.** A stuff bit (TX inserts, RX removes) and a Manchester first half execute the
  instruction normally (pins, delay, PC) but consume no data: OSR / ISR, their counters and
  the CRC are unchanged. So loops should end on FIFO / OSR state (`jmp !osre`,
  `mov x, status`), not on X / Y counts; `jmp !osre` also stays true while a stuff bit is
  pending, so the last stuff bit is never lost.
- **LC_DIFF**: OUT drives OUT_BASE = level and OUT_BASE + 1 = ~level (USB D+ / D-).
- **RX line error**: a stuff bit with the wrong value (HDLC flag or abort, CAN end of frame,
  USB idle after EOP) or a Manchester half pair without a transition sets IRQ, clears the
  ISR (drops the partial word) and continues at WRAP_BOTTOM, where the program re-syncs.
- **`jmp pin`** with MODE ≠ 0 is true when JMP_PIN equals the line level: on TX, the bus
  matches what this engine drives; on RX, no edge since the last sample.
- `lc reset [level]` (SYS 110) starts a frame: line level, run count and Manchester phase.
- Area: about 11K µm² for 3 engines (370.6K vs 359.3K µm² synthesized).

---

## 9. Host interface (SPI target, mode 0, 32-bit frames, MSB first)

```
 31  28 27  24 23     16 15             0
+------+------+---------+----------------+
| CMD  | ENG  |  ADDR   |     DATA       |
+------+------+---------+----------------+
```

| CMD | Name | Action |
|---|---|---|
| 0x0 | NOP | no operation (use it to collect read data) |
| 0x1 | WR_IMEM | IMEM[ENG][ADDR] = DATA |
| 0x2 | WR_CFG | CFG[ENG][ADDR[3:0]] = DATA (0..11, 11 = ALLOW; 12..15 BAD_CMD) |
| 0x3 | WR_TXF | push DATA into TX FIFO of ENG (refused when full: ERR.TXF_OVF) |
| 0x4 | RD_RXF | pop RX FIFO of ENG (returned on next frame; empty: 0 and ERR.RXF_UDF) |
| 0x5 | RD_STATUS | [3:0] TX FIFO full, [7:4] RX FIFO not empty, [11:8] IRQ (per engine), [12] ERR_ANY, [13] IRQ_OUT (§9.5, before polarity) |
| 0x6 | CTRL | DATA[3:0] enable mask, [7:4] restart (PC←0, clear state; pins kept), [10:8] release pins of engines 0..2 (§9.4) |
| 0x7 | EXEC | force-execute DATA as one instruction on ENG (debug; only while disabled, else BAD_CMD) |
| 0x8 | STEP | advance ENG by one instruction while disabled (debug; while enabled: BAD_CMD) |
| 0x9 | RD_DBG | ADDR[3:0] 0=PC, 1=X, 2=Y, 3=OSR, 4=ISR, 5=CRC, 6=FLAGS, 7=raw value ownership (pins 5..19 in [14:0]), 8=raw OE ownership (pins 12..19 in [7:0]); 9..15 BAD_CMD |
| 0xA | WR_GLB | write global register ADDR[3:0] (table below) |
| 0xB | RD_GLB | read global register ADDR[3:0] (returned on next frame) |
| 0xC..0xF | - | invalid: BAD_CMD |

EXEC / STEP to an **enabled** engine break the host rule: they set BAD_CMD and still execute
in that cycle (EXEC: the given instruction, PC not advanced unless it jumps; STEP: the next
instruction, delay counter cleared first). Divider semantics in that cycle:

- The fractional divider accumulator advances exactly as in any enabled cycle
  (`acc += 256`, and when it reaches the divisor, `acc -= divisor`). So the divider phase is
  unchanged: every later ordinary tick falls in the same cycle as it would without the host
  command.
- If the divider reaches its terminal count in that cycle, the ordinary tick of that cycle is
  **consumed** by the host command: no program instruction issues and the delay counter is
  not decremented in that cycle. The program therefore runs one tick later than it would have
  (that tick's work is lost), while the tick grid itself does not move.
- If the divider does not reach terminal count, only the host command executes; nothing else
  changes.

Engine commands (WR_IMEM, WR_CFG, WR_TXF, RD_RXF, EXEC, STEP, RD_DBG) to an engine that
does not exist set BAD_CMD and do nothing (reads return 0). Bad commands never change state
other than ERR. ADDR bits above the ones a command decodes are ignored (aliases).

Global registers (WR_GLB / RD_GLB):

| ADDR | Name | Access | Notes |
|---|---|---|---|
| 0 | TS | R | 16-bit timestamp (§9.6), the pre-edge value of the cycle the command executes; a write is BAD_CMD |
| 1 | TS_DIV | R/W | [7:0] timestamp prescaler (§9.6); a write clears TS and the prescaler; [15:8] read 0, writes ignored (no BAD_CMD) |
| 2 | FLAGS | R, W1S | read FLAGS; write 1 to set flags |
| 3 | FLAGS | R, W1C | read FLAGS; write 1 to clear flags |
| 4 | ERR | R, W1C | sticky error bits, below |
| 5 | PIN_CONFLICT | R, W1C | bit k = pin 5+k had 2+ effective owners (§9.4); sticky |
| 6 | IRQ | R, W1C | [2:0] sticky IRQ of engines 0..2 (§9.5); write 1 to clear; [15:3] read 0 |
| 7 | IRQ_CFG | R/W | [2:0] engine mask, [3] ERR_EN, [4] PIN_EN, [5] POL (§9.5); [15:6] read 0, writes ignored |
| 8 | TX_LEVEL | R | TX FIFO levels: engine e in bits [4e+2:4e]; a write is BAD_CMD |
| 9 | RX_LEVEL | R | RX FIFO levels, same layout; a write is BAD_CMD |
| 10..15 | - | - | reserved: reads 0, any access is BAD_CMD |

Flag priority in one cycle: the host FLAGS write applies first, then engine flag writes in
engine order (the highest engine wins), so an engine's set or clear of the same flag wins
over the host's.

ERR bits (engines 0..2): [2:0] TXF_OVF (host TX push refused, FIFO full), [3] SPI_ABORT
(CS_N rose after 1..31 bits), [6:4] RXF_UDF (host RX pop of an empty FIFO), [7] BAD_CMD,
[10:8] PUSH_DROP (noblock PUSH dropped a word; not reported if the engine is restarted in
that cycle), [11] CONFLICT_ANY (read-only: OR of PIN_CONFLICT; cleared by clearing
PIN_CONFLICT), [14:12] PIN_DENIED (engine drove a pin outside its ALLOW, §9.4), [15] reserved.
Bits are sticky and write-one-to-clear; an error event in the same cycle as the clear wins.
ERR_ANY (status bit 12) is the OR of bits [14:0].

MISO during each frame: `[31:16]` read data of the **previous** frame's transaction,
`[15:0]` status snapshot taken when CS_N falls (same layout as RD_STATUS).

A frame cut short by CS_N after 1..31 bits is discarded and sets ERR.SPI_ABORT.

**Timing** (T = chip clock period; SCK, CS_N and MOSI pass 2-3 flop synchronizers, an edge
is acted on 2-3 clocks after it arrives; derivation and formal plan in the frozen spec):

| Parameter | Requirement | At 30 MHz (T = 33.33 ns) |
|---|---|---|
| SCK high time | ≥ 3T + t_dcd | ≥ 105 ns |
| SCK low time | ≥ 4T + T_IO + t_su | ≥ 168.3 ns |
| CS_N fall → first SCK rise (CS setup) | ≥ 6T | ≥ 200 ns |
| Last SCK rise → CS_N rise (CS hold) | ≥ 3T | ≥ 100 ns |
| CS_N high between frames | ≥ 4T | ≥ 133 ns |
| MOSI | stable from the SCK rise until ≥ 2T + t_ap after it | covered by driving MOSI on the falling edge |

T_IO = SCK input path + MISO clock-to-Q + MISO output path + board delay (budget 30 ns until
measured on the hardened design); t_su = host MISO setup (budget 5 ns); t_dcd = rise/fall
delay mismatch of the SCK input path (budget 5 ns); t_ap = synchronizer aperture (must be
< T). Recommended SCK: **2.5 MHz at 50 % duty** (H = L = 200 ns, valid for T_IO up to
61.7 ns). 3 MHz is only allowed when the SCK low time still meets 4T + T_IO + t_su with the
measured T_IO, which a 50 % duty cycle does not (166.7 ns < 168.3 ns).

### 9.4 Pin ownership

Each engine has raw ownership bits for the value and for the output enable (OE) of every
pin, and the values it last drove. A **drive event** is one of: a side-set (applied whenever
an instruction is presented on a tick, also when that instruction then stalls; a stalled
instruction is presented again, and side-sets again, on every tick until it completes), or
the instruction's own pin write when it completes (SET, OUT, MOV to pins / pindirs, the line
coder). A drive event sets the raw ownership of the driven pins and stores the values.

| Event | Effect |
|---|---|
| Reset | Clears every ownership bit and stored value, PIN_CONFLICT and ERR; ALLOW = 0x7FFF |
| Restart (CTRL[7:4]) | No change to ownership or stored values: pins hold their level |
| Release (CTRL[10:8], engines 0..2) | Clears that engine's raw value and OE ownership and stored values on all 20 pins. Wins over a drive by the same engine in the same cycle. Can be combined with restart and enable changes in one CTRL write |
| ALLOW write (cfg 11) | Takes effect the next cycle. Changes no raw state and never sets PIN_DENIED. A revoked pin falls back to the next lower engine that effectively owns it, else 0 (uo) / high-Z (uio); granting it again shows the stored value without a new drive |

- **Effective ownership** = raw ownership AND ALLOW bit (pin 5+k = ALLOW[k]). Pins 0..4 are
  inputs only: never effectively owned, never denied.
- **Resolution**: the pin value comes from the highest engine that effectively owns the
  value, the OE from the highest engine that effectively owns the OE, independently. One
  engine owning the value and another the OE is legal and not a conflict.
- **PIN_CONFLICT[k]** (pin 5+k) is set when 2+ engines effectively own the value of pin 5+k
  (pins 5..19), or 2+ engines effectively own the OE of a pin 12..19 (OE has no effect on the
  output-only pins 5..11 and is ignored there). The condition is computed from registered
  ownership and ALLOW, so a conflict caused at clock edge t is latched at edge t+1. Sticky,
  W1C; a conflict still present wins over the clear (the bit sets again at the next edge).
  An ALLOW write that grants a pin to a second raw owner creates a conflict without any
  drive: ALLOW changes at edge t, PIN_CONFLICT is set at edge t+1.
- **PIN_DENIED[e]** (ERR[12+e]) is set on every drive event of engine e that includes a pin
  5..19 outside its ALLOW (value or OE drive), including the side-set of a stalled
  instruction (set again on each retry). Raw ownership and the stored value are still
  updated. A stale ownership bit or an ALLOW write never sets it. Restart and release of the
  same engine in the same cycle do not suppress it; release still wins for the raw state
  (ownership and stored values end up cleared).
- **RD_DBG 7 / 8** return raw ownership, not masked by ALLOW: 7 = value ownership of pins
  5..19 in [14:0], 8 = OE ownership of pins 12..19 in [7:0]. Effective ownership = this AND
  the ALLOW value the host wrote.
- Pin outputs are combinational from registered state and are not guaranteed glitch-free;
  reassign pins (ALLOW, release) only while the bus is idle or the device ignores the line.
  Handover: grant the new engine, revoke the old one, then clear PIN_CONFLICT.
- With IRQ routing on (IRQ_CFG.PIN_EN, §9.5) pin 11 has no effective owner: ALLOW bit 6 is
  treated as 0 for every engine, and an engine drive of pin 11 sets PIN_DENIED even when
  its ALLOW bit 6 is 1.

### 9.5 Interrupts

Each engine has a sticky IRQ bit `irq[e]` in the core, shown in RD_STATUS [11:8] (all
engines) and in global register IRQ [2:0] (engines 0..2).

| Event (cycle t, takes effect at the edge ending t) | Effect on `irq[e]` |
|---|---|
| IRQ event of engine e: `SYS irq`, a line-coder stuff error, a Manchester violation, when the instruction completes (a stalled instruction raises nothing until it completes) | set |
| Restart of engine e (CTRL[4+e]) | cleared; an IRQ event of that engine in the same cycle is cancelled with the rest of the engine's work (§6) |
| WR_GLB IRQ with DATA[e] = 1 (engines 0..2) | cleared, unless an IRQ event of engine e happens in the same cycle: **set wins over W1C** |
| WR_GLB IRQ with DATA[e] = 0 | no change to `irq[e]` (a W1C of one engine never touches another) |
| Reset | cleared |

Engine 3 (non-silicon builds with N = 4) has `irq[3]` in RD_STATUS [11] only: not in IRQ,
not maskable, cleared by restart.

**IRQ_CFG** (global register 7, reset 0; a write takes effect at the next edge; restart
does not change it): [2:0] MASK, [3] ERR_EN, [4] PIN_EN, [5] POL.

**IRQ_OUT** is a register. At every edge:
`IRQ_OUT <= |(irq[2:0] & MASK) | (ERR_EN & ERR_ANY)`, computed from the values before that
edge (`irq`, IRQ_CFG and ERR as they read in that cycle). So an IRQ event at edge t sets
`irq` at t and IRQ_OUT at t+1; a W1C or a mask change at edge t shows on IRQ_OUT at t+1.
RD_STATUS bit 13 (and the MISO status word) is IRQ_OUT, before polarity.

**Pin 11 routing** (PIN_EN = 1, using the registered IRQ_CFG):
- The pad (`uo_out[6]`) and the engines' input view of pin 11 (through the usual 2-flop
  synchronizer) are `IRQ_OUT XOR POL` (POL = 1: active low). So an IRQ event at edge t is on
  the pad from edge t+1, and an engine reading pin 11 sees it from edge t+3.
- Effective ownership of pin 11 is off for every engine (ALLOW bit 6 treated as 0). Pin 11
  can therefore not take part in a new PIN_CONFLICT; a PIN_CONFLICT bit latched before
  routing was turned on stays until cleared.
- An engine drive of pin 11 sets that engine's PIN_DENIED (even with ALLOW bit 6 = 1). Raw
  ownership and the stored value are still updated, as for any denied drive.
- RD_DBG 7 / 8 still return raw ownership.
- Turning routing off restores the normal resolution at the next edge: the stored value of
  the highest effective owner, with no new drive; a pin-11 conflict, if present, is latched
  one edge later.

With IRQ_CFG = 0 (reset) everything behaves as without §9.5, except that `irq` can be
cleared by W1C. Turning routing on while an engine still drives pin 11 sets PIN_DENIED, and
with ERR_EN that raises IRQ_OUT at once. Procedure: release the engine or revoke its ALLOW
bit 6, clear ERR, then set PIN_EN.

**Physical handover note** (between clock edges; the cycle behaviour above is exact and is
not changed by this note). The pin-11 pad selects between the routed value
R = IRQ_OUT XOR POL and the engine value E (pin 11 of the highest engine with raw ownership
and ALLOW bit 6; 0 when no engine owns it); PIN_EN is the select. The implementation adds the
consensus term R AND E to the selection, so:
- select changes with R and E stable and equal: no pad pulse;
- select changes with R and E stable and different: exactly one pad transition;
- select changes in the same cycle as R (one write that changes PIN_EN and POL together, or
  IRQ_OUT changing at that edge) or as E (an engine changing pin 11 at that edge): correct at
  the cycle level, but the pad can show a pulse shorter than one clock.

Pulse-free handover with the existing controls:
- Entering: (1) with PIN_EN = 0, write POL (and MASK, ERR_EN) in its own write; (2) keep
  IRQ_OUT stable: the IRQ bits are sticky, so IRQ_OUT = 1 stays 1 until a W1C or a mask
  change; IRQ_OUT = 0 stays 0 while every enabled source is quiet, or with MASK = 0 and
  ERR_EN = 0 (sources can be enabled after the handover: IRQ_OUT then changes alone, a single
  pad transition); (3) let the engine that owns pin 11 drive E = R and hold it (a program that
  keeps pin 11 constant, or a stopped engine), or own nothing on pin 11 when R = 0; (4) write
  IRQ_CFG changing only PIN_EN.
- Leaving: (1) keep IRQ_OUT stable as above; (2) let the engine drive E = R (the current pad
  value) and hold it; while routed this drive sets PIN_DENIED, clear it afterwards; (3) write
  IRQ_CFG changing only PIN_EN (POL unchanged).

Limits: the host cannot observe the cycle at which a running engine program changes pin 11,
and cannot make an enabled IRQ source quiet. The procedure is therefore guaranteed only when
the engine holds pin 11 constant around the handover and the sources that could change
IRQ_OUT are masked or quiet; otherwise the handover is correct at the cycle level and a
sub-clock pulse is possible. The gate-level SDF runs of the routed design (fast, typical,
slow) cover these cases (docs/m3_report.md); no claim is made outside the tested conditions.

---

### 9.6 Timestamp

One global free-running counter, shared by all engines and the host.

| State | Width | Reset | Notes |
|---|---|---|---|
| TS | 16 | 0 | timestamp; wraps 0xFFFF -> 0, no flag |
| presc | 8 | 0 | internal prescaler, not readable |
| TS_DIV | 8 | 0 | global register 1 |

Every clock, in this order of priority:
1. a host `WR_GLB 1` in this cycle: `TS <- 0`, `presc <- 0`, `TS_DIV <- data[7:0]` (the write
   wins over a tick in the same cycle);
2. else if `presc == TS_DIV`: `TS <- TS + 1` (mod 2^16), `presc <- 0`;
3. else `presc <- presc + 1`.

So TS advances once every `TS_DIV + 1` clocks: 33.3 ns to 8.53 µs at 30 MHz; a full wrap takes
2.18 ms to 559 ms. After a `TS_DIV` write at edge t, TS = 0 and the first increment comes
`TS_DIV + 1` clocks later. Reset clears all three. Engine restart, release, CTRL, EXEC, STEP
and every host command other than `WR_GLB 1` leave them on their sequence.

Host access: `RD_GLB 0` returns the pre-edge TS of the cycle in which the command executes;
`WR_GLB 0` is BAD_CMD; `RD_GLB 1` returns `{8'h0, TS_DIV}`.

Engines: `in ts, n` (IN source 7, `0x40E0` for n = 16) shifts `TS[n-1:0]` into ISR under the
normal IN rules (IN_SHR, autopush, PUSH_THRESH, CRC snoop with CRC_SNOOP_IN). It is never
line-coded (only `in pins, 1` is). Every engine reads the same TS.
- The sample is the pre-edge TS of the cycle in which the `in ts` **completes**. An `in ts`
  that stalls (autopush with a full RX FIFO) samples on the retry that completes, not on the
  first attempt.
- `in ts` through EXEC (engine disabled) samples TS in the EXEC cycle.
- An `in ts` in the cycle of a `TS_DIV` write reads the old TS (pre-edge).

Derived verification bound (informative; not frozen text). The frozen latency-bound wording
(§4 of the frozen spec) and the definition of its test case T_TS_FRAC are not in this
repository; they are OPEN (docs/m4_report.md). The bound below adds no behaviour: it follows
from the rules above and is what the timestamp tests check.

Scope: a program `wait 1 pin k` followed directly by `in ts, n`, with no delay on either, on an
enabled engine whose `wait` is already waiting (pin low) when the edge arrives, and with no
CTRL, restart or release during the window. D = CLKDIV_INT + CLKDIV_FRAC/256 cycles per tick.
The input edge is registered at the pin at clock edge e.

Derivation:
1. Synchronizer (§6): the engine sees the new level from cycle e + 2.
2. Divider phase (§6): consecutive ticks are `floor(D)` or `ceil(D)` cycles apart, so the first
   tick at or after cycle e + 2, where `wait` is satisfied, comes 0 to `ceil(D) - 1` cycles
   later, depending on the divider phase.
3. Capture semantics (above): `in ts` executes on the next tick, `floor(D)` to `ceil(D)` cycles
   after that, and samples the pre-edge TS of that cycle.

So the capture cycle c lies in `[e + 2 + floor(D), e + 1 + 2*ceil(D)]`, and the captured value
is TS(c). At integer D the bound is `[e + 2 + D, e + 1 + 2D]` and both ends are reached over
the divider phase. Two engines with the same D that were restarted and enabled by one CTRL
write have the same tick phase and capture the same value.

Stalls: the bound applies only when the `in ts` does not stall. If it stalls (autopush with a
full RX FIFO), the upper end does not apply; the capture is the pre-edge TS of the cycle of the
retry that completes, by the capture rule above, and is checked against that cycle, not against
the bound.

## 10. Example programs

### 10.1 UART TX (8N1)

Config: CLKDIV = f_clk / (8 × baud) → 30 MHz / (8 × 115200) = 32.55
SIDE_COUNT=1, SIDE_OPT=1, SIDE_BASE = OUT_BASE = TX pin, OUT_SHR=1 (LSB first)

```
.side_set 1 opt
.wrap_target
    PULL  block      side 1 [7]   ; stop bit / idle high, get byte
    SET   x, 7       side 0 [7]   ; start bit, 8 ticks
bitloop:
    OUT   pins, 1                 ; data bit
    JMP   x--, bitloop      [6]   ; 1 + 7 = 8 ticks per bit
.wrap
```

### 10.2 SPI controller, mode 0 (full duplex, 8-bit)

Config: SIDE_COUNT=1 (SCK), OUT_BASE=MOSI, IN_BASE=MISO,
AUTOPULL=1, AUTOPUSH=1, PULL_THRESH=PUSH_THRESH=8, OUT_SHR=IN_SHR=0 (MSB first)

```
.side_set 1
.wrap_target
    OUT   pins, 1   side 0 [1]    ; MOSI changes while SCK low
    IN    pins, 1   side 1 [1]    ; SCK rises, sample MISO
.wrap
```

SCK = tick_rate / 4. CS handled by a second engine or a SET wrapper (v0.2).

### 10.3 UART RX (8N1, 8x oversampling) — `programs/uart_rx.asm`

10 instructions. Samples mid-bit, checks the stop bit with `JMP pin`, drops a bad
frame and raises the host IRQ on a framing error, then resynchronizes on the idle line.

### 10.4 I2C controller — `programs/i2c_controller.asm`

23 instructions, byte level, open-drain through PINDIRS (`SET pins, 0` once; dir 1 =
pull low). One TX word per byte: `[15]` START/repeated START, `[14]` STOP,
`[13:6]` byte (0xFF to read), `[5]` 9th bit (1 = release for target ACK / NACK,
0 = controller ACK). One RX word per byte: `[8:1]` sampled SDA, `[0]` 9th bit
(0 = ACK). Every SCL release waits on `WAIT 1 gpio SCL`, so clock stretching works.
SCL period = 18 ticks (100 kHz at 30 MHz: CLKDIV = 16.67).

Verified against two independent targets:
- a behavioral I2C target (model/protocols.py), in the model and in RTL lockstep:
  write, register-pointer set, repeated-START read with ACK/NACK, wrong-address NACK,
  25-cycle clock stretching;
- a third-party RTL I2C target (OpenCores `i2cSlave`, local check: not redistributed, harness in verif/i2c_rtl), with the program
  loaded over the host SPI exactly as on the demo board: 3-byte write, 4-byte
  auto-increment read with repeated START and final NACK, wrong-address NACK.

---

### 10.5 SPI controller, modes 0–3, with chip select — `programs/spi_mode{0..3}_cs.asm`

12 instructions; the four files differ only in side-set (SCK) levels. TX word:
`[15:8]` byte, `[0]` = last byte (raise CS after it). RX word: `[7:0]` byte received.
SCK = tick_rate / 4, SCK returns to its CPOL idle level between bytes.

### 10.6 JTAG — `programs/jtag.asm` (2 instructions)

Generic TMS/TDI/TDO shifter: each TX word = 8 TCK cycles (`bit 2k` = TDI, `bit 2k+1` =
TMS), each RX word = 16 TDO samples. The host builds TAP state moves in software.
Verified by reading the IDCODE of an IEEE 1149.1 TAP model (all 16 states).
This is a protocol the hardware was **not** designed for: it reuses the same
OUT/IN/side-set mechanics as SPI.

### 10.7 WS2812 / NeoPixel — `programs/ws2812.asm` (4 instructions)

800 kHz single-wire LED protocol: bit = 10 ticks ('1' = 7 high, '0' = 2 high) at
8 MHz ticks, i.e. CLKDIV = 3.75 at 30 MHz (fractional divider). One TX word per color
byte; an empty FIFO holds the line low, which latches the LEDs.

### 10.8 Batch A programs

- **`bidir_shift.asm` (SWD and MDIO, 14 instructions).** Generic clocked bidirectional
  shifter. The host sends segments: a header word (`[0]` write/read, `[5:1]` bit count - 1)
  followed by data words for writes; each read segment returns one RX word with the bits in
  `[15:16-n]`. SWD (request, turnaround, ACK, data, parity) and MDIO clause 22 (preamble,
  ST/OP/PHYAD/REGAD, turnaround, data) are both built from these segments by the host.
- **`ps2_rx.asm` (11).** Follows the device clock. Odd parity is checked by the CRC unit in
  1-bit mode (`CRC_WIDTH=1`, `CRC_POLY=1`): the XOR of all 11 frame bits must be 0.
- **`onewire.asm` (27).** 2 µs tick. Ops: reset + presence, write byte (sent inverted, so a
  `1` bit holds the line low via `OUT pindirs`), read byte. The CRC unit (Dallas CRC-8,
  `CRC_POLY=0x31`) snoops read bits and is cleared on each bus reset; the CRC over a ROM code
  including its CRC byte is 0.
- **`spi_target.asm` (14).** Mode 0, follows SCK (SCK <= f_clk / 12), CS_N aborts a byte,
  replies from the TX FIFO (0xFF when empty).
- **`ir_tx.asm` (9) and `pulse_capture.asm` (13).** Mark/space words with a 38 kHz, 1/3-duty
  carrier; the capture program measures low/high lengths, which the host decodes (NEC).
- **`manchester_tx.asm` / `manchester_rx.asm` (6 + 6).** IEEE 802.3 convention, 8-tick half
  bits. The receiver locks on mid-bit edges and skips boundary edges by waiting 3/4 bit.
- **UART variants.** `uart_tx_parity.asm` / `uart_rx_parity.asm` use the CRC unit as a
  parity generator / checker (`CRC_INIT` 0 = even, 1 = odd). `uart_tx_rs485.asm` drives a
  DE pin one bit before the first start bit until one bit after the last stop bit.

### 10.9 Batch B programs

- **`i2c_controller_pec.asm` (SMBus, 32 instructions).** The I2C controller with a 3-bit
  flag header (`[15]` START, `[14]` STOP, `[13]` reset PEC). `CRC_POLY=0x07`, `CRC_WIDTH=8`,
  `CRC_SNOOP_IN=1`: the CRC unit snoops the 8 data bits of each byte in both directions;
  `crc off` / `crc on` around the 9th-bit `IN` keeps ACK bits out. Write: after the last data
  byte the host reads `RD_DBG 5` and sends it as the PEC byte. Read: after the received PEC
  byte `RD_DBG 5` is 0 when the PEC is correct.
- **`i2c_target.asm` (32).** Waits for SCL, samples SDA at the rising edge and polls SDA while
  SCL is high: a change means START (0xFFFE) or STOP (0xFFFF) and is pushed with
  `push noblock`. After 8 bits the engine pushes the byte, holds SCL low (`side 1`) and waits
  in `pull block` for the host reply (`[0]` ACK, `[8:1]` next byte to send, inverted, bit 7
  first). Address match and the register map are host software. The first byte after a
  0xFFFF/0xFFFE marker is the address byte.
- **`usb_ls_tx.asm` (24).** 8 ticks per bit (`CLKDIV` 2.5 at 30 MHz = 12 MHz tick). A 0 bit
  toggles D+/D- with `mov pins, ~pins`; Y counts consecutive 1s and inserts a stuffed 0 after
  six. When the TX FIFO is empty at a byte boundary the engine sends EOP (SE0 two bits, J one
  bit). The host sends SYNC, PID, data and CRC16 as bytes.
- **`can_tx.asm` (24) and `can_rx.asm` (12).** 10 ticks per bit, sample point 70 %
  (`CLKDIV` 6 = 500 kbit/s at 30 MHz). TX drives each bit, samples RXD at the sample point
  and stops at the first mismatch (lost arbitration or bit error, RX word = bits remaining),
  releases the bus in the ACK slot and reports ACK / no ACK, then waits 11+ recessive bits.
  The monitor hard-syncs on SOF, re-syncs on every recessive-to-dominant edge and pushes the
  raw sampled bit stream, 16 bits per word.

### 10.10 Limits of the Batch B programs

- **CAN**: stuffing and CRC-15 are done by the host. With 16-bit X/Y and no third scratch
  register a program cannot count frame bits and a run length and keep the next bit at the
  same time in 32 instructions. Not implemented: error frames, error counters, automatic
  retransmission, the stuff-error check, extended (29-bit) IDs in the decoder (the TX program
  itself is ID-length agnostic), and a full CAN receiver that ACKs (the monitor is listen-only).
  An external CAN transceiver is needed.
- **USB**: low speed only, CRC16 by the host. `usb_ls_tx.asm` does stuffing in software;
  with the line coder (§8.1) `usb_ls_tx_lc.asm` and the receiver `usb_ls_rx.asm` do it in
  hardware (§10.11).
- **I2C target**: 7-bit addresses, SCL is stretched for every byte while the host replies
  (host latency sets the throughput); no 10-bit addressing or general call in the engine
  (the host can implement both).
- **SMBus**: PEC only; ARP and alert are host software.

### 10.11 Line coder programs

- **`usb_ls_tx_lc.asm` (14) / `usb_ls_rx.asm` (7).** NRZI and stuffing in hardware; the TX
  program only moves bits and makes the EOP (24 instructions with stuffing in software).
  RX: SYNC edge sets the timing, the idle J after EOP is a stuff error that ends the packet
  (marker 0xFFFF). Tested TX to RX on the chip and against the independent decoder.
- **`hdlc_tx.asm` (21) / `hdlc_rx.asm` (7).** Flags by SET (never stuffed), zero insertion
  and deletion by the line coder, flag detection by the RX stuff error. FCS-16 by the host.
- **`can_rx_lc.asm` (7).** Destuffed CAN monitor: the host gets SOF to CRC without stuff
  bits; end of frame is the stuff error at the sixth recessive bit.
- **`manchester_tx_lc.asm` (1).** One instruction; half bit = 1 + delay ticks, so up to
  f_clk / 2 bit/s.

Limits: no per-bit clock recovery in these RX programs yet (timing from the first edge, as
for crystal-timed links over one packet); CRC append in hardware is still a program task;
a continuous stream is limited by the host link (about 1 Mbit/s of payload through the
FIFOs at 30 MHz).

### 10.12 Phase 3 programs

| Program | Instr. | Notes |
|---|---|---|
| `dmx512_tx.asm` | 17 | tick 1 us: BREAK 96 us, MAB 12 us, 8N2 slots; a packet ends when the FIFO runs empty |
| `lin_master.asm` | 14 | TX word bit 0 requests BREAK (13 bits) + delimiter; PID parity and checksum by the host |
| `modbus_rtu_tx.asm` | 24 | CRC unit POLY 0x8005 / INIT 0xFFFF fed LSB first holds the bit-reversed Modbus CRC; `mov osr, ::crc` sends it low byte first |
| `wiegand_tx.asm` | 12 | 50 us pulses, 2 ms bit period at tick 10 us; header word = bit count - 1 |
| `dali_tx.asm` | 8 | start bit by SET, 16 bits by the line coder in Manchester mode (32 OUTs) |
| `i2s_tx.asm` | 9 | side-set drives BCLK and WS; WS changes one BCLK before the MSB |
| `quadrature.asm` | 11 | pushes the new A/B state on every change; host counts |
| `pwm.asm` | 8 | high = H + 2, low = L + 6 ticks |
| `dshot.asm` | 9 | 16 ticks per bit: 1 = 12 high, 0 = 6 high |
| `microwire.asm` | 12 | SPI mode 0 with CS active high |

MIDI (UART at 31,250 baud) and RC-5 (on `ir_tx.asm` + `pulse_capture.asm`) need no new
program.

### 10.13 Logic analyzer

`logic_analyzer.asm` (3 instructions): `wait 1 pin 0`, `wait 0 pin 0` (falling-edge trigger),
then `in pins, 1` in the wrap loop with AUTOPUSH, PUSH_THRESH 16, IN_SHR 1. One sample per
tick, 16 samples per RX word; `in pins, n` gives n channels. IN_BASE may point at `uo` pins:
the engine inputs see all 20 pins (outputs fed back through the synchronizer), so one engine
can record what another engine drives, with a 2-clock synchronizer delay.

Gap-free capture needs the host to drain the RX FIFO faster than words are made. With the
pipelined frame loop in `examples/05_logic_analyzer.py` one RX read costs 2 SPI frames
(64 SCK cycles plus gaps), so CLKDIV >= 2 x frame time / 16. If the FIFO fills, `in` stalls:
the samples stay correct but the timeline gets a gap; there is no overflow flag.

### 10.14 Batch C programs

| Program | Instr. | Notes |
|---|---|---|
| `uart9_tx.asm` | 4 | 9N1: bit 8 is the multiprocessor / RS-485 address flag |
| `sbus_tx.asm` | 8 | 100 kbit/s 8E2, inverted line; the host sends ~byte, the CRC unit (1-bit, INIT 1) gives the inverted parity; 25-byte frames built by the host |
| `dht.asm` | 15 | DHT11 / DHT22: start pulse (x + 1) x 32 ticks, then 40 bits read 40 us after each rising edge (tick 2 us); checksum by the host |
| `cec_tx.asm` | 28 | HDMI-CEC initiator, tick 50 us, open drain; every bit read back at 1.05 ms; a directed block without ACK ends the frame (IRQ, halt, host restarts and retries) |
| `sent_tx.asm` | 9 | SAE J2716, tick 3 us: sync 56, nibble 12 + value ticks, 5 ticks low each; CRC-4 (seed 5, recommended method) by the host |
| `pdm_mic.asm` | 2 | stereo PDM: clock by side-set, one sample per clock phase (two mics on one data line); decimation by the host |
| `qspi_read.asm` | 16 | Fast Read Quad Output (0x6B): command and address on IO0, 8 dummy clocks, 4 bits per clock; CLKDIV >= 2 (synchronizer) |

Sony SIRC (40 kHz, 12-bit) needs no new program: `ir_tx.asm` + `pulse_capture.asm`, host
data only, as for NEC and RC-5.

Limits:
- **DHT**: the start pulse length is set per read (DHT22 >= 1 ms, DHT11 >= 18 ms). Measured
  margin of the 40 us sample point: a 0 is read correctly up to a 42 us high pulse (spec
  26-28 us), a 1 down to 44 us (spec 70 us).
- **HDMI-CEC**: initiator only (no follower program); arbitration is visible in the
  read-back bits but the engine does not stop on a lost bit; signal-free time and retries are
  host software. An HDMI-CEC level shifter / 27k pull-up is external.
- **SENT**: no pause pulse, no slow-channel decoding (the host builds the status nibbles);
  the host keeps the TX FIFO fed (2 frames of buffer).
- **Quad-SPI**: reads only (0x6B); writes and other commands use the single-bit SPI
  programs; SCK <= f_clk / 8.
- **Not possible at 30 MHz**: USB full speed (12 Mbit/s, 2.5 clocks per bit, too few to
  receive) and Ethernet data (10BASE-T needs a transition every 50 ns = 1.5 clocks, with a
  timing tolerance far below one clock). Ethernet PHY management (MDIO) is supported
  (`bidir_shift.asm`), as is USB low speed (§10.11).

### 10.15 Protocol coverage summary

See the protocol table in README.md (kept as the single up-to-date list). Every protocol is
verified against an independent reference device in `model/protocols.py`, in the golden model
and in RTL lockstep.

## 11. Area

Measured (Yosys + IHP sg13g2 typical library, flop-based IMEM):

| Engines | Cell area | Cells | Result in 8x4 (≈1.0 mm²) |
|---|---|---|---|
| 4 | ~487,000 µm² | 29.8K | fails global placement at 60% target density |
| 3 + line coder + global registers (Step 1) | ~372,500 µm² | 42.7K placed | **current build** (December 2026): 48.43 % utilisation after place and route; per-step deltas in [ppa_plan.md](ppa_plan.md) |
| 3 | ~359,000 µm² | 38.7K | silicon build before the line coder: 44.3 % utilisation after place and route |
| 2 | ~248,000 µm² | 15.0K | first silicon build: 27.6 % utilisation after place and route, about 30 % of the die empty |

About 4,000 of the 4-engine flops come from IMEM and FIFOs; IHP's only flop is a
reset flop (`dfrbpq`), so flop storage dominates area. An SRAM-macro IMEM would be
the path back to 4 engines.

Original estimate (kept for reference):

| Block | Est. cells |
|---|---|
| IMEM 4 × 32 × 16 flops + read mux | ~9K |
| 4 engine cores (regs, decode, shifters, divider) | ~8K |
| FIFOs 4 × 2 × 4 × 16 | ~4K |
| CRC units ×4 | ~1K |
| Host SPI + config + pin mux | ~3K |
| **Total** | **~25K of ~32K budget** |

If over budget: drop to 2 engines, or move IMEM to an IHP SRAM macro. The 2-engine build left
about 30 % of the die empty, so a 3rd engine was added.

---

## 12. Timing

Clock options on the demo board (RP2350 at 120 MHz, integer division): 60, 40 or 30 MHz.

Pre-layout logic delay (IHP sg13g2 libraries, no wires):

| Corner | Before optimization | After | Fix |
|---|---|---|---|
| typ 1.20 V 25 °C | 28.5 ns | 10.3 ns | left-aligned CRC, CRC stream taken from OSR, CRC pipelined one clock, end-select instead of per-step mux |
| slow 1.08 V 125 °C | 45.4 ns | 16.7 ns | (same) |

Post-layout STA (LibreLane):

| Run | CLOCK_PERIOD | fast slack | typ slack | slow slack | Result |
|---|---|---|---|---|---|
| 60 MHz attempt | 16.667 ns | +6.1 ns | +0.3 ns | -9.3 ns | failed setup in the slow corner only |
| sign-off, 2 engines | 33.333 ns | +21.0 ns | +17.2 ns | +7.7 ns | all corners met, hold met |
| sign-off, 3 engines (before the line coder) | 33.333 ns | +20.5 ns | +16.2 ns | +6.4 ns | all corners met, hold met (worst +0.11 ns, fast) |
| **sign-off, Step 1 (`d176db7`, CI run 48365034930)** | **33.333 ns** | +21.887 ns | +19.340 ns | +14.392 ns | **all corners met; hold +0.096 / +0.296 / +0.632 ns (fast / typ / slow)** |

Fmax estimate at the Step 1 sign-off (LibreLane): fast 129.8 MHz, typical 84.1 MHz, slow
52.8 MHz. The chip is specified at 30 MHz across corners.

Step 1: utilisation 48.43 % (42,721 placed cells, 3,168 flip-flops, 2,915 hold buffers,
routed wire length 2.35 m). Design-rule warnings (LibreLane checker, not timing failures,
precheck passes): max slew 166 (slow corner), max cap 52, max fanout 66; tracked per step in
[ppa_plan.md](ppa_plan.md).

## 13. Open decisions

1. Engines: 3 on silicon (4 did not fit at 60% placement density; 2 left 30 % of the die empty).
2. Data width: 16 bits (chosen for area) vs 32.
3. Line coder + bit stuffing: implemented (§8.1), December 2026.
4. IMEM: flops first; SRAM only if area forces it.
5. Free die area: used for the 3rd engine. A USB/CAN helper (hardware destuffing and CRC
   append) is no longer planned.
6. Layout: placement density stays at 60 % (3 engines need the margin). Tracked every step
   ([ppa_plan.md](ppa_plan.md)): fast-corner hold slack (+0.096 ns at Step 1) and the max-fanout
   pins of the host write-decode buffers.
