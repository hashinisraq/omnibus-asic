# SPDX-FileCopyrightText: © 2026 Hashin Israq
# SPDX-License-Identifier: Apache-2.0
"""Model tests for interrupts (Step 3c, docs/isa.md section 9.5): sticky irq per engine,
IRQ W1C, set-wins, restart, IRQ_CFG (MASK, ERR_EN, PIN_EN, POL), the IRQ_OUT register,
RD_STATUS bit 13 and pin-11 routing. Expected values are derived from the spec text, edge by
edge (cycle t = one Chip.cycle; reads return the value before the edge of their cycle; a
register written in cycle t changes at the edge ending t).

verif/test_core.py (test_irq_scenarios) replays every test here against the RTL, cycle for
cycle, including the pin inputs and SPI aborts, so every scenario touches the chip only
through Chip.cycle.

    cd model && python3 test_irq.py      (or python3 -m pytest -q)
"""
from asm import assemble
from sim import (Chip, WR_IMEM, WR_CFG, WR_TXF, RD_RXF, RD_STATUS, CTRL, EXEC, RD_DBG,
                 WR_GLB, RD_GLB, G_ERR, G_PIN_CONFLICT, G_IRQ, G_IRQ_CFG, ERR_PIN_DENIED,
                 CFG_FIELDS)

N = 3
MASK = lambda m: m & 7                              # noqa: E731
ERR_EN, PIN_EN, POL = 1 << 3, 1 << 4, 1 << 5
ST_IRQ = lambda e: 1 << (8 + e)                     # noqa: E731
ST_ERR_ANY, ST_IRQ_OUT = 1 << 12, 1 << 13
P11 = 1 << 6                                        # pin 11 in a pins-5..19 bit vector


def run(chip, op=None, n=1, ui=0, abort=False):
    r = None
    for _ in range(n):
        _, r = chip.cycle(ui_in=ui, op=op, spi_abort=abort)
        op, abort = None, False
    return r


def word(src):
    return assemble(src).words[0]


def cfg(chip, eng, **fields):
    regs = list(chip.eng[eng].regs)
    for name, v in fields.items():
        r, lsb, w = CFG_FIELDS[name]
        regs[r] = (regs[r] & ~(((1 << w) - 1) << lsb)) | ((v & ((1 << w) - 1)) << lsb)
    for r, v in enumerate(regs):
        if v != chip.eng[eng].regs[r]:
            run(chip, (WR_CFG, eng, r, v))


def load(chip, eng, src, **fields):
    p = assemble(src)
    for i, w in enumerate(p.words):
        run(chip, (WR_IMEM, eng, i, w))
    cfg(chip, eng, wrap_bottom=p.wrap_bottom, wrap_top=p.wrap_top, side_count=p.side_count,
        side_opt=p.side_opt, side_pindir=p.side_pindir, **fields)


def glb(chip, a):
    return run(chip, (RD_GLB, 0, a, 0))


def status(chip):
    return run(chip, (RD_STATUS, 0, 0, 0))


def irq_cfg(chip, v):
    run(chip, (WR_GLB, 0, G_IRQ_CFG, v))


def w1c(chip, m):
    run(chip, (WR_GLB, 0, G_IRQ, m))


def sys_irq(chip, eng):
    run(chip, (EXEC, eng, 0, word("irq")))


def pad11(chip):
    return chip.outputs()[0] >> 6 & 1                # uo_out[6] = pin 11


def drive(chip, eng, pin, val):
    cfg(chip, eng, set_base=pin, set_count=1)
    run(chip, (EXEC, eng, 0, word(f"set pins, {val}")))


# ------------------------------------------------------------------ sticky irq and W1C
def test_irq_per_engine_and_w1c_independent():
    chip = Chip(N)
    assert glb(chip, G_IRQ) == 0
    sys_irq(chip, 0)
    sys_irq(chip, 2)
    assert glb(chip, G_IRQ) == 0b101
    assert status(chip) & (7 << 8) == ST_IRQ(0) | ST_IRQ(2)
    w1c(chip, 0b100)                                   # clears engine 2 only
    assert glb(chip, G_IRQ) == 0b001
    w1c(chip, 0b010)                                   # engine 1 already clear: no change
    assert glb(chip, G_IRQ) == 0b001
    w1c(chip, 0xFFF8)                                  # bits above 2 are ignored
    assert glb(chip, G_IRQ) == 0b001
    w1c(chip, 0b001)
    assert glb(chip, G_IRQ) == 0
    assert chip.err == 0


def test_set_wins_over_w1c():
    chip = Chip(N)
    load(chip, 1, ".wrap_target\n irq\n.wrap")          # raises IRQ on every clock
    run(chip, (CTRL, 0, 0, 0b010))
    run(chip, n=2)
    assert glb(chip, G_IRQ) == 0b010
    w1c(chip, 0b010)                                   # the same edge has an IRQ event
    assert glb(chip, G_IRQ) == 0b010, "set must win over W1C"
    run(chip, (CTRL, 0, 0, 0))                         # stop (the CTRL edge still runs it)
    w1c(chip, 0b010)                                   # no event now: cleared
    assert glb(chip, G_IRQ) == 0


def test_restart_clears_and_cancels_the_event():
    chip = Chip(N)
    load(chip, 1, ".wrap_target\n irq\n.wrap")
    run(chip, (CTRL, 0, 0, 0b010))
    run(chip, n=2)
    sys_irq(chip, 0)
    assert glb(chip, G_IRQ) == 0b011
    run(chip, (CTRL, 0, 0, 0b010 | 0b010 << 4))        # restart engine 1, keep it enabled
    assert glb(chip, G_IRQ) == 0b001, "restart clears irq and cancels that edge's event"
    assert glb(chip, G_IRQ) == 0b011                   # the running program sets it again
    run(chip, (CTRL, 0, 0, 0b010 | 0b100 << 4))        # restart engine 2 (clear): no effect
    assert glb(chip, G_IRQ) == 0b011


def test_irq_cfg_register_and_restart_keeps_it():
    chip = Chip(N)
    irq_cfg(chip, 0xFFFF)
    assert glb(chip, G_IRQ_CFG) == 0x3F                # [15:6] read 0
    run(chip, (CTRL, 0, 0, 0b111 << 4))                # restart every engine
    assert glb(chip, G_IRQ_CFG) == 0x3F
    irq_cfg(chip, 0)
    assert glb(chip, G_IRQ_CFG) == 0


# ------------------------------------------------------------------ IRQ_OUT, status bit 13
def test_irq_out_latency_mask_and_w1c():
    chip = Chip(N)
    irq_cfg(chip, MASK(0b001))
    sys_irq(chip, 0)                                   # edge t: irq[0] = 1
    s = status(chip)                                   # cycle t+1, before edge t+1
    assert s & ST_IRQ(0) and not s & ST_IRQ_OUT
    assert status(chip) & ST_IRQ_OUT                   # IRQ_OUT set at edge t+1
    w1c(chip, 0b001)                                   # edge w: irq[0] = 0
    s = status(chip)
    assert not s & ST_IRQ(0) and s & ST_IRQ_OUT        # IRQ_OUT still 1 before edge w+1
    assert not status(chip) & ST_IRQ_OUT
    sys_irq(chip, 1)                                   # engine 1 is masked out
    run(chip, n=2)
    assert not status(chip) & ST_IRQ_OUT
    irq_cfg(chip, MASK(0b010))                         # edge m: MASK changes
    assert not status(chip) & ST_IRQ_OUT               # before edge m+1
    assert status(chip) & ST_IRQ_OUT


def test_err_en_aggregates_every_err_source():
    def check(chip, name, before_clear=None):
        run(chip)                                      # edge after the ERR edge: IRQ_OUT set
        s = status(chip)
        assert s & ST_ERR_ANY and s & ST_IRQ_OUT, name
        if before_clear:
            run(chip, before_clear)
        run(chip, (WR_GLB, 0, G_PIN_CONFLICT, 0xFFFF))
        run(chip, (WR_GLB, 0, G_ERR, 0xFFFF))
        run(chip, n=2)
        assert not status(chip) & (ST_ERR_ANY | ST_IRQ_OUT), name

    chip = Chip(N)
    irq_cfg(chip, ERR_EN)
    run(chip, (12, 0, 0, 0))                           # BAD_CMD (invalid command)
    check(chip, "BAD_CMD")
    for _ in range(5):                                 # TXF_OVF: the fifth push is refused
        run(chip, (WR_TXF, 0, 0, 0x1234))
    check(chip, "TXF_OVF")
    for _ in range(5):                                 # RXF_UDF
        run(chip, (RD_RXF, 1, 0, 0))
    check(chip, "RXF_UDF")
    for _ in range(5):                                 # PUSH_DROP: RX FIFO holds 4
        run(chip, (EXEC, 2, 0, word("push noblock")))
    check(chip, "PUSH_DROP")
    run(chip, abort=True)                              # SPI_ABORT
    check(chip, "SPI_ABORT")
    run(chip, (WR_CFG, 1, 11, 0x7FFE))                 # PIN_DENIED: pin 5 revoked for engine 1
    drive(chip, 1, 5, 1)
    check(chip, "PIN_DENIED")
    run(chip, (WR_CFG, 1, 11, 0x7FFF))
    drive(chip, 0, 6, 1)                               # CONFLICT_ANY: two owners of pin 6
    drive(chip, 1, 6, 1)
    run(chip)                                          # conflict latched one edge later
    check(chip, "CONFLICT_ANY", (CTRL, 0, 0, 0b010 << 8))   # release engine 1 before clearing


# ------------------------------------------------------------------ pin 11 routing
def test_pin11_routing_exact_cycles_both_polarities():
    for pol in (0, POL):
        p = 1 if pol else 0
        chip = Chip(N)
        cfg(chip, 2, in_base=11)                       # engine 2 samples pin 11 in bit 0
        drive(chip, 0, 11, 1)                          # engine 0 owns pin 11 = 1
        assert pad11(chip) == 1
        irq_cfg(chip, MASK(0b001) | PIN_EN | pol)      # edge t: routing on
        assert pad11(chip) == p                        # IRQ_OUT = 0: pad = POL
        assert run(chip, (RD_DBG, 0, 7, 0)) & P11      # raw ownership kept
        sys_irq(chip, 0)                               # edge u: irq[0] = 1
        assert pad11(chip) == p
        run(chip)                                      # edge u+1: IRQ_OUT = 1
        assert pad11(chip) == 1 - p
        run(chip, (EXEC, 2, 0, word("mov x, pins")))   # cycle u+2: input view still old
        run(chip, (EXEC, 2, 0, word("mov y, pins")))   # cycle u+3: still old
        run(chip, (EXEC, 2, 0, word("mov isr, pins"))) # cycle u+4: sees it (edge u+3)
        assert run(chip, (RD_DBG, 2, 1, 0)) & 1 == p
        assert run(chip, (RD_DBG, 2, 2, 0)) & 1 == p
        assert run(chip, (RD_DBG, 2, 4, 0)) & 1 == 1 - p
        drive(chip, 0, 11, 0)                          # denied although ALLOW bit 6 = 1
        assert glb(chip, G_ERR) == 1 << ERR_PIN_DENIED
        assert pad11(chip) == 1 - p                    # the pad keeps the IRQ level
        w1c(chip, 0b001)                               # edge w: irq[0] = 0
        assert pad11(chip) == 1 - p
        run(chip)                                      # edge w+1: IRQ_OUT = 0
        assert pad11(chip) == p
        irq_cfg(chip, MASK(0b001) | pol)               # routing off
        assert pad11(chip) == 0                        # stored value of the denied drive
        assert glb(chip, G_ERR) == 1 << ERR_PIN_DENIED  # sticky
        assert glb(chip, G_PIN_CONFLICT) == 0


def test_pin11_conflict_suppressed_while_routed():
    chip = Chip(N)
    irq_cfg(chip, PIN_EN)
    drive(chip, 0, 11, 1)                              # both denied, both raw owners
    drive(chip, 1, 11, 0)
    run(chip, n=2)
    assert glb(chip, G_PIN_CONFLICT) == 0, "pin 11 has no effective owner while routed"
    assert glb(chip, G_ERR) == 1 << ERR_PIN_DENIED | 1 << (ERR_PIN_DENIED + 1)
    irq_cfg(chip, 0)                                   # edge z: routing off
    assert glb(chip, G_PIN_CONFLICT) == 0              # cycle z+1, before edge z+1
    assert glb(chip, G_PIN_CONFLICT) == P11            # latched at edge z+1
    assert pad11(chip) == 0                            # engine 1 (higher) wins: 0
    irq_cfg(chip, PIN_EN)                              # routing on again
    run(chip, n=2)
    assert glb(chip, G_PIN_CONFLICT) == P11            # sticky until cleared
    run(chip, (WR_GLB, 0, G_PIN_CONFLICT, P11))
    run(chip, n=2)
    assert glb(chip, G_PIN_CONFLICT) == 0              # no new condition while routed


def test_pin11_routing_with_err_en_and_live_driver():
    """Turning routing on while an engine keeps driving pin 11 raises PIN_DENIED and, with
    ERR_EN, IRQ_OUT (the documented reason to release first)."""
    chip = Chip(N)
    load(chip, 0, ".wrap_target\n set pins, 1\n.wrap", set_base=11, set_count=1)
    run(chip, (CTRL, 0, 0, 0b001))
    run(chip, n=2)
    assert glb(chip, G_ERR) == 0
    irq_cfg(chip, ERR_EN | PIN_EN)                     # edge t
    run(chip)                                          # edge t+1: the drive is denied
    run(chip)                                          # edge t+2: IRQ_OUT
    s = status(chip)
    assert s & ST_ERR_ANY and s & ST_IRQ_OUT
    assert pad11(chip) == 1                            # the pad shows IRQ_OUT (POL = 0)
    run(chip, (CTRL, 0, 0, 0b001 << 8))                # release engine 0 (still enabled)
    run(chip, (CTRL, 0, 0, 0))                         # stop it
    run(chip, (WR_GLB, 0, G_ERR, 0xFFFF))
    run(chip, n=2)
    assert not status(chip) & ST_IRQ_OUT


# ------------------------------------------------------------------ line-coder IRQ, ack
def _coder_irq_ack(linecode, **fields):
    chip = Chip(N)
    load(chip, 1, ".wrap_target\n in pins, 1\n.wrap", in_base=0, linecode=linecode, **fields)
    run(chip, (CTRL, 0, 0, 0b010 | 0b010 << 4))
    run(chip, n=40, ui=1 << 3)                         # constant 1: the coder flags an error
    assert glb(chip, G_IRQ) == 0b010
    run(chip, (CTRL, 0, 0, 0))                         # pause, no restart
    w1c(chip, 0b010)
    assert glb(chip, G_IRQ) == 0, "IRQ acknowledged without a restart"
    run(chip, (CTRL, 0, 0, 0b010))                     # resume (no restart)
    run(chip, n=40, ui=1 << 3)
    assert glb(chip, G_IRQ) == 0b010                   # the next error raises it again
    return chip


def test_stuff_error_irq_ack_without_restart():
    _coder_irq_ack(1, stuff_n=5)


def test_manchester_violation_irq_ack_without_restart():
    _coder_irq_ack(3)


if __name__ == "__main__":
    import sys
    names = [n for n in dir() if n.startswith("test_")]
    for n in names:
        globals()[n]()
        print("PASS ", n)
    sys.exit(0)
