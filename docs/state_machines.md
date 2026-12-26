# State machines and data paths

Diagrams of how Omnibus behaves, drawn from the rules in [isa.md](isa.md). Each diagram links
to the section that defines it; where a diagram and isa.md differ, isa.md is the reference.
The same diagrams, drawn as figures, are on the project page:
[hashinisraq.com/competitions/omnibus](https://hashinisraq.com/competitions/omnibus).

## 1. Engine execution

One per engine. The engine moves only on its **tick** (fractional clock divider,
[isa.md §6](isa.md#6-execution-model)); every arrow below that changes state happens on a tick.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> DISABLED: reset
    DISABLED --> ISSUE: CTRL enable bit set
    ISSUE --> STALL: must wait
    STALL --> STALL: still waiting, side-set again
    STALL --> DELAY: ready, delay > 0
    STALL --> NEXT_PC: ready, delay = 0
    ISSUE --> DELAY: completes, delay > 0
    ISSUE --> NEXT_PC: completes, delay = 0
    DELAY --> DELAY: count > 0
    DELAY --> NEXT_PC: count = 0
    NEXT_PC --> ISSUE: next tick
    ISSUE --> DISABLED: CTRL enable bit cleared

    DISABLED: DISABLED
    DISABLED: host loads IMEM and config
    DISABLED: EXEC / STEP allowed (debug)
    ISSUE: ISSUE
    ISSUE: side-set pins update now
    STALL: STALL
    STALL: WAIT condition false
    STALL: blocking PULL, TX FIFO empty
    STALL: blocking PUSH, RX FIFO full
    STALL: autopull empty / autopush full
    DELAY: DELAY
    DELAY: counts the SD delay ticks
    NEXT_PC: NEXT_PC
    NEXT_PC: jump target, or
    NEXT_PC: WRAP_BOTTOM after WRAP_TOP, or
    NEXT_PC: PC + 1 (wrap costs no tick)
```

| Rule | Source |
|---|---|
| Clearing the CTRL enable bit stops the engine from any state (drawn once, from ISSUE) | [§9](isa.md#9-host-interface-spi-target-mode-0-32-bit-frames-msb-first) |
| Each instruction takes 1 + delay ticks unless stalled | [§6](isa.md#6-execution-model) |
| Side-set pins update when the instruction issues, even if it then stalls; a stalled instruction is presented again, and side-sets again, on every tick | [§5](isa.md#5-side-set-and-delay-sd-field), [§9.4](isa.md#94-pin-ownership) |
| Delay ticks start after a stall resolves | [§5](isa.md#5-side-set-and-delay-sd-field) |
| An IRQ event (`SYS irq`, line-coder error) is raised when the instruction completes, not while it stalls | [§9.5](isa.md#95-interrupts) |
| Restart (CTRL[7:4]): PC = 0 and engine state cleared, pins keep their level | [§9](isa.md#9-host-interface-spi-target-mode-0-32-bit-frames-msb-first) |
| EXEC / STEP to an enabled engine set BAD_CMD (and still execute in that cycle) | [§9](isa.md#9-host-interface-spi-target-mode-0-32-bit-frames-msb-first) |

## 2. Host port frame

The host talks over SPI mode 0 in 32-bit frames, MSB first:
CMD [31:28], ENG [27:24], ADDR [23:16], DATA [15:0]
([isa.md §9](isa.md#9-host-interface-spi-target-mode-0-32-bit-frames-msb-first)).
SCK, CS_N and MOSI pass 2-3 flop synchronizers, so each edge is acted on 2-3 chip clocks
after it arrives.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> IDLE: reset
    IDLE --> SHIFT: CS_N falls
    SHIFT --> SHIFT: SCK rise, sample MOSI, count + 1
    SHIFT --> EXECUTE: CS_N rises after 32 bits
    SHIFT --> ABORT: CS_N rises after 1..31 bits
    EXECUTE --> IDLE: one chip clock
    ABORT --> IDLE: frame discarded

    IDLE: IDLE
    IDLE: CS_N high
    SHIFT: SHIFT
    SHIFT: status snapshot taken at CS_N fall
    SHIFT: MISO [31:16] previous read data
    SHIFT: MISO [15:0] status
    EXECUTE: EXECUTE
    EXECUTE: command runs in one clock
    EXECUTE: read data held for the next frame
    ABORT: ABORT
    ABORT: nothing executes
    ABORT: ERR.SPI_ABORT set (sticky, W1C)
```

| CMD | Name | CMD | Name |
|---|---|---|---|
| 0x0 | NOP | 0x7 | EXEC (debug) |
| 0x1 | WR_IMEM | 0x8 | STEP (debug) |
| 0x2 | WR_CFG | 0x9 | RD_DBG |
| 0x3 | WR_TXF | 0xA | WR_GLB |
| 0x4 | RD_RXF | 0xB | RD_GLB |
| 0x5 | RD_STATUS | 0xC-0xF | invalid: BAD_CMD |
| 0x6 | CTRL | | |

Timing limits for the frame (SCK high and low time, CS setup and hold) are in
[isa.md §9](isa.md#9-host-interface-spi-target-mode-0-32-bit-frames-msb-first);
recommended SCK is 2.5 MHz at 50 % duty.

## 3. Line coder

Per engine, between the shift registers and the pins. It acts only on `OUT pins, 1` and
`IN pins, 1` ([isa.md §8.1](isa.md#81-line-coder-linecode-register)).

```mermaid
flowchart LR
    subgraph TX["TX: OUT pins, 1"]
        OSR[OSR bit] --> STF{stuff bit due?}
        STF -- no --> ENC
        STF -- yes --> INS["insert stuff bit<br/>OSR not consumed"] --> ENC
        ENC["encoder<br/>NRZ / NRZI / Manchester"] --> DIFF["LC_DIFF<br/>OUT_BASE = level<br/>OUT_BASE+1 = ~level"]
    end
    subgraph RX["RX: IN pins, 1"]
        SYN[2-flop synchronizer] --> DEC["decoder<br/>NRZI: same as last sample?<br/>Manchester: second half"]
        DEC --> DST{stuff bit?}
        DST -- "no" --> ISR[ISR bit]
        DST -- "yes, right value: dropped" --> SKIP[ISR not changed]
        DST -- "wrong value" --> ERR
        DEC -- "no Manchester transition" --> ERR["line error:<br/>set IRQ, clear ISR,<br/>continue at WRAP_BOTTOM"]
    end
    DIFF --> PINS((pins))
    PINS --> SYN
```

- A stuff bit and a Manchester first half run the instruction normally (pins, delay, PC)
  but consume no data: OSR, ISR, their counters and the CRC are unchanged.
- Stuffing: STUFF_ANY 0 inserts a 0 after STUFF_N ones (USB 6, HDLC 5); STUFF_ANY 1 inserts
  the complement after STUFF_N equal bits (CAN 5).
- `lc reset [level]` starts a frame: line level, run count and Manchester phase.

## 4. Pin ownership

Pins 5..19 (7 outputs, 8 bidirectional) ([isa.md §9.4](isa.md#94-pin-ownership)).

```mermaid
flowchart LR
    H["host<br/>ALLOW masks (cfg 11)<br/>release (CTRL[10:8])"] --> A
    E0["engine 0<br/>raw owner + value"] --> A
    E1["engine 1<br/>raw owner + value"] --> A
    E2["engine 2<br/>raw owner + value"] --> A
    A["effective owner<br/>= raw AND ALLOW[e]"] --> R["resolver<br/>highest effective owner wins<br/>value and OE separately<br/>no owner: 0 (uo) / high-Z (uio)"]
    R --> P((pins 5..19))
    R -. "2+ effective owners" .-> C["PIN_CONFLICT<br/>sticky, W1C"]
    A -. "drive outside ALLOW" .-> D["ERR.PIN_DENIED<br/>per engine"]
```

- A drive event (a side-set, or SET / OUT / MOV to pins or pindirs, or the line coder) sets
  the engine's raw ownership of the driven pins and stores the values.
- Restart keeps ownership and values: pins hold their level. Release clears them.
- An ALLOW write takes effect the next cycle; a revoked pin falls back to the next lower
  engine that effectively owns it.

## 5. Interrupts and timestamp

([isa.md §9.5](isa.md#95-interrupts), [§9.6](isa.md#96-timestamp))

```mermaid
flowchart LR
    EV["IRQ event of engine e<br/>SYS irq, stuff error,<br/>Manchester violation"] --> IRQ["irq[e]<br/>sticky; W1C via WR_GLB 6<br/>set wins over clear"]
    IRQ --> M["OR of<br/>irq & MASK,<br/>ERR_EN & ERR_ANY"]
    ERR["ERR_ANY<br/>sticky error bits"] --> M
    M --> OUT["IRQ_OUT register<br/>one cycle after the event"]
    OUT --> S["RD_STATUS bit 13<br/>and MISO status"]
    OUT --> P11["pin 11 = IRQ_OUT XOR POL<br/>when PIN_EN = 1"]
    TS["timestamp TS, 16 bit<br/>+1 every TS_DIV + 1 clocks"] --> IN["engines: in ts, n"]
    TS --> RG["host: RD_GLB 0"]
```

- With PIN_EN = 1, pin 11 leaves the pin ownership system and shows IRQ_OUT, active low
  when POL = 1.
- IRQ_CFG (global register 7): [2:0] MASK, [3] ERR_EN, [4] PIN_EN, [5] POL.
