# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Full-chip tests through the real host SPI interface.

These run on RTL (make) and on the gate-level netlist in the Tiny Tapeout
gds workflow (make GATES=yes), so they are kept short.
"""
import os
import sys

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, RisingEdge

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "model"))
from asm import assemble          # noqa: E402
from sim import CFG_FIELDS, N_CFG_REGS  # noqa: E402
from protocols import i2c_word, i2c_wired_and, I2CTarget  # noqa: E402

NOP, WR_IMEM, WR_CFG, WR_TXF, RD_RXF, RD_STATUS, CTRL, EXEC, STEP, RD_DBG, WR_GLB, RD_GLB = range(12)
G_TS, G_TS_DIV = 0, 1
G_FLAGS_SET, G_FLAGS_CLR, G_ERR, G_PIN_CONFLICT, G_IRQ, G_IRQ_CFG = 2, 3, 4, 5, 6, 7
PROG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "programs")


def prog(name):
    with open(os.path.join(PROG_DIR, name)) as fh:
        return assemble(fh.read())


def cfg_regs(p, **fields):
    regs = [0] * N_CFG_REGS
    regs[11] = 0x7FFF                    # ALLOW reset value: every pin 5..19
    allf = dict(clkdiv_int=1, wrap_bottom=p.wrap_bottom, wrap_top=p.wrap_top,
                side_count=p.side_count, side_opt=p.side_opt, side_pindir=p.side_pindir)
    allf.update(fields)
    for name, v in allf.items():
        r, lsb, w = CFG_FIELDS[name]
        regs[r] |= (v & ((1 << w) - 1)) << lsb
    return regs


class Host:
    """Bit-banged SPI host (mode 0), like the RP2350 on the demo board."""

    def __init__(self, dut, half=6):
        self.dut, self.half = dut, half
        self.sck = self.mosi = 0
        self.cs_n = 1
        self.pins_lo = 0          # engine pins 0..4 -> ui[7:3]
        self.loopback = None      # (uo bit, engine pin) copied every cycle
        self.uio_device = None    # f(uio_out, uio_oe) -> uio_in, called every cycle

    def _apply(self):
        self.dut.ui_in.value = (self.pins_lo << 3) | (self.mosi << 2) | (self.cs_n << 1) | self.sck

    async def start(self):
        d = self.dut
        cocotb.start_soon(Clock(d.clk, 33334, "ps").start())  # ~30 MHz (sign-off clock, 33.333 ns)
        d.ena.value = 1
        d.uio_in.value = 0
        self._apply()
        d.rst_n.value = 0
        await ClockCycles(d.clk, 10)
        d.rst_n.value = 1
        await ClockCycles(d.clk, 5)
        cocotb.start_soon(self._loopback_task())

    async def _loopback_task(self):
        while True:
            await FallingEdge(self.dut.clk)
            if self.loopback is not None:
                uo_bit, pin = self.loopback
                b = (int(self.dut.uo_out.value) >> uo_bit) & 1
                self.pins_lo = (self.pins_lo & ~(1 << pin)) | (b << pin)
                self._apply()
            if self.uio_device is not None:
                self.dut.uio_in.value = self.uio_device(int(self.dut.uio_out.value),
                                                        int(self.dut.uio_oe.value))

    async def frame(self, cmd, eng=0, addr=0, data=0):
        word = (cmd << 28) | (eng << 24) | (addr << 16) | (data & 0xFFFF)
        clk = self.dut.clk
        self.cs_n = 0
        self._apply()
        await ClockCycles(clk, 6)
        rx = 0
        for i in range(31, -1, -1):
            self.sck, self.mosi = 0, (word >> i) & 1
            self._apply()
            await ClockCycles(clk, self.half)
            rx = (rx << 1) | ((int(self.dut.uo_out.value) >> 7) & 1)
            self.sck = 1
            self._apply()
            await ClockCycles(clk, self.half)
        self.sck = 0
        self._apply()
        await ClockCycles(clk, 2)
        self.cs_n = 1
        self._apply()
        await ClockCycles(clk, 6)
        return rx

    async def partial_frame(self, nbits, word=0xFFFFFFFF):
        """Clock only nbits of a frame, then raise CS (aborted frame)."""
        clk = self.dut.clk
        self.cs_n = 0
        self._apply()
        await ClockCycles(clk, 6)
        for i in range(31, 31 - nbits, -1):
            self.sck, self.mosi = 0, (word >> i) & 1
            self._apply()
            await ClockCycles(clk, self.half)
            self.sck = 1
            self._apply()
            await ClockCycles(clk, self.half)
        self.sck = 0
        self._apply()
        await ClockCycles(clk, 2)
        self.cs_n = 1
        self._apply()
        await ClockCycles(clk, 6)

    async def read(self, cmd, eng=0, addr=0):
        await self.frame(cmd, eng, addr)
        return (await self.frame(NOP)) >> 16

    async def load(self, eng, p, **fields):
        for i, w in enumerate(p.words):
            await self.frame(WR_IMEM, eng, i, w)
        for r, v in enumerate(cfg_regs(p, **fields)):
            await self.frame(WR_CFG, eng, r, v)


def uart_decode(samples, period):
    out, i, n = [], 0, len(samples)
    while i < n and samples[i] == 0:
        i += 1
    while True:
        while i < n and samples[i] == 1:
            i += 1
        if i >= n:
            break
        mid = i + period // 2
        if mid + period * 9 >= n:
            break
        assert samples[mid] == 0
        out.append(sum(samples[mid + period * (k + 1)] << k for k in range(8)))
        assert samples[mid + period * 9] == 1, "framing error"
        i = mid + period * 9
    return out


@cocotb.test()
async def test_host_readback(dut):
    """EXEC an instruction over SPI, then read the register back over SPI."""
    h = Host(dut)
    await h.start()
    await h.frame(EXEC, 0, 0, assemble("set x, 21").words[0])
    await h.frame(EXEC, 1, 0, assemble("set y, 7").words[0])
    await h.frame(EXEC, 2, 0, assemble("set x, 30").words[0])
    assert await h.read(RD_DBG, 0, 1) == 21
    assert await h.read(RD_DBG, 1, 2) == 7
    assert await h.read(RD_DBG, 2, 1) == 30
    status = (await h.frame(NOP)) & 0xFFFF
    assert status == 0, f"status={status:#06x}"


@cocotb.test()
async def test_uart_tx_via_spi(dut):
    """Load the UART TX program over SPI and decode the TX pin (uo[0])."""
    h = Host(dut)
    await h.start()
    DIV = 4
    await h.load(0, prog("uart_tx.asm"), clkdiv_int=DIV, out_base=5, out_count=1,
                 side_base=5, out_shr=1)
    samples = []

    async def monitor():
        while True:
            await RisingEdge(dut.clk)
            samples.append(int(dut.uo_out.value) & 1)

    mon = cocotb.start_soon(monitor())
    await h.frame(CTRL, 0, 0, 0x0011)              # restart + enable engine 0
    for b in (0x5A, 0xC3):
        await h.frame(WR_TXF, 0, 0, b)
    await ClockCycles(dut.clk, DIV * 8 * 10 * 3)
    mon.cancel()
    assert uart_decode(samples, DIV * 8) == [0x5A, 0xC3]


@cocotb.test()
async def test_spi_controller_loopback_via_spi(dut):
    """Engine 1 runs the SPI controller program; MOSI (uo[2]) is looped to MISO (ui[3])."""
    h = Host(dut)
    await h.start()
    await h.load(1, prog("spi_mode0.asm"), clkdiv_int=2, side_base=6, out_base=7, out_count=1,
                 in_base=0, autopull=1, autopush=1, pull_thresh=8, push_thresh=8)
    h.loopback = (2, 0)
    await h.frame(CTRL, 0, 0, 0x0022)              # restart + enable engine 1
    for b in (0xA5, 0x3C):
        await h.frame(WR_TXF, 1, 0, b << 8)
    await ClockCycles(dut.clk, 200)
    status = (await h.frame(NOP)) & 0xFFFF
    assert status & (1 << 5), f"engine 1 RX FIFO should be non-empty, status={status:#06x}"
    rx = [await h.read(RD_RXF, 1) & 0xFF for _ in range(2)]
    assert rx == [0xA5, 0x3C], f"rx={[hex(v) for v in rx]}"


@cocotb.test()
async def test_concurrent_three_engines_via_spi(dut):
    """All three engines at once, loaded over SPI: engine 0 UART TX on uo[0],
    engine 1 I2C controller on uio[0]/uio[1] talking to an I2C target,
    engine 2 SPI controller with MOSI (uo[2]) looped back to MISO (ui[3])."""
    h = Host(dut)
    await h.start()
    tgt = I2CTarget(addr=0x50, stretch=10)

    def bus(uio_out, uio_oe):
        sda, scl, uio_in = i2c_wired_and(uio_out, uio_oe, tgt)
        tgt.step(sda, scl)
        return uio_in

    h.uio_device = bus
    h.loopback = (2, 0)
    DIV = 4
    await h.load(0, prog("uart_tx.asm"), clkdiv_int=DIV, out_base=5, out_count=1,
                 side_base=5, out_shr=1)
    await h.load(1, prog("i2c_controller.asm"), clkdiv_int=2, set_base=12, set_count=2,
                 out_base=12, out_count=1, in_base=12, side_base=13)
    await h.load(2, prog("spi_mode0.asm"), clkdiv_int=2, side_base=6, out_base=7, out_count=1,
                 in_base=0, autopull=1, autopush=1, pull_thresh=8, push_thresh=8)
    samples = []

    async def monitor():
        while True:
            await RisingEdge(dut.clk)
            samples.append(int(dut.uo_out.value) & 1)

    mon = cocotb.start_soon(monitor())
    await h.frame(CTRL, 0, 0, 0x0077)              # restart + enable engines 0, 1 and 2
    A = 0x50 << 1
    for w in (i2c_word(A, start=True), i2c_word(0x08), i2c_word(0xC0),
              i2c_word(0xDE, stop=True)):
        await h.frame(WR_TXF, 1, 0, w)
    for b in (0x4F, 0x4B):                         # "OK" on the UART meanwhile
        await h.frame(WR_TXF, 0, 0, b)
    for b in (0xA5, 0x3C):                         # and SPI loopback bytes
        await h.frame(WR_TXF, 2, 0, b << 8)
    await ClockCycles(dut.clk, 3000)
    mon.cancel()
    acks = []
    while (await h.frame(NOP)) & (1 << 5):         # engine 1 RX FIFO not empty
        acks.append(await h.read(RD_RXF, 1) & 1)
    spi = []
    while (await h.frame(NOP)) & (1 << 6):         # engine 2 RX FIFO not empty
        spi.append(await h.read(RD_RXF, 2) & 0xFF)
    assert uart_decode(samples, DIV * 8) == [0x4F, 0x4B]
    assert acks == [0, 0, 0, 0], f"acks={acks}"
    assert tgt.mem[0x08:0x0A] == bytes([0xC0, 0xDE])
    assert spi == [0xA5, 0x3C], f"spi={[hex(v) for v in spi]}"


@cocotb.test()
async def test_global_regs_via_spi(dut):
    """Global register block over the real SPI port: FLAGS W1S/W1C, ERR (BAD_CMD for EXEC
    to a running engine, SPI abort), status bit 12 in the MISO header, W1C."""
    h = Host(dut)
    await h.start()
    await h.frame(WR_GLB, 0, G_FLAGS_SET, 0x5A)
    assert await h.read(RD_GLB, 0, G_FLAGS_SET) == 0x5A
    await h.frame(WR_GLB, 0, G_FLAGS_CLR, 0x0A)
    assert await h.read(RD_GLB, 0, G_FLAGS_CLR) == 0x50
    assert await h.read(RD_GLB, 0, G_ERR) == 0
    # EXEC to an enabled engine is illegal: BAD_CMD (only checkable here, outside the model).
    # IMEM has no reset: write word 0 (wrap 0..0 after reset) so the test does not depend on
    # what an earlier test left in engine 0 (X at gate level when this test runs first).
    await h.frame(WR_IMEM, 0, 0, 0xA042)              # nop
    await h.frame(CTRL, 0, 0, 0b001)
    await h.frame(EXEC, 0, 0, 0xA042)                 # nop
    assert await h.read(RD_GLB, 0, G_ERR) == 1 << 7
    await h.frame(CTRL, 0, 0, 0)
    await h.frame(WR_GLB, 0, G_ERR, 0xFFFF)
    assert await h.read(RD_GLB, 0, G_ERR) == 0
    # a frame cut after 10 bits is discarded and sets SPI_ABORT; the next frame's MISO header
    # (status snapshot) shows ERR_ANY in bit 12
    await h.partial_frame(10)
    rx = await h.frame(NOP)
    assert rx & (1 << 12), f"status snapshot {rx & 0xFFFF:#06x}"
    assert await h.read(RD_GLB, 0, G_ERR) == 1 << 3
    assert await h.read(RD_STATUS) & (1 << 12)
    await h.frame(WR_GLB, 0, G_ERR, 1 << 3)
    assert await h.read(RD_GLB, 0, G_ERR) == 0
    assert not (await h.frame(NOP)) & (1 << 12)
    dut._log.info("global registers over SPI ok")


@cocotb.test()
async def test_pin_ownership_via_spi(dut):
    """Pin ownership over the real SPI port and the real pads: ALLOW masking, raw ownership
    readback (RD_DBG 7 / 8), PIN_CONFLICT / CONFLICT_ANY, PIN_DENIED and release."""
    h = Host(dut)
    await h.start()
    set1 = 0xC001                                     # set pins, 1
    set_cfg = lambda base: base                       # noqa: E731  (SET_BASE, SET_COUNT 1 << 5)
    for e in (0, 1):
        await h.frame(WR_CFG, e, 3, set_cfg(5) | (1 << 5))     # SET_BASE = 5 (uo[0]), 1 pin
    await h.frame(EXEC, 0, 0, set1)
    assert int(dut.uo_out.value) & 1 == 1
    assert await h.read(RD_DBG, 0, 7) == 1 and await h.read(RD_DBG, 0, 8) == 0
    await h.frame(EXEC, 1, 0, 0xC000)                 # engine 1: set pins, 0 -> conflict
    assert int(dut.uo_out.value) & 1 == 0             # higher engine wins
    assert await h.read(RD_GLB, 0, G_PIN_CONFLICT) == 1
    assert await h.read(RD_GLB, 0, G_ERR) == 1 << 11              # CONFLICT_ANY
    await h.frame(WR_CFG, 1, 11, 0x7FFE)              # revoke pin 5 from engine 1
    assert int(dut.uo_out.value) & 1 == 1             # engine 0's stored value again
    assert await h.read(RD_DBG, 1, 7) == 1            # raw ownership unchanged
    await h.frame(WR_GLB, 0, G_PIN_CONFLICT, 0xFFFF)
    assert await h.read(RD_GLB, 0, G_PIN_CONFLICT) == 0
    assert await h.read(RD_GLB, 0, G_ERR) == 0        # no PIN_DENIED from the ALLOW write
    await h.frame(EXEC, 1, 0, set1)                   # drive outside ALLOW
    assert await h.read(RD_GLB, 0, G_ERR) == 1 << 13              # PIN_DENIED[1]
    assert int(dut.uo_out.value) & 1 == 1
    await h.frame(WR_GLB, 0, G_ERR, 0xFFFF)
    await h.frame(CTRL, 0, 0, 0b001 << 8)             # release engine 0
    assert int(dut.uo_out.value) & 1 == 0
    assert await h.read(RD_DBG, 0, 7) == 0 and await h.read(RD_GLB, 0, G_ERR) == 0
    dut._log.info("pin ownership over SPI ok")


@cocotb.test()
async def test_irq_via_spi(dut):
    """Interrupts over the real SPI port and the real pin-11 pad (docs/isa.md 9.5): SYS irq
    sets IRQ, IRQ_OUT in status bit 13 (MISO header), pin-11 routing with both polarities,
    W1C acknowledge without restart, routing off restores the stored pin-11 value."""
    h = Host(dut)
    await h.start()
    pad = lambda: (int(dut.uo_out.value) >> 6) & 1        # noqa: E731  (pin 11 = uo[6])
    await h.frame(WR_CFG, 0, 3, 11 | (1 << 5))            # SET_BASE 11, 1 pin
    await h.frame(EXEC, 0, 0, 0xC001)                     # engine 0 drives pin 11 = 1
    assert pad() == 1
    for pol in (0, 1):
        await h.frame(WR_GLB, 0, G_IRQ_CFG, 0b001 | 1 << 4 | pol << 5)   # MASK e0, PIN_EN, POL
        assert pad() == pol                               # IRQ_OUT = 0
        await h.frame(EXEC, 0, 0, assemble("irq").words[0])
        assert pad() == 1 - pol                           # IRQ_OUT = 1 (frames are slow)
        assert await h.read(RD_GLB, 0, G_IRQ) == 0b001
        st = (await h.frame(NOP)) & 0xFFFF                # MISO header: status snapshot
        assert st & (1 << 8) and st & (1 << 13), f"status {st:#06x}"
        await h.frame(WR_GLB, 0, G_IRQ, 0b001)            # acknowledge, no restart
        assert pad() == pol
        assert await h.read(RD_GLB, 0, G_IRQ) == 0
        assert not (await h.frame(NOP)) & (1 << 13)
    await h.frame(WR_GLB, 0, G_IRQ_CFG, 0)                # routing off
    assert pad() == 1                                     # engine 0's stored value again
    assert await h.read(RD_GLB, 0, G_ERR) == 0
    dut._log.info("IRQ over SPI ok")


@cocotb.test()
async def test_ts_via_spi(dut):
    """Timestamp over the SPI host port (docs/isa.md 9.6). Every frame has the same length
    L = 6 + 64 * half + 8 clocks and a command executes at the same point of its frame, so
    commands k frames apart are exactly k * L clocks apart; with TS_DIV = d, TS advances by
    one every d + 1 clocks. Checks RD_GLB TS between frames, TS_DIV read-back (bits 15:8
    ignored), the clear on a TS_DIV write, `in ts` through EXEC (sampled in the EXEC cycle)
    and WR_GLB TS = BAD_CMD."""
    h = Host(dut)
    await h.start()
    L = 6 + 64 * h.half + 8
    assert await h.read(RD_GLB, 0, G_TS_DIV) == 0
    t1 = await h.read(RD_GLB, 0, G_TS)                    # read commands 2 frames apart
    t2 = await h.read(RD_GLB, 0, G_TS)
    assert (t2 - t1) & 0xFFFF == 2 * L, (t1, t2, L)       # TS_DIV = 0: +1 per clock
    for d in (9, 0xAB13):                                 # write, then read 1 frame later
        await h.frame(WR_GLB, 0, G_TS_DIV, d)
        t = await h.read(RD_GLB, 0, G_TS)                 # executes L clocks after the write
        assert t == (L - 1) // ((d & 0xFF) + 1), (d, t, L)
        assert await h.read(RD_GLB, 0, G_TS_DIV) == d & 0xFF
    d = 0x13
    await h.frame(WR_GLB, 0, G_TS_DIV, d)
    await h.frame(EXEC, 1, 0, assemble("in ts, 16").words[0])   # engine 1 disabled; 1 frame later
    isr = await h.read(RD_DBG, 1, 4)
    assert isr == (L - 1) // (d + 1), (isr, L)            # sampled in the EXEC cycle
    await h.frame(WR_GLB, 0, G_TS, 0x1234)                # TS is read-only: BAD_CMD
    assert await h.read(RD_GLB, 0, G_ERR) & (1 << 7)
    await h.frame(WR_GLB, 0, G_ERR, 0xFFFF)
    t = await h.read(RD_GLB, 0, G_TS)                     # the counter was not touched
    assert t == (8 * L - 1) // (d + 1), (t, L)          # 8 frames after the write
    dut._log.info(f"timestamp over SPI ok (L = {L} clocks per frame)")


def _pad11(dut):
    return (int(dut.uo_out.value) >> 6) & 1               # pin 11 = uo[6]


async def _window(dut, n=120):
    seen = []
    for _ in range(n):
        await FallingEdge(dut.clk)
        seen.append(_pad11(dut))
    return seen


async def _held(dut, v, what):
    w = await _window(dut)
    assert set(w) == {v}, f"{what}: pad not held at {v}: {w}"


async def _engine0_drives(h, v):
    """Engine 0 runs 'set pins, v' in a loop (a live driver that re-drives pin 11 = v)."""
    await h.frame(CTRL, 0, 0, 0x0000)                     # stop all engines
    for i, w in enumerate(assemble(f"loop:\n  set pins, {v}\n  jmp loop\n").words):
        await h.frame(WR_IMEM, 0, i, w)
    await h.frame(CTRL, 0, 0, 0x0011)                     # restart + enable engine 0


@cocotb.test()
async def test_irq_pin11_handover_via_spi(dut):
    """Mandatory pin-11 handover (docs/isa.md 9.5, physical handover note; M3 SDF exit
    criterion). Documented safe sequence: POL written while routing is off, IRQ_OUT stable,
    the engine's pin-11 value prepared equal to the routed value IRQ_OUT ^ POL, then routing
    turned on and off in writes that change only PIN_EN. Engine 0 is a live driver that keeps
    re-driving pin 11 (PIN_DENIED while routed). Every combination of POL (0, 1) and IRQ_OUT
    (0, 1), entry and exit; the pad must hold its value over each handover window. The SDF run
    checks the same sequences for pulses."""
    h = Host(dut)
    await h.start()
    await h.load(0, assemble("loop:\n  set pins, 0\n  jmp loop\n"), clkdiv_int=3, set_base=11,
                 set_count=1)
    irq1 = assemble("irq").words[0]
    pd0 = 1 << 12                                         # ERR: PIN_DENIED of engine 0
    MASK = 0b010                                          # IRQ_OUT follows engine 1's IRQ
    for pol in (0, 1):
        for irq in (0, 1):
            r = irq ^ pol                                 # routed pad value
            tag = f"POL={pol} IRQ_OUT={irq}"
            await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK | pol << 5)   # routing off, POL set alone
            if irq:
                await h.frame(EXEC, 1, 0, irq1)           # engine 1 (disabled) raises IRQ
            else:
                await h.frame(WR_GLB, 0, G_IRQ, 0b010)    # clear it
            await _engine0_drives(h, r)                   # engine value prepared = routed value
            await h.frame(WR_GLB, 0, G_ERR, pd0)
            await _held(dut, r, f"{tag} before entry")
            st = (await h.frame(NOP)) & 0xFFFF
            assert bool(st & (1 << 13)) == bool(irq), f"{tag}: IRQ_OUT {st:#06x}"
            await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK | 1 << 4 | pol << 5)   # entry: PIN_EN only
            await _held(dut, r, f"{tag} entry")
            assert await h.read(RD_GLB, 0, G_ERR) & pd0, f"{tag}: live drive not denied"
            await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK | pol << 5)            # exit: PIN_EN only
            await _held(dut, r, f"{tag} exit")
    assert await h.read(RD_GLB, 0, G_PIN_CONFLICT) == 0   # routing never makes a conflict
    dut._log.info("IRQ pin-11 handover (safe sequence) ok")


# Diagnostic handover cases outside the documented safe sequence. They check cycle-level
# behaviour only (the pad value in each steady window); pulses at the transitions are
# recorded by the SDF glitch monitor and reported, not asserted (docs/isa.md 9.5 note).
# d = 397: IRQ_OUT changes on the same clock edge as PIN_EN (measured: the routing write lands
# 398 cycles after the CTRL frame, IRQ_OUT rises d + 1 cycles after it); +-2 cycles around it.
DIAG_COINCIDE = [int(x) for x in os.environ.get("DIAG_COINCIDE", "395 396 397 398 399").split()]


@cocotb.test()
async def test_irq_pin11_diag_via_spi(dut):
    """Diagnostic pin-11 handovers: (a) a toggling engine driver at entry and exit, (b) a single
    write changing PIN_EN and POL together, (c) entry and exit with stable but different mux
    inputs (one pad transition), (d) an IRQ_OUT change in the same cycle as the routing
    select (engine 1 raises IRQ after a clock-divider delay, swept over DIAG_COINCIDE)."""
    h = Host(dut)
    await h.start()
    MASK = 0b010
    irq1 = assemble("irq").words[0]
    # (a) toggling driver
    await h.load(0, assemble("loop:\n  set pins, 1\n  set pins, 0\n  jmp loop\n"), clkdiv_int=3,
                 set_base=11, set_count=1)
    await h.frame(CTRL, 0, 0, 0x0011)
    for pol in (0, 1):
        await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK | pol << 5)
        w = await _window(dut)
        assert 0 in w and 1 in w, "engine not toggling"
        await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK | 1 << 4 | pol << 5)
        await _held(dut, pol, "(a) toggling driver, routed")
        await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK | pol << 5)
        w = await _window(dut)
        assert 0 in w and 1 in w, "(a) engine not restored"
    # (b) PIN_EN and POL in one write (engine holds 1)
    await _engine0_drives(h, 1)
    await h.frame(WR_GLB, 0, G_IRQ, 0b010)
    await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK)             # POL 0, routing off
    await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK | 1 << 4 | 1 << 5)   # PIN_EN and POL together
    await _held(dut, 1, "(b) combined entry")             # IRQ_OUT 0 ^ POL 1
    await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK)             # PIN_EN and POL together
    await _held(dut, 1, "(b) combined exit")
    # (c) stable, different inputs: engine 1, routed 0 (POL 0, IRQ_OUT 0)
    await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK | 1 << 4)
    await _held(dut, 0, "(c) entry to routed 0")
    await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK)
    await _held(dut, 1, "(c) exit to engine 1")
    # (d) IRQ_OUT changes in the cycle of the select change
    await h.load(1, assemble("irq\nloop:\n  jmp loop\n"), clkdiv_int=1)
    for d in DIAG_COINCIDE:
        await _engine0_drives(h, 0)                       # engine 0 = 0
        await h.frame(WR_GLB, 0, G_IRQ, 0b010)
        await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK)         # POL 0, routing off: pad 0
        await h.frame(WR_CFG, 1, 0, d)                    # engine 1 clkdiv_int = d
        await h.frame(CTRL, 0, 0, 0x0023)                 # enable 0 and 1, restart 1: IRQ in ~d
        await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK | 1 << 4)   # entry (PIN_EN only)
        await _held(dut, 1, f"(d) d={d}: routed IRQ_OUT 1")
        await h.frame(WR_GLB, 0, G_IRQ_CFG, MASK)
        await _held(dut, 0, f"(d) d={d}: exit")
        await h.frame(CTRL, 0, 0, 0x0001)
    dut._log.info("IRQ pin-11 diagnostic handovers ok")

