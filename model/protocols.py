"""Reference devices for protocol tests (independent of the engine model).

Used by model/test_model.py (golden model) and verif/test_core.py (RTL lockstep).
"""


# ------------------------------------------------------------------ UART
def uart_wave(data, period, idle=64, gap=None, bad_stop=()):
    """Per-clock line levels for 8N1 frames, LSB first.
    bad_stop: indices of frames whose stop bit is driven low (framing error)."""
    gap = period * 2 if gap is None else gap
    w = [1] * idle
    for i, b in enumerate(data):
        bits = [0] + [(b >> k) & 1 for k in range(8)] + [0 if i in bad_stop else 1]
        for bit in bits:
            w += [bit] * period
        w += [1] * gap
    return w + [1] * (period * 4)


# ------------------------------------------------------------------ I2C
def i2c_word(byte, start=False, stop=False, ack_bit=1):
    """TX FIFO word for programs/i2c_controller.asm."""
    return (int(start) << 15) | (int(stop) << 14) | ((byte & 0xFF) << 6) | ((ack_bit & 1) << 5)


def i2c_wired_and(uio_out, uio_oe, target):
    """Open-drain bus (pull-ups) on uio[0]=SDA, uio[1]=SCL. Returns (sda, scl, uio_in)."""
    ctrl_sda = (uio_oe & 1) and not (uio_out & 1)
    ctrl_scl = (uio_oe & 2) and not (uio_out & 2)
    sda = 0 if (ctrl_sda or target.sda_low) else 1
    scl = 0 if (ctrl_scl or target.scl_low) else 1
    other = uio_out & uio_oe & 0xFC              # push-pull pins read back their value
    return sda, scl, other | sda | (scl << 1)


class I2CTarget:
    """Behavioral I2C target: 7-bit address, 256-byte register file with auto-increment.
    First written byte after the address sets the register pointer.
    stretch: clocks to hold SCL low after each ACK the target drives."""

    def __init__(self, addr=0x50, stretch=0, pec=False):
        self.addr, self.stretch, self.pec = addr, stretch, pec
        self.tbytes = []                         # bytes of the current transaction (SMBus PEC)
        self.mem = bytearray(256)
        self.ptr = 0
        self.sda_low = False
        self.scl_hold = 0
        self.state = "idle"
        self.bitcnt = self.byte = 0
        self.first = True
        self.tx = 0
        self.prev_sda = self.prev_scl = 1
        self.log = []                            # ("start"|"stop"|"byte", value)

    @property
    def scl_low(self):
        return self.scl_hold > 0

    def step(self, sda, scl):
        """Call once per clock with the current bus levels."""
        if self.scl_hold:
            self.scl_hold -= 1
        rise = scl and not self.prev_scl
        fall = self.prev_scl and not scl
        if self.prev_scl and scl and self.prev_sda != sda:
            if not sda:                          # START / repeated START
                self.log.append(("start", None))
                self.state, self.bitcnt, self.byte, self.sda_low = "addr", 0, 0, False
            else:                                # STOP
                self.log.append(("stop", None))
                self.state, self.sda_low = "idle", False
                self.tbytes = []
        elif rise:
            if self.state in ("addr", "wdata"):
                if self.bitcnt < 8:
                    self.byte = (self.byte << 1) | sda
                self.bitcnt += 1
            elif self.state == "rdata":
                if self.bitcnt == 8:
                    self.nack = sda
                self.bitcnt += 1
        elif fall:
            self._on_fall()
        self.prev_sda, self.prev_scl = sda, scl

    def _on_fall(self):
        if self.state in ("addr", "wdata"):
            if self.bitcnt == 8:                     # ACK phase
                if self.state == "addr" and (self.byte >> 1) != self.addr:
                    self.state = "ignore"
                    return
                self.sda_low = True
                self.scl_hold = self.stretch
            elif self.bitcnt == 9:                   # ACK done: act on the byte
                self.sda_low = False
                b = self.byte
                self.log.append(("byte", b))
                self.tbytes.append(b)
                if self.state == "addr":
                    if b & 1:
                        self.state, self.tx = "rdata", self.mem[self.ptr]
                        self.tbytes.append(self.tx)
                        self.nread = 1
                        self.bitcnt = 0
                        self.sda_low = not (self.tx >> 7) & 1
                        return
                    self.state, self.first = "wdata", True
                elif self.first:
                    self.ptr, self.first = b, False
                else:
                    self.mem[self.ptr] = b
                    self.ptr = (self.ptr + 1) & 0xFF
                self.bitcnt, self.byte = 0, 0
        elif self.state == "rdata":
            if self.bitcnt < 8:                      # next data bit
                self.sda_low = not (self.tx >> (7 - self.bitcnt)) & 1
            elif self.bitcnt == 8:                   # release for controller ACK
                self.sda_low = False
            else:                                    # after ACK/NACK
                if self.nack:
                    self.state, self.sda_low = "ignore", False
                else:
                    self.ptr = (self.ptr + 1) & 0xFF
                    if self.pec and self.nread == 1:       # SMBus Read Byte: then the PEC
                        self.tx = crc8_smbus(self.tbytes)
                    else:
                        self.tx = self.mem[self.ptr]
                    self.tbytes.append(self.tx)
                    self.nread += 1
                    self.bitcnt = 0
                    self.sda_low = not (self.tx >> 7) & 1


# ------------------------------------------------------------------ SPI (any mode)
def spi_word(byte, last=False):
    """TX word for programs/spi_modeN_cs.asm."""
    return ((byte & 0xFF) << 8) | int(last)


class SPITarget:
    """Behavioral SPI target, modes 0-3, MSB first. Replies with `replies` bytes in order;
    records received bytes per CS-low transaction."""

    def __init__(self, mode, replies):
        self.cpol, self.cpha = mode >> 1, mode & 1
        self.replies = list(replies)
        self.miso = 0
        self.transactions = []          # list of lists of received bytes
        # The CS pin is low from chip reset until the program's first `set pins, 1`;
        # a real device sees that as its power-up state, not a falling edge.
        self.prev_cs, self.prev_sck = 0, self.cpol
        self.bits = self.rx = self.tx = 0
        self.ready = False              # next reply byte already loaded

    def _next_tx(self):
        self.tx = self.replies.pop(0) if self.replies else 0
        self.ready = True

    def step(self, cs, sck, mosi):
        if self.prev_cs and not cs:                 # CS falls: new transaction
            self.transactions.append([])
            self.bits, self.rx = 0, 0
            if not self.ready:
                self._next_tx()
            if self.cpha == 0:
                self.miso = (self.tx >> 7) & 1
        elif not cs and sck != self.prev_sck:
            leading = (sck != self.cpol)
            if leading == (self.cpha == 0):         # sample edge
                self.ready = False                  # current reply byte is in use
                self.rx = ((self.rx << 1) | mosi) & 0xFF
                self.bits += 1
                if self.bits == 8:
                    self.transactions[-1].append(self.rx)
                    self.bits, self.rx = 0, 0
                    self._next_tx()
            else:                                   # launch edge
                if self.cpha == 0:                  # trailing edge: next bit
                    self.miso = (self.tx >> (7 - self.bits)) & 1
                else:                               # leading edge: current bit
                    self.miso = (self.tx >> (7 - self.bits)) & 1
        self.prev_cs, self.prev_sck = cs, sck


# ------------------------------------------------------------------ JTAG
TAP_NEXT = {  # state: (next if TMS=0, next if TMS=1)
    "TLR": ("RTI", "TLR"), "RTI": ("RTI", "SELDR"),
    "SELDR": ("CAPDR", "SELIR"), "CAPDR": ("SHDR", "EX1DR"), "SHDR": ("SHDR", "EX1DR"),
    "EX1DR": ("PAUSEDR", "UPDR"), "PAUSEDR": ("PAUSEDR", "EX2DR"), "EX2DR": ("SHDR", "UPDR"),
    "UPDR": ("RTI", "SELDR"),
    "SELIR": ("CAPIR", "TLR"), "CAPIR": ("SHIR", "EX1IR"), "SHIR": ("SHIR", "EX1IR"),
    "EX1IR": ("PAUSEIR", "UPIR"), "PAUSEIR": ("PAUSEIR", "EX2IR"), "EX2IR": ("SHIR", "UPIR"),
    "UPIR": ("RTI", "SELDR"),
}


class JTAGTap:
    """IEEE 1149.1 TAP with a 4-bit IR: IDCODE (0b1110, selected at reset) and BYPASS (0b1111)."""

    def __init__(self, idcode=0x1BA01477):
        self.idcode = idcode
        self.state = "TLR"
        self.ir, self.ir_sr, self.dr_sr, self.dr_len = 0b1110, 0, 0, 32
        self.tdo = 1
        self.prev_tck = 0
        self.states_seen = []

    def step(self, tck, tms, tdi):
        if tck and not self.prev_tck:                       # rising edge: sample
            s = self.state
            if s == "CAPDR":
                if self.ir == 0b1110:
                    self.dr_sr, self.dr_len = self.idcode, 32
                else:
                    self.dr_sr, self.dr_len = 0, 1
            elif s == "SHDR":
                self.dr_sr = (self.dr_sr >> 1) | (tdi << (self.dr_len - 1))
            elif s == "CAPIR":
                self.ir_sr = 0b0001
            elif s == "SHIR":
                self.ir_sr = (self.ir_sr >> 1) | (tdi << 3)
            elif s == "UPIR":
                pass
            self.state = TAP_NEXT[s][tms]
            if self.state == "TLR":
                self.ir = 0b1110
            if s == "EX1IR" and self.state == "UPIR" or s == "EX2IR" and self.state == "UPIR":
                self.ir = self.ir_sr
            self.states_seen.append(self.state)
        elif not tck and self.prev_tck:                     # falling edge: drive TDO
            if self.state == "SHDR":
                self.tdo = self.dr_sr & 1
            elif self.state == "SHIR":
                self.tdo = self.ir_sr & 1
            else:
                self.tdo = 1
        self.prev_tck = tck


def jtag_words(tms_tdi):
    """Pack [(tms, tdi), ...] into TX words for programs/jtag.asm (8 TCK cycles per word)."""
    seq = list(tms_tdi)
    while len(seq) % 16:                                   # pad to whole RX words (RTI idle)
        seq.append((0, 0))
    words = []
    for i in range(0, len(seq), 8):
        w = 0
        for k, (tms, tdi) in enumerate(seq[i:i + 8]):
            w |= (tdi & 1) << (2 * k) | (tms & 1) << (2 * k + 1)
        words.append(w)
    return words, len(seq)


def jtag_read_idcode_seq():
    """TLR -> RTI -> Shift-DR, shift 32 bits, -> RTI. Returns (seq, first TDO index)."""
    seq = [(1, 0)] * 5 + [(0, 0), (1, 0), (0, 0), (0, 0)]   # TLR, RTI, SELDR, CAPDR, SHDR
    first = len(seq)
    seq += [(0, 0)] * 31 + [(1, 0)]                          # 32 shifts, last -> EX1DR
    seq += [(1, 0), (0, 0)]                                  # UPDR, RTI
    return seq, first


# ------------------------------------------------------------------ WS2812
def ws2812_decode(samples, tick):
    """Decode a WS2812 data line sampled once per clock; tick = clocks per 1/8 MHz tick.
    '1' = 7 ticks high, '0' = 2 ticks high. Returns bytes (MSB first)."""
    bits, i, n = [], 0, len(samples)
    while i < n:
        if samples[i] == 1:
            j = i
            while j < n and samples[j] == 1:
                j += 1
            high = (j - i) / tick
            assert 1.5 <= high <= 2.5 or 6.5 <= high <= 7.5, f"bad high pulse {high} ticks"
            bits.append(1 if high > 4.5 else 0)
            i = j
        else:
            i += 1
    return [sum(b << (7 - k) for k, b in enumerate(bits[p:p + 8])) for p in range(0, len(bits) - 7, 8)]


# ------------------------------------------------------------------ bidir shifter (SWD, MDIO)
def shift_segments(segs):
    """segs: [('w', [bits...]), ('r', n), ...] in time order. Splits writes into <=32-bit and
    reads into <=16-bit segments. Returns (tx_words, read_lengths) for bidir_shift.asm."""
    words, reads = [], []
    for kind, v in segs:
        if kind == "w":
            for i in range(0, len(v), 32):
                bits = v[i:i + 32]
                words.append(1 | ((len(bits) - 1) << 1))
                for j in range(0, len(bits), 16):
                    words.append(sum(b << k for k, b in enumerate(bits[j:j + 16])))
        else:
            n = v
            while n:
                m = min(n, 16)
                words.append((m - 1) << 1)
                reads.append(m)
                n -= m
    return words, reads


def shift_read_bits(rx_words, read_lengths):
    """Concatenate the sampled bits of all read segments, in time order."""
    bits = []
    for w, n in zip(rx_words, read_lengths):
        bits += [(w >> (16 - n + k)) & 1 for k in range(n)]
    return bits


def bits_lsb(value, n):
    return [(value >> k) & 1 for k in range(n)]


def bits_msb(value, n):
    return [(value >> (n - 1 - k)) & 1 for k in range(n)]


# ------------------------------------------------------------------ SWD
def swd_request(apndp, rnw, a):
    """8-bit SWD request (time order). a = register address A[3:2] as 0..3."""
    a2, a3 = a & 1, (a >> 1) & 1
    return [1, apndp, rnw, a2, a3, (apndp + rnw + a2 + a3) & 1, 0, 1]


def swd_line_reset():
    return [("w", [1] * 56), ("w", [0] * 8)]


def swd_read(apndp, a):
    """Segments for an SWD read: request, turnaround, ACK(3), data(32), parity, turnaround."""
    return [("w", swd_request(apndp, 1, a)), ("r", 1), ("r", 3), ("r", 33), ("r", 1)]


def swd_write(apndp, a, value):
    data = bits_lsb(value, 32)
    return [("w", swd_request(apndp, 0, a)), ("r", 1), ("r", 3), ("r", 1),
            ("w", data + [sum(data) & 1]), ("w", [0, 0])]


def swd_parse_read(bits):
    """bits of one swd_read() -> (ack, value, parity_ok)."""
    ack = bits[1] | bits[2] << 1 | bits[3] << 2
    data = bits[4:36]
    value = sum(b << k for k, b in enumerate(data))
    return ack, value, (sum(data) & 1) == bits[36]


class SWDTarget:
    """SW-DP model: line reset, request parsing with parity, OK ACKs, DPIDR, CTRL/STAT with
    power-up acknowledge, SELECT, and an AP register file. Drives after CLK rising edges."""

    def __init__(self, dpidr=0x2BA01477):
        self.dpidr = dpidr
        self.dp = {1: 0, 2: 0}
        self.ap = {0: 0, 1: 0, 2: 0, 3: 0}
        self.state, self.saw_reset, self.ones = "reset", False, 0
        self.prev_clk, self.drive = 0, None
        self.log = []

    def step(self, clk, data):
        if clk and not self.prev_clk:
            self._rise(data)
        self.prev_clk = clk

    def _read_reg(self, apndp, a):
        if apndp:
            return self.ap[a]
        if a == 0:
            return self.dpidr
        if a == 1:                                       # CTRL/STAT: ACK the power-up requests
            v = self.dp[1]
            return v | ((v << 1) & 0xA0000000)
        return self.dp.get(a, 0)

    def _rise(self, b):
        st = self.state
        self.ones = self.ones + 1 if b else 0
        if st in ("reset", "idle") and self.ones >= 50:
            self.state, self.saw_reset = "reset", True
            return
        if st == "reset":
            if b == 0 and self.saw_reset:
                self.state = "idle"
        elif st == "idle":
            if b == 1:
                self.req, self.state = [1], "req"
        elif st == "req":
            self.req.append(b)
            if len(self.req) == 8:
                r = self.req
                ok = r[0] == 1 and r[6] == 0 and r[7] == 1 and (r[1] + r[2] + r[3] + r[4]) & 1 == r[5]
                self.state = "trn1" if ok else "idle"
                self.apndp, self.rnw, self.a = r[1], r[2], r[3] | r[4] << 1
        elif st == "trn1":
            self.ack, self.ai, self.drive, self.state = [1, 0, 0], 1, 1, "ack"
        elif st == "ack":
            if self.ai < 3:
                self.drive, self.ai = self.ack[self.ai], self.ai + 1
            elif self.rnw:
                v = self._read_reg(self.apndp, self.a)
                self.log.append(("read", self.apndp, self.a, v))
                self.tx = bits_lsb(v, 32) + [bin(v).count("1") & 1]
                self.drive, self.ti, self.state = self.tx[0], 1, "rdata"
            else:
                self.drive, self.state = None, "trnw"
        elif st == "rdata":
            if self.ti < 33:
                self.drive, self.ti = self.tx[self.ti], self.ti + 1
            else:
                self.drive, self.state = None, "trnr"
        elif st == "trnr":
            self.state = "idle"
        elif st == "trnw":
            self.wbits, self.state = [], "wdata"
        elif st == "wdata":
            self.wbits.append(b)
            if len(self.wbits) == 33:
                v = sum(x << k for k, x in enumerate(self.wbits[:32]))
                ok = (sum(self.wbits[:32]) & 1) == self.wbits[32]
                self.log.append(("write", self.apndp, self.a, v, ok))
                if ok:
                    (self.ap if self.apndp else self.dp)[self.a] = v
                self.state = "idle"


# ------------------------------------------------------------------ MDIO (clause 22)
def mdio_read(phy, reg):
    hdr = [0, 1, 1, 0] + bits_msb(phy, 5) + bits_msb(reg, 5)
    return [("w", [1] * 32), ("w", hdr), ("r", 2), ("r", 16)]


def mdio_write(phy, reg, value):
    hdr = [0, 1, 0, 1] + bits_msb(phy, 5) + bits_msb(reg, 5) + [1, 0] + bits_msb(value, 16)
    return [("w", [1] * 32), ("w", hdr)]


class MDIOPhy:
    """Clause-22 PHY management interface: preamble, ST/OP/PHYAD/REGAD, turnaround, 16-bit data."""

    def __init__(self, phyad=1, regs=None):
        self.phyad = phyad
        self.regs = dict(regs or {2: 0x0022, 3: 0x1622})
        self.state, self.ones = "pre", 0
        self.prev_clk, self.drive = 0, None
        self.log = []

    def step(self, clk, data):
        if clk and not self.prev_clk:
            self._rise(data)
        self.prev_clk = clk

    def _rise(self, b):
        st = self.state
        if st == "pre":
            if b:
                self.ones += 1
            elif self.ones >= 32:
                self.bits, self.state = [0], "hdr"
            else:
                self.ones = 0
        elif st == "hdr":
            self.bits.append(b)
            if len(self.bits) == 14:
                bt = self.bits
                op = (bt[2], bt[3])
                phy = sum(x << (4 - k) for k, x in enumerate(bt[4:9]))
                self.reg = sum(x << (4 - k) for k, x in enumerate(bt[9:14]))
                if bt[:2] != [0, 1] or phy != self.phyad or op not in ((1, 0), (0, 1)):
                    self.state, self.ones = "pre", 0
                elif op == (1, 0):
                    self.state = "ta_r1"
                else:
                    self.bits, self.state = [], "wr"
        elif st == "ta_r1":
            self.drive, self.state = 0, "ta_r2"
        elif st == "ta_r2":
            v = self.regs.get(self.reg, 0)
            self.log.append(("read", self.reg, v))
            self.tx = bits_msb(v, 16)
            self.drive, self.di, self.state = self.tx[0], 1, "rd"
        elif st == "rd":
            if self.di < 16:
                self.drive, self.di = self.tx[self.di], self.di + 1
            else:
                self.drive, self.state, self.ones = None, "pre", 0
        elif st == "wr":
            self.bits.append(b)
            if len(self.bits) == 18:
                v = sum(x << (15 - k) for k, x in enumerate(self.bits[2:]))
                self.regs[self.reg] = v
                self.log.append(("write", self.reg, v))
                self.state, self.ones = "pre", 0


def bidir_line(uio_out, uio_oe, bit, device_drive):
    """Level of a pulled-up bidirectional line on uio[bit]."""
    if (uio_oe >> bit) & 1:
        return (uio_out >> bit) & 1
    return 1 if device_drive is None else device_drive


# ------------------------------------------------------------------ PS/2
def ps2_wave(data, half=24, bad_parity=()):
    """Per-clock (clk, data) for device-to-host frames: start, 8 data LSB first, odd parity, stop.
    DATA changes in the middle of the CLK-high phase; the host reads it while CLK is low."""
    w = [(1, 1)] * (half * 4)
    for i, b in enumerate(data):
        par = 1 - (bin(b).count("1") & 1)
        if i in bad_parity:
            par ^= 1
        bits = [0] + bits_lsb(b, 8) + [par, 1]
        level = 1
        for bit in bits:
            w += [(1, level)] * (half // 2) + [(1, bit)] * (half - half // 2)
            level = bit
            w += [(0, bit)] * half
        w += [(1, 1)] * (half * 4)
    return w


# ------------------------------------------------------------------ 1-Wire
def crc8_maxim(data):
    crc = 0
    for byte in data:
        for _ in range(8):
            mix = (crc ^ byte) & 1
            crc >>= 1
            if mix:
                crc ^= 0x8C
            byte >>= 1
    return crc


def onewire_word(op, byte=0):
    """TX word for onewire.asm: op 0 = reset, 1 = write byte, 2 = read byte."""
    return op | ((~byte & 0xFF) << 2 if op == 1 else 0)


class OneWireDevice:
    """1-Wire slave (DS18B20-like ROM): presence pulse, READ ROM (0x33). Time in clocks."""

    def __init__(self, rom7, clocks_per_us):
        self.rom = list(rom7) + [crc8_maxim(rom7)]
        self.us = clocks_per_us
        self.t = 0
        self.pull, self.prev_line = False, 1
        self.fall_t = 0
        self.mode = "idle"
        self.events = {}
        self.rx = []
        self.tx = []
        self.log = []

    def step(self, master_low):
        self.t += 1
        t = self.t
        self.master_low_now = master_low
        for k in [k for k in self.events if k <= t]:
            for ev in self.events.pop(k):
                ev()
        line = 0 if (master_low or self.pull) else 1
        if self.prev_line and not line and not self.pull:          # master starts a slot
            self.fall_t = t
            if self.mode == "rx":
                self._at(t + 30 * self.us, self._sample)
            elif self.mode == "tx" and self.tx:
                if self.tx.pop(0) == 0:
                    self.pull = True
                    self._at(t + 30 * self.us, self._release)
                if not self.tx:
                    self.mode = "idle"
        elif not self.prev_line and line and self.mode != "presence":
            if t - self.fall_t >= 400 * self.us:                    # reset pulse ended
                self.log.append("reset")
                self.mode, self.rx = "presence", []
                self._at(t + 30 * self.us, self._pull_on)
                self._at(t + 150 * self.us, self._presence_done)
        self.prev_line = line
        return self.pull

    def _at(self, t, fn):
        self.events.setdefault(t, []).append(fn)

    def _pull_on(self):
        self.pull = True
        self.fall_t = self.t        # this low period is the device's own presence pulse

    def _release(self):
        self.pull = False

    def _presence_done(self):
        self.pull, self.mode = False, "rx"

    def _sample(self):
        line_low = self.master_low_now
        self.rx.append(0 if line_low else 1)
        if len(self.rx) == 8:
            cmd = sum(b << k for k, b in enumerate(self.rx))
            self.log.append(("cmd", cmd))
            self.rx = []
            if cmd == 0x33:
                self.mode = "tx"
                self.tx = [b for byte in self.rom for b in bits_lsb(byte, 8)]


# ------------------------------------------------------------------ SPI controller (for spi_target)
def spi_controller_wave(transactions, half=8):
    """Mode-0 controller. Returns (pins per clock as (mosi, sck, cs_n), rising-edge clock indices)."""
    w, rises = [(0, 0, 1)] * (half * 4), []
    for tx in transactions:
        w += [(0, 0, 0)] * half
        for byte in tx:
            for bit in bits_msb(byte, 8):
                w += [(bit, 0, 0)] * half
                rises.append(len(w))
                w += [(bit, 1, 0)] * half
        w += [(0, 0, 0)] * half + [(0, 0, 1)] * (half * 4)
    return w, rises


# ------------------------------------------------------------------ IR (NEC)
def nec_words(addr, cmd):
    """TX words for ir_tx.asm (lengths in 38 kHz carrier cycles)."""
    seq = [(1, 342), (0, 171)]
    for byte in (addr, ~addr & 0xFF, cmd, ~cmd & 0xFF):
        for bit in bits_lsb(byte, 8):
            seq += [(1, 21), (0, 64 if bit else 21)]
    seq.append((1, 21))
    return [(mark << 15) | (n - 1) for mark, n in seq]


class IRReceiver:
    """38 kHz IR receiver module: output low while carrier pulses are present."""

    def __init__(self, window):
        self.window, self.t, self.last = window, 0, -10 ** 9

    def step(self, led):
        self.t += 1
        if led:
            self.last = self.t
        return 0 if self.t - self.last < self.window else 1


def nec_decode(durations):
    """durations: alternating low/high from pulse_capture.asm, starting with the leader mark."""
    unit = durations[0] / 16
    assert 7 * unit < durations[1] < 9 * unit, "no NEC leader space"
    bits = [1 if durations[3 + 2 * i] > 2 * unit else 0 for i in range(32)]
    b = [sum(bits[8 * j + k] << k for k in range(8)) for j in range(4)]
    assert b[1] == ~b[0] & 0xFF and b[3] == ~b[2] & 0xFF, f"NEC check bytes wrong: {b}"
    return b[0], b[2]


# ------------------------------------------------------------------ Manchester
def manchester_frame(payload, preamble=2, sfd=0xD5):
    return [0x55] * preamble + [sfd] + list(payload) + [0x00, 0x00]   # trailing bytes flush RX


def manchester_find(bits, sfd=0xD5, nbytes=0):
    """Find the SFD in a decoded LSB-first bit stream; return the following nbytes."""
    pat = bits_lsb(sfd, 8)
    for i in range(len(bits) - 8):
        if bits[i:i + 8] == pat:
            s = i + 8
            return [sum(bits[s + 8 * j + k] << k for k in range(8)) for j in range(nbytes)]
    raise AssertionError("SFD not found")


def manchester_decode_wave(samples, half):
    """Independent decoder: lock on the first edge (a mid-bit edge of the preamble), then
    read the level in the middle of every second half-bit."""
    t0 = next(i for i in range(1, len(samples)) if samples[i] != samples[i - 1])
    bits, t = [], t0 + half // 2
    while t < len(samples):
        bits.append(samples[t])
        t += 2 * half
    return bits


# ------------------------------------------------------------------ UART with parity
def uart_wave_parity(data, period, odd=False, idle=64, gap=None, bad_parity=()):
    gap = period * 2 if gap is None else gap
    w = [1] * idle
    for i, b in enumerate(data):
        par = (bin(b).count("1") + int(odd)) & 1
        if i in bad_parity:
            par ^= 1
        for bit in [0] + bits_lsb(b, 8) + [par, 1]:
            w += [bit] * period
        w += [1] * gap
    return w + [1] * (period * 4)


def uart_decode_parity(samples, period):
    """Returns [(byte, parity_bit)] for 8-data + parity + stop frames."""
    out, i, n = [], 0, len(samples)
    while i < n and samples[i] == 0:
        i += 1
    while True:
        while i < n and samples[i] == 1:
            i += 1
        if i >= n:
            break
        mid = i + period // 2
        if mid + period * 10 >= n:
            break
        bits = [samples[mid + period * (k + 1)] for k in range(9)]
        assert samples[mid + period * 10] == 1, "framing error"
        out.append((sum(bits[k] << k for k in range(8)), bits[8]))
        i = mid + period * 10
    return out



# ------------------------------------------------------------------ SMBus PEC
def crc8_smbus(data):
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def i2c_pec_word(byte, start=False, stop=False, pec_reset=False, ack_bit=1):
    """TX word for programs/i2c_controller_pec.asm."""
    return ((int(start) << 15) | (int(stop) << 14) | (int(pec_reset) << 13)
            | ((byte & 0xFF) << 5) | ((ack_bit & 1) << 4))


# ------------------------------------------------------------------ I2C controller model
def i2c_controller_gen(ops, half, results):
    """External I2C controller as a generator. Send it (sda, scl) bus levels; it yields
    (sda_pull, scl_pull). ops: ("start",), ("write", byte), ("read", ack_bit), ("stop",).
    Waits while a target stretches SCL. results gets ACK bits (writes) and bytes (reads)."""
    sda_pull = scl_pull = False
    line = yield (False, False)

    def hold(n):
        nonlocal line
        for _ in range(n):
            line = yield (sda_pull, scl_pull)

    def clock_high():
        nonlocal line, scl_pull
        scl_pull = False
        line = yield (sda_pull, scl_pull)
        while line[1] == 0:                         # clock stretching
            line = yield (sda_pull, scl_pull)
        yield from hold(half)

    def bit_out(b):
        nonlocal sda_pull, scl_pull
        sda_pull = not b
        yield from hold(half)
        yield from clock_high()
        scl_pull = True

    yield from hold(half * 4)
    for op in ops:
        if op[0] == "start":
            sda_pull = False
            yield from hold(half)
            yield from clock_high()
            sda_pull = True
            yield from hold(half)
            scl_pull = True
            yield from hold(half)
        elif op[0] == "stop":
            sda_pull = True
            yield from hold(half)
            yield from clock_high()
            sda_pull = False
            yield from hold(half * 2)
        elif op[0] == "write":
            for b in bits_msb(op[1], 8):
                yield from bit_out(b)
            sda_pull = False
            yield from hold(half)
            scl_pull = False
            line = yield (sda_pull, scl_pull)
            while line[1] == 0:
                line = yield (sda_pull, scl_pull)
            results.append(line[0])                 # ACK bit
            yield from hold(half)
            scl_pull = True
        elif op[0] == "read":
            v = 0
            for _ in range(8):
                sda_pull = False
                yield from hold(half)
                scl_pull = False
                line = yield (sda_pull, scl_pull)
                while line[1] == 0:
                    line = yield (sda_pull, scl_pull)
                v = (v << 1) | line[0]
                yield from hold(half)
                scl_pull = True
            results.append(v)
            yield from bit_out(op[1])
    while True:
        yield (False, False)


class I2CTargetHost:
    """Host software for programs/i2c_target.asm: address match plus a 256-byte register map
    (first written byte = register pointer, auto-increment)."""

    def __init__(self, addr):
        self.addr, self.mem, self.ptr = addr, bytearray(256), 0
        self.expect_addr, self.mode = True, None
        self.events = []

    @staticmethod
    def reply(ack, tx_byte=None):
        w = 1 if ack else 0
        if tx_byte is not None:
            for k in range(8):
                w |= (1 - ((tx_byte >> (7 - k)) & 1)) << (k + 1)
        return w

    def on_rx(self, word):
        """Returns the reply word for a byte, or None for START/STOP markers."""
        if word in (0xFFFE, 0xFFFF):
            self.events.append("Sr" if word == 0xFFFE else "P")
            self.expect_addr = True
            return None
        b = word & 0xFF
        if self.expect_addr:
            self.expect_addr = False
            if b >> 1 != self.addr:
                self.mode = None
                return self.reply(False)
            if b & 1:
                self.mode = "tx"
                return self.reply(True, self.mem[self.ptr])
            self.mode = "ptr"
            return self.reply(True)
        if self.mode == "ptr":
            self.ptr, self.mode = b, "wr"
            return self.reply(True)
        if self.mode == "wr":
            self.mem[self.ptr] = b
            self.ptr = (self.ptr + 1) & 0xFF
            return self.reply(True)
        if self.mode == "tx":                        # echo of the byte just sent
            self.ptr = (self.ptr + 1) & 0xFF
            return self.reply(False, self.mem[self.ptr])
        return self.reply(False)


# ------------------------------------------------------------------ USB low speed
def usb_crc16(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc ^ 0xFFFF


def usb_packet(pid, data=None):
    """Bytes for usb_ls_tx.asm: SYNC, PID (+ check nibble), data + CRC16 for data packets."""
    pkt = [0x80, (pid & 0xF) | ((~pid & 0xF) << 4)]
    if data is not None:
        crc = usb_crc16(data)
        pkt += list(data) + [crc & 0xFF, crc >> 8]
    return pkt


def usb_ls_decode(levels, cpb):
    """Independent USB low-speed receiver. levels: per clock (D+, D-). cpb: clocks per bit.
    Returns [(bytes after SYNC, eop_bits)] - NRZI decode, destuffing, SE0 detection."""
    J, SE0 = (0, 1), (0, 0)
    packets, i, n = [], 0, len(levels)
    while True:
        while i < n and levels[i] == J:
            i += 1
        if i >= n:
            return packets
        t0, prev, bits, ones, k = i, J, [], 0, 0
        while True:
            c = int(t0 + k * cpb + cpb / 2)
            if c >= n:
                return packets
            st = levels[c]
            if st == SE0:
                e = c
                while e < n and levels[e] == SE0:
                    e += 1
                eop = (e - c + cpb / 2) / cpb
                break
            b = 1 if st == prev else 0
            prev = st
            k += 1
            if ones == 6:
                assert b == 0, "missing stuff bit"
                ones = 0
                continue
            ones = ones + 1 if b else 0
            bits.append(b)
        data = [sum(bits[8 * j + q] << q for q in range(8)) for j in range(len(bits) // 8)]
        assert data and data[0] == 0x80, f"bad SYNC {data[:1]}"
        packets.append((data[1:], round(eop, 1)))
        i = e


# ------------------------------------------------------------------ CAN
def can_crc15(bits):
    crc = 0
    for b in bits:
        nxt = b ^ ((crc >> 14) & 1)
        crc = (crc << 1) & 0x7FFF
        if nxt:
            crc ^= 0x4599
    return crc


def can_frame_bits(ident, data, rtr=0):
    """Unstuffed SOF .. CRC sequence of a standard (11-bit) data frame."""
    bits = [0] + bits_msb(ident, 11) + [rtr, 0, 0] + bits_msb(len(data), 4)
    for b in data:
        bits += bits_msb(b, 8)
    return bits + bits_msb(can_crc15(bits), 15)


def can_stuff(bits):
    out, run, last = [], 0, None
    for b in bits:
        out.append(b)
        run = run + 1 if b == last else 1
        last = b
        if run == 5:
            out.append(1 - b)
            last, run = 1 - b, 1
    return out


def can_tx_words(ident, data):
    """TX words for programs/can_tx.asm: header + stuffed frame + CRC delimiter."""
    bits = can_stuff(can_frame_bits(ident, data)) + [1]
    words = [len(bits) - 1]
    for i in range(0, len(bits), 16):
        words.append(sum(b << k for k, b in enumerate(bits[i:i + 16])))
    return words, bits


def can_decode(raw):
    """Decode frames from a raw sampled bit stream (can_rx.asm output).
    Returns [(ident, data, crc_ok, ack_bit)]. The stream starts on the first SOF."""
    raw = [1] * 11 + list(raw)
    frames, i = [], 11
    while True:
        while i < len(raw) and not (raw[i] == 0 and all(raw[i - 11:i])):   # SOF after bus idle
            i += 1
        if i >= len(raw):
            return frames
        unst, run, last, j = [], 0, None, i
        need = 19
        while len(unst) < need and j < len(raw):
            b = raw[j]
            j += 1
            if run == 5:
                run, last = 1, b
                continue
            run = run + 1 if b == last else 1
            last = b
            unst.append(b)
            if len(unst) == 19:
                dlc = sum(unst[15 + k] << (3 - k) for k in range(4))
                need = 19 + 8 * min(dlc, 8) + 15
        if j + 2 > len(raw):
            return frames
        ident = sum(unst[1 + k] << (10 - k) for k in range(11))
        dlc = sum(unst[15 + k] << (3 - k) for k in range(4))
        data = [sum(unst[19 + 8 * d + k] << (7 - k) for k in range(8)) for d in range(min(dlc, 8))]
        crc = sum(unst[need - 15 + k] << (14 - k) for k in range(15))
        frames.append((ident, data, crc == can_crc15(unst[:need - 15]), raw[j + 1]))
        i = j + 12


class CANNode:
    """CAN node model: hard sync on SOF, re-sync on recessive-to-dominant edges, sample point
    70 %, destuffing, CRC check, ACK in the ACK slot. It can also send one frame, joining
    the bus at the next SOF (arbitration)."""

    def __init__(self, clocks_per_bit, ack=True, send=None, bus_at_start=1):
        self.T, self.ack = clocks_per_bit, ack
        self.sp = int(0.7 * clocks_per_bit)
        self.tx_bits = (can_stuff(can_frame_bits(*send)) + [1]) if send else None
        self.state, self.prev = "idle", bus_at_start
        self.drive = 1
        self.received, self.lost, self.sent_ok = [], False, None

    def step(self, bus):
        fall = self.prev == 1 and bus == 0
        self.prev = bus
        if self.state == "idle":
            if fall:
                self._start()
            return self.drive
        self.phase += 1
        if fall and 2 < self.phase < self.T:       # re-sync to the edge
            if self.phase > self.T // 2:           # early edge: next bit starts now
                self.phase = self.T
            else:                                  # late edge: restart this bit
                self.phase = 0
        if self.phase >= self.T:
            self.phase = 0
            self.bit += 1
            self._bit_start()
        if self.phase == self.sp:
            self._sample(bus)
        return self.drive

    def _start(self):
        self.state, self.phase, self.bit = "frame", 0, 0
        self.unst, self.run, self.last, self.need = [], 0, None, 19
        self.sending = self.tx_bits is not None and not self.lost
        self.after = None
        self._bit_start()

    def _bit_start(self):
        self.drive = 1
        if self.sending and self.bit < len(self.tx_bits):
            self.drive = self.tx_bits[self.bit]
        if self.after == "ack_slot" and self.do_ack:
            self.drive = 0

    def _sample(self, b):
        if self.sending and self.bit < len(self.tx_bits) and self.tx_bits[self.bit] == 1 and b == 0:
            self.sending, self.lost = False, True   # lost arbitration
        if self.after is None:
            if self.run == 5:
                self.run, self.last = 1, b
                return
            self.run = self.run + 1 if b == self.last else 1
            self.last = b
            self.unst.append(b)
            if len(self.unst) == 19:
                dlc = sum(self.unst[15 + k] << (3 - k) for k in range(4))
                self.need = 19 + 8 * min(dlc, 8) + 15
            if len(self.unst) == self.need:
                self.after = "crc_delim"
        elif self.after == "crc_delim":
            u = self.unst
            self.crc_ok = sum(u[-15 + k] << (14 - k) for k in range(15)) == can_crc15(u[:-15])
            self.do_ack = self.ack and self.crc_ok and not self.sending
            self.after = "ack_slot"
        elif self.after == "ack_slot":
            u = self.unst
            ident = sum(u[1 + k] << (10 - k) for k in range(11))
            dlc = sum(u[15 + k] << (3 - k) for k in range(4))
            data = [sum(u[19 + 8 * d + k] << (7 - k) for k in range(8)) for d in range(min(dlc, 8))]
            if self.sending:
                self.sent_ok = (b == 0)
                self.tx_bits, self.sending = None, False
            else:
                self.received.append((ident, data, self.crc_ok))
            self.after, self.left = "eof", 9
        elif self.after == "eof":
            self.left -= 1
            if self.left == 0:
                self.state, self.drive = "idle", 1


# ------------------------------------------------------------------ HDLC / SDLC
def hdlc_fcs(data):
    """CRC-16/X-25 (HDLC FCS): reflected 0x1021, init 0xFFFF, final XOR 0xFFFF."""
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8408 if crc & 1 else crc >> 1
    return crc ^ 0xFFFF


def hdlc_frame(data):
    """Frame bytes as sent between flags: data + FCS (low byte first)."""
    fcs = hdlc_fcs(data)
    return list(data) + [fcs & 0xFF, fcs >> 8]


def hdlc_decode_wave(levels, cpb):
    """Independent NRZ HDLC decoder: sample mid-bit, find flags, delete zeros after five
    1s, split frames. Returns a list of byte lists (between flags, FCS included)."""
    t1 = next(i for i, v in enumerate(levels) if v == 1)        # line driven (marking)
    t0 = next(i for i in range(t1, len(levels)) if levels[i] == 0)
    bits = [levels[t] for t in range(t0 + cpb // 2, len(levels), cpb)]
    frames, cur, run, i = [], None, 0, 0
    while i < len(bits):
        if bits[i:i + 8] == [0, 1, 1, 1, 1, 1, 1, 0]:
            if cur:
                frames.append([sum(cur[8 * j + k] << k for k in range(8))
                               for j in range(len(cur) // 8)])
            cur, run, i = [], 0, i + 8
            continue
        if cur is not None:
            b = bits[i]
            if run == 5:
                if b == 1:                       # 7+ ones: abort / idle marking
                    cur = None
                run = 0
            else:
                cur.append(b)
                run = run + 1 if b else 0
        i += 1
    return frames


def hdlc_rx_frames(words):
    """Split hdlc_rx.asm RX words into frames (non-empty runs between markers)."""
    frames, cur = [], []
    for w in words:
        if w == 0xFFFF:
            if cur:
                frames.append(cur)
            cur = []
        else:
            cur.append(w >> 8)
    return frames


# ------------------------------------------------------------------ CAN, destuffed stream
def can_parse_destuffed(bits):
    """Parse a destuffed bit stream starting at SOF: (ident, data, crc_ok)."""
    assert bits[0] == 0, "no SOF"
    ident = sum(bits[1 + k] << (10 - k) for k in range(11))
    dlc = sum(bits[15 + k] << (3 - k) for k in range(4))
    n = 19 + 8 * min(dlc, 8)
    data = [sum(bits[19 + 8 * d + k] << (7 - k) for k in range(8)) for d in range(min(dlc, 8))]
    crc = sum(bits[n + k] << (14 - k) for k in range(15))
    return ident, data, crc == can_crc15(bits[:n])


# ================================================================== Phase 3 protocols
def sample_bits(levels, start, period, n):
    """n bits sampled mid-bit from a start edge index."""
    return [levels[int(start + period * (k + 0.5))] for k in range(n)]


def uart_frames(levels, period, nbits=8, parity=None, stop=1, idle_first=True):
    """Generic async serial decoder: returns [(byte, start_index)]; checks stop bits and
    optional parity ('even' / 'odd')."""
    out, i, n = [], 0, len(levels)
    if idle_first:
        while i < n and levels[i] == 0:
            i += 1
    total = 1 + nbits + (1 if parity else 0) + stop
    while True:
        while i < n and levels[i] == 1:
            i += 1
        if i + period * total >= n:
            return out
        bits = sample_bits(levels, i, period, total)
        if bits[0] != 0:
            i += 1
            continue
        b = sum(bits[1 + k] << k for k in range(nbits))
        if parity:
            p = (sum(bits[1:1 + nbits]) + bits[1 + nbits]) & 1
            assert p == (0 if parity == "even" else 1), "parity error"
        assert all(bits[total - stop:]), "stop bit low"
        out.append((b, i))
        i = int(i + period * (total - stop + 0.5))


# ---- DMX512
def dmx_decode(levels, period):
    """Split at BREAKs (>= 22 bit times low, then a MARK-AFTER-BREAK of >= 2 bit times) and
    decode the 8N2 slots of each packet."""
    n, i, breaks = len(levels), 0, []
    while i < n:
        if levels[i] == 0:
            j = i
            while j < n and levels[j] == 0:
                j += 1
            if j - i >= 22 * period:
                k = j
                while k < n and levels[k] == 1:
                    k += 1
                assert k - j >= 2 * period, "MARK AFTER BREAK too short"
                breaks.append((i, j))
            i = j
        else:
            i += 1
    packets = []
    for idx, (_, j) in enumerate(breaks):
        end = breaks[idx + 1][0] if idx + 1 < len(breaks) else n
        packets.append([b for b, _ in uart_frames(levels[j:end], period, stop=2,
                                                  idle_first=False)])
    return packets


# ---- LIN
def lin_pid(ident):
    p0 = (ident ^ (ident >> 1) ^ (ident >> 2) ^ (ident >> 4)) & 1
    p1 = 1 ^ ((ident >> 1) ^ (ident >> 3) ^ (ident >> 4) ^ (ident >> 5)) & 1
    return ident | (p0 << 6) | (p1 << 7)


def lin_checksum(data, pid=None):
    """Enhanced checksum (LIN 2.x) when pid is given, classic otherwise."""
    s = pid if pid is not None else 0
    for b in data:
        s += b
        s = (s & 0xFF) + (s >> 8)
    return ~s & 0xFF


def lin_words(ident, data):
    pid = lin_pid(ident)
    frame = [0x55, pid] + list(data) + [lin_checksum(data, pid)]
    return [(frame[0] << 1) | 1] + [b << 1 for b in frame[1:]], frame


def lin_decode(levels, period):
    """Split at BREAKs (>= 11 bit times low) and decode the 8N1 bytes after each."""
    n, i, breaks = len(levels), 0, []
    while i < n and levels[i] == 0:
        i += 1
    while i < n:
        if levels[i] == 0:
            j = i
            while j < n and levels[j] == 0:
                j += 1
            if j - i >= 11 * period:
                breaks.append((i, j))
            i = j
        else:
            i += 1
    frames = []
    for idx, (_, j) in enumerate(breaks):
        end = breaks[idx + 1][0] if idx + 1 < len(breaks) else n
        frames.append([b for b, _ in uart_frames(levels[j:end], period, idle_first=False)])
    return frames


# ---- Modbus RTU
def modbus_crc(data):
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


# ---- Wiegand
def wiegand26(facility, card):
    bits = [(facility >> (7 - k)) & 1 for k in range(8)] + [(card >> (15 - k)) & 1 for k in range(16)]
    even = sum(bits[:12]) & 1
    odd = 1 - (sum(bits[12:]) & 1)
    return [even] + bits + [odd]


def wiegand_words(bits):
    words = [len(bits) - 1]
    for i in range(0, len(bits), 16):
        chunk = bits[i:i + 16] + [0] * (16 - len(bits[i:i + 16]))
        words.append(sum(b << (15 - k) for k, b in enumerate(chunk)))
    return words


def wiegand_decode(d0, d1):
    bits, prev0, prev1 = [], 1, 1
    for a, b in zip(d0, d1):
        if prev0 == 1 and a == 0:
            bits.append(0)
        if prev1 == 1 and b == 0:
            bits.append(1)
        prev0, prev1 = a, b
    return bits


def wiegand26_check(bits):
    assert len(bits) == 26
    assert sum(bits[:13]) % 2 == 0 and sum(bits[13:]) % 2 == 1, "Wiegand parity"
    return sum(bits[1 + k] << (7 - k) for k in range(8)), sum(bits[9 + k] << (15 - k) for k in range(16))


# ---- DALI
def dali_decode(levels, half):
    """Forward frames: start bit then 16 bits, bi-phase (1 = low then high)."""
    frames, i, n = [], 0, len(levels)
    while i < n and levels[i] == 0:
        i += 1
    while True:
        while i < n and levels[i] == 1:
            i += 1
        if i + 34 * half >= n:
            return frames
        bits = []
        for k in range(17):
            a = levels[int(i + (2 * k + 0.5) * half)]
            b = levels[int(i + (2 * k + 1.5) * half)]
            assert a != b, "DALI code violation"
            bits.append(b)
        assert bits[0] == 1, "DALI start bit"
        frames.append(sum(bits[1 + k] << (15 - k) for k in range(16)))
        i = int(i + 34 * half)


# ---- I2S
def i2s_decode(bclk, ws, sd):
    """Philips I2S: sample SD on BCLK rising edges; a word starts one BCLK after WS changes.
    Returns [(channel, value)] with channel 'L' (WS 0) or 'R' (WS 1)."""
    out, prev_c, prev_ws, cur, cnt, chan = [], 0, None, 0, None, None
    for c, w, d in zip(bclk, ws, sd):
        if prev_c == 0 and c == 1:
            if cnt is not None:
                cur = (cur << 1) | d
                cnt += 1
                if cnt == 16:
                    out.append((chan, cur))
                    cnt = None
            if prev_ws is not None and w != prev_ws:
                cnt, cur, chan = 0, 0, "R" if w else "L"
                cnt = -1                    # the next rising edge carries the MSB
            prev_ws = w
            if cnt == -1:
                cnt = 0
                continue
        prev_c = c
    return out


# ---- Quadrature
QUAD_SEQ = [0b00, 0b01, 0b11, 0b10]          # (B << 1) | A, forward direction


def quad_wave(steps, hold):
    """steps: list of +1 / -1. Returns per-clock (A, B) levels."""
    s, w = 0, [(0, 0)] * hold
    for d in steps:
        s = (s + d) % 4
        st = QUAD_SEQ[s]
        w += [(st & 1, st >> 1)] * hold
    return w


def quad_count(states, start=0):
    pos, cur = 0, start
    for st in states:
        d = (QUAD_SEQ.index(st) - QUAD_SEQ.index(cur)) % 4
        assert d in (1, 3), "illegal quadrature step"
        pos += 1 if d == 1 else -1
        cur = st
    return pos


# ---- DShot
def dshot_frame(throttle, telemetry=0):
    v = (throttle << 1) | telemetry
    crc = (v ^ (v >> 4) ^ (v >> 8)) & 0xF
    return (v << 4) | crc


def dshot_decode(levels, tick):
    """Classify each high pulse: > 9 ticks = 1, else 0; frames split by long low gaps."""
    frames, bits, i, n = [], [], 0, len(levels)
    while i < n:
        if levels[i] == 1:
            j = i
            while j < n and levels[j] == 1:
                j += 1
            bits.append(1 if (j - i) > 9 * tick else 0)
            i = j
            k = i
            while k < n and levels[k] == 0:
                k += 1
            if k - i > 40 * tick or k >= n:
                frames.append(bits)
                bits = []
            i = k
        else:
            i += 1
    out = []
    for f in frames:
        assert len(f) == 16, len(f)
        v = sum(b << (15 - k) for k, b in enumerate(f))
        assert dshot_frame(v >> 5, (v >> 4) & 1) == v, "DShot CRC"
        out.append(v)
    return out


# ---- Microwire 93C46 (x16 organisation)
class EEPROM93C46:
    """Behavioural 93C46 (64 x 16): READ, EWEN, WRITE; leading zeros before the start bit
    ignored; SO = dummy 0 then data MSB first during READ."""

    def __init__(self):
        self.mem = [0xFFFF] * 64
        self.we = False
        self.prev_sk, self.prev_cs = 0, 0
        self.so = 1
        self.reset()

    def reset(self):
        self.bits, self.state, self.out = [], "start", []

    def step(self, cs, sk, si):
        if not cs:
            self.reset()
            self.so = 1
        elif self.prev_sk == 0 and sk == 1:
            self._rise(si)
        elif self.prev_sk == 1 and sk == 0 and self.out:
            self.so = self.out.pop(0)
        self.prev_sk, self.prev_cs = sk, cs

    def _rise(self, si):
        if self.state == "start":
            if si == 1:
                self.state = "cmd"
            return
        if self.state == "cmd":
            self.bits.append(si)
            if len(self.bits) == 8:            # 2 opcode + 6 address
                op, addr = self.bits[0] * 2 + self.bits[1], sum(self.bits[2 + k] << (5 - k) for k in range(6))
                if op == 0b10:
                    v = self.mem[addr]
                    self.out = [0] + [(v >> (15 - k)) & 1 for k in range(16)]
                    self.state = "read"
                elif op == 0b00 and addr >> 4 == 0b11:
                    self.we, self.state = True, "done"
                elif op == 0b01:
                    self.addr, self.state, self.bits = addr, "data", []
                else:
                    self.state = "done"
            return
        if self.state == "data":
            self.bits.append(si)
            if len(self.bits) == 16 and self.we:
                self.mem[self.addr] = sum(b << (15 - k) for k, b in enumerate(self.bits))
                self.state = "done"


def microwire_cmd(op, addr, data=None, start_first=False):
    """Bytes for microwire.asm: start bit, opcode, address (+ 16 data bits for WRITE, or 17
    read clocks for READ), padded to whole bytes with leading zeros (ignored by the device)
    or, with start_first, with trailing clocks (READ: the device just continues reading).
    Returns (bytes, index of the first bit after the address)."""
    bits = [1, (op >> 1) & 1, op & 1] + [(addr >> (5 - k)) & 1 for k in range(6)]
    if data is not None:
        bits += [(data >> (15 - k)) & 1 for k in range(16)]
    nread = 17 if op == 0b10 else 0
    total = len(bits) + nread
    pad = (-total) % 8
    if start_first:
        bits = bits + [0] * (nread + pad)
        lead = 0
    else:
        bits = [0] * pad + bits + [0] * nread
        lead = pad
    return [sum(bits[8 * j + k] << (7 - k) for k in range(8)) for j in range(len(bits) // 8)], lead + 9


# ---- RC-5 infrared (on ir_tx.asm)
def rc5_words(addr, cmd, toggle=0, half_cycles=32):
    """Mark/space words for ir_tx.asm: RC-5 bits are bi-phase, 1 = space then mark
    (889 us halves = 32 carrier cycles at 36 kHz)."""
    bits = [1, 1, toggle] + [(addr >> (4 - k)) & 1 for k in range(5)] + [(cmd >> (5 - k)) & 1 for k in range(6)]
    halves = []
    for b in bits:
        halves += [0, 1] if b else [1, 0]
    while halves and halves[0] == 0:
        halves.pop(0)
    runs = []
    for h in halves:
        if runs and runs[-1][0] == h:
            runs[-1][1] += half_cycles
        else:
            runs.append([h, half_cycles])
    return [(m << 15) | (n - 1) for m, n in runs], bits


def rc5_decode(durations):
    """durations from pulse_capture.asm (low, high, ...), receiver output low = mark."""
    unit = min(durations[:6])
    halves = []
    for k, d in enumerate(durations):
        level = 1 if k % 2 == 0 else 0           # 1 = mark (receiver low)
        halves += [level] * max(1, round(d / unit))
    halves = [0] + halves                         # the leading space of the first 1
    if len(halves) % 2:
        halves.append(0)
    bits = []
    for i in range(0, len(halves) - 1, 2):
        a, b = halves[i], halves[i + 1]
        assert a != b, "RC-5 code violation"
        bits.append(1 if (a, b) == (0, 1) else 0)
    bits = bits[:14]
    assert bits[:2] == [1, 1]
    return sum(bits[3 + k] << (4 - k) for k in range(5)), sum(bits[8 + k] << (5 - k) for k in range(6)), bits[2]


# ---- Sony SIRC infrared (written from the protocol definition, independent of the engine)
def sirc_words(cmd, addr, nbits=12, unit=24):
    """Mark/space words for ir_tx.asm. SIRC: 40 kHz carrier, unit T = 600 us = 24 carrier
    cycles; header mark 4T, space 1T; each bit LSB first: mark 2T (1) or 1T (0), space 1T.
    12-bit frame = 7-bit command + 5-bit address."""
    alen = nbits - 7
    bits = [(cmd >> k) & 1 for k in range(7)] + [(addr >> k) & 1 for k in range(alen)]
    seq = [(1, 4 * unit), (0, unit)]
    for b in bits:
        seq += [(1, (2 if b else 1) * unit), (0, unit)]
    seq[-1] = (0, 8 * unit)                      # trailing space before the next frame
    return [(mark << 15) | (n - 1) for mark, n in seq], bits


def sirc_decode(durations, nbits=12):
    """durations from pulse_capture.asm: low (mark), high (space), ... The header is the
    first mark longer than 3 units; the unit is taken from the space after it."""
    k = 0
    while k + 1 < len(durations):
        if k % 2 == 0 and durations[k] > 3 * durations[k + 1]:
            break
        k += 1
    unit = durations[k + 1]
    marks = durations[k + 2::2][:nbits]
    assert len(marks) == nbits, "short frame"
    bits = []
    for m in marks:
        r = m / unit
        assert 0.6 < r < 2.6, "mark length out of range"
        bits.append(1 if r > 1.5 else 0)
    cmd = sum(b << i for i, b in enumerate(bits[:7]))
    addr = sum(b << i for i, b in enumerate(bits[7:]))
    return cmd, addr


# ---- SBUS (Futaba): 16 x 11-bit channels packed LSB first into 22 bytes
def sbus_frame(channels, ch17=0, ch18=0, lost=0, failsafe=0):
    assert len(channels) == 16 and all(0 <= c < 2048 for c in channels)
    acc = sum(c << (11 * i) for i, c in enumerate(channels))
    data = [(acc >> (8 * k)) & 0xFF for k in range(22)]
    flags = ch17 | (ch18 << 1) | (lost << 2) | (failsafe << 3)
    return [0x0F] + data + [flags, 0x00]


def sbus_parse(frame):
    assert len(frame) == 25 and frame[0] == 0x0F and frame[24] == 0x00, "SBUS framing"
    acc = sum(b << (8 * k) for k, b in enumerate(frame[1:23]))
    ch = [(acc >> (11 * i)) & 0x7FF for i in range(16)]
    f = frame[23]
    return ch, dict(ch17=f & 1, ch18=(f >> 1) & 1, lost=(f >> 2) & 1, failsafe=(f >> 3) & 1)


# ---- DHT11 / DHT22 (AM2302) single-wire sensor
def dht_bytes(humidity, temperature, dht11=False):
    """Sensor payload. DHT22: tenths, temperature sign in bit 15. DHT11: integer + decimal
    bytes."""
    if dht11:
        h, t = int(humidity), int(temperature)
        d = [h, round((humidity - h) * 10), t, round((temperature - t) * 10)]
    else:
        h = round(humidity * 10)
        t = round(abs(temperature) * 10) | (0x8000 if temperature < 0 else 0)
        d = [h >> 8, h & 0xFF, t >> 8, t & 0xFF]
    return d + [sum(d) & 0xFF]


def dht_parse(b, dht11=False):
    assert len(b) == 5 and (sum(b[:4]) & 0xFF) == b[4], "DHT checksum"
    if dht11:
        return b[0] + b[1] / 10, b[2] + b[3] / 10
    t = ((b[2] & 0x7F) << 8 | b[3]) / 10
    return ((b[0] << 8) | b[1]) / 10, -t if b[2] & 0x80 else t


class DHTSensor:
    """Sensor side of the DHT wire, written from the datasheet timing. step(host_low)
    returns True while the sensor pulls the line low. A start pulse is accepted after the
    line has been low for min_start_us and released."""

    def __init__(self, payload, clocks_per_us, min_start_us=800):
        self.cpu, self.min_start = clocks_per_us, min_start_us * clocks_per_us
        self.bits = [(byte >> (7 - k)) & 1 for byte in payload for k in range(8)]
        self.low_run, self.seq, self.t, self.pull, self.frames = 0, None, 0, False, 0

    def _build(self):
        us = self.cpu
        seq = [(False, 30 * us), (True, 80 * us), (False, 80 * us)]
        for b in self.bits:
            seq += [(True, 50 * us), (False, (70 if b else 27) * us)]
        seq += [(True, 50 * us)]
        return seq

    def step(self, host_low):
        if self.seq is None:
            if host_low:
                self.low_run += 1
            else:
                if self.low_run >= self.min_start:
                    self.seq, self.t = self._build(), 0
                self.low_run = 0
            self.pull = False
            return False
        level, n = self.seq[0]
        self.pull = level
        self.t += 1
        if self.t >= n:
            self.seq.pop(0)
            self.t = 0
            if not self.seq:
                self.seq, self.frames = None, self.frames + 1
        return self.pull


# ---- HDMI-CEC
def cec_words(blocks):
    """TX words for cec_tx.asm: header (CEC bits - 1), then the symbols MSB first. Each
    block is 8 data bits, EOM (1 on the last block) and the ACK slot. Directed message
    (destination != 15): ACK slot symbol '1'. Broadcast: the ACK bit is sent as data 1."""
    directed = (blocks[0] & 0x0F) != 0x0F
    sym, nbits = [], 0
    for i, b in enumerate(blocks):
        for v in [(b >> (7 - k)) & 1 for k in range(8)] + [1 if i == len(blocks) - 1 else 0]:
            sym += [0, v]
        sym += [1] if directed else [0, 1]
        nbits += 10
    words = [nbits - 1]
    for i in range(0, len(sym), 16):
        chunk = sym[i:i + 16]
        chunk += [0] * (16 - len(chunk))
        words.append(sum(v << (15 - k) for k, v in enumerate(chunk)))
    return words


class CECFollower:
    """A CEC device, written from the HDMI-CEC bit timing: classifies each low pulse
    (start > 3.5 ms, 0 > 1.0 ms, else 1), collects blocks, and acknowledges blocks of a
    message whose destination is its logical address by holding the line low to 1.5 ms
    in the ACK slot. step(line_low) returns True while it pulls the line low."""

    def __init__(self, address, clocks_per_ms):
        self.addr, self.cpm = address, clocks_per_ms
        self.prev_low, self.low_run, self.pull_left = False, 0, 0
        self.bits, self.in_frame, self.blocks, self.messages, self.dest = [], False, [], [], None

    def step(self, line_low):
        pull = self.pull_left > 0
        if pull:
            self.pull_left -= 1
        if line_low and not self.prev_low:                  # falling edge
            self.low_run = 0
            n = len(self.bits)
            if self.in_frame and n == 9 and self.dest == self.addr and self.addr != 0x0F:
                self.pull_left = int(1.5 * self.cpm)       # ACK: hold low 1.5 ms
                pull = True
        if line_low:
            self.low_run += 1
        elif self.prev_low:                                 # rising edge: classify
            ms = self.low_run / self.cpm
            if ms > 3.5:
                self.in_frame, self.bits, self.blocks, self.dest = True, [], [], None
            elif self.in_frame:
                self.bits.append(0 if ms > 1.0 else 1)
                data = sum(v << (7 - k) for k, v in enumerate(self.bits[:8]))
                if len(self.bits) == 8 and not self.blocks:
                    self.dest = data & 0x0F                 # header: known before its ACK
                if len(self.bits) == 10:
                    self.blocks.append(data)
                    if self.bits[8]:                        # EOM
                        self.messages.append(self.blocks)
                        self.in_frame = False
                    self.bits = []
        self.prev_low = line_low
        return pull


# ---- SENT (SAE J2716)
SENT_CRC4_TABLE = [0, 13, 7, 10, 14, 3, 9, 4, 1, 12, 6, 11, 15, 2, 8, 5]


def sent_crc4(data_nibbles, legacy=False):
    """SAE J2716 CRC-4 (x^4+x^3+x^2+1, seed 5) over the data nibbles (not the status).
    Recommended method: one extra zero nibble at the end; legacy method: none."""
    crc = 5
    for n in data_nibbles:
        crc = SENT_CRC4_TABLE[crc] ^ n
    return crc if legacy else SENT_CRC4_TABLE[crc]


def sent_frame_words(status, data):
    assert len(data) == 6
    nib = [status] + list(data) + [sent_crc4(data)]
    return [sum(v << (12 - 4 * k) for k, v in enumerate(nib[i:i + 4])) for i in (0, 4)]


def sent_decode(levels):
    """Falling edge to falling edge periods; the sync pulse (56 ticks) gives the tick; each
    nibble = period / tick - 12. Returns [(status, data, crc_ok)]."""
    falls = [i for i in range(1, len(levels)) if levels[i - 1] == 1 and levels[i] == 0]
    per = [b - a for a, b in zip(falls, falls[1:])]
    frames, k = [], 0
    while k < len(per):
        if k + 9 <= len(per) and per[k] > 1.9 * max(per[k + 1:k + 9]):       # sync 56 vs <= 27
            tick = per[k] / 56
            nib = [round(p / tick) - 12 for p in per[k + 1:k + 9]]
            assert all(0 <= v <= 15 for v in nib), nib
            frames.append((nib[0], nib[1:7], nib[7] == sent_crc4(nib[1:7])))
            k += 9
        else:
            k += 1
    return frames


# ---- PDM microphones
class PDMMic:
    """Second-order sigma-delta modulator (one bit per PDM clock) on a sine input, like a
    MEMS microphone. edge: 'rise' (drives after the rising edge) or 'fall'."""

    def __init__(self, freq, amp, rate, edge, delay=1):
        import math
        self.math, self.f, self.a, self.rate, self.edge, self.delay = math, freq, amp, rate, edge, delay
        self.n, self.i1, self.i2, self.out, self.drive_t = 0, 0.0, 0.0, 0, None
        self.prev_clk = 0

    def _next_bit(self):
        x = self.a * self.math.sin(2 * self.math.pi * self.f * self.n / self.rate)
        self.n += 1
        fb = 1.0 if self.out else -1.0
        self.i1 += x - fb
        self.i2 += self.i1 - fb
        self.out = 1 if self.i2 >= 0 else 0
        return self.out

    def step(self, clk):
        """Returns the level driven this clock, or None while tri-stated."""
        rose, fell = clk and not self.prev_clk, (not clk) and self.prev_clk
        self.prev_clk = clk
        if (rose and self.edge == "rise") or (fell and self.edge == "fall"):
            self.bit, self.drive_t = self._next_bit(), self.delay
        if self.drive_t is None:
            return None
        if self.drive_t > 0:                       # output delay after the edge
            self.drive_t -= 1
            return None
        active = clk if self.edge == "rise" else not clk
        return self.bit if active else None


def pdm_split(words, n_ch=2):
    bits = [(w >> (15 - k)) & 1 for w in words for k in range(16)]
    return [bits[c::n_ch] for c in range(n_ch)]


def pdm_tone(bits, rate, decim=32):
    """Boxcar decimation, then the strongest DFT bin: returns (frequency, amplitude)."""
    import cmath
    import math
    pcm = [2 * sum(bits[i:i + decim]) / decim - 1 for i in range(0, len(bits) - decim + 1, decim)]
    pcm = pcm[8:]                                  # drop the start-up transient (8 samples)
    n, fs = len(pcm), rate / decim
    best = max(range(1, n // 2), key=lambda k: abs(sum(v * cmath.exp(-2j * math.pi * k * i / n)
                                                       for i, v in enumerate(pcm))))
    mag = abs(sum(v * cmath.exp(-2j * math.pi * best * i / n) for i, v in enumerate(pcm))) * 2 / n
    return best * fs / n, mag


# ---- Quad-SPI flash (Fast Read Quad Output, 0x6B), written from the datasheet sequence
class QSPIFlash:
    """Mode-0 serial flash: 8-bit command and 24-bit address sampled on IO0 at SCK rising
    edges, 8 dummy clocks, then one nibble per clock on IO3..IO0, driven after each falling
    edge, high nibble first, address incrementing. step(sck, cs_n, io0) -> nibble or None."""

    def __init__(self, mem):
        self.mem, self.prev_sck, self.state, self.reads = mem, 0, "idle", []

    def step(self, sck, cs_n, io0):
        rose, fell = sck and not self.prev_sck, (not sck) and self.prev_sck
        self.prev_sck = sck
        if cs_n:
            self.state, self.drive = "idle", None
            return None
        if self.state == "idle":
            self.state, self.shift, self.n, self.drive = "cmd", 0, 0, None
        if rose and self.state in ("cmd", "dummy"):
            if self.state == "cmd":
                self.shift = (self.shift << 1) | io0
                self.n += 1
                if self.n == 32:
                    assert self.shift >> 24 == 0x6B, "unsupported command %02X" % (self.shift >> 24)
                    self.addr, self.state, self.n = self.shift & 0xFFFFFF, "dummy", 0
                    self.reads.append(self.addr)
            else:
                self.n += 1
                if self.n == 8:
                    self.state, self.nib = "data", 0
        if fell and self.state == "data":
            byte = self.mem.get(self.addr + self.nib // 2, 0xFF)
            self.drive = (byte >> 4) if self.nib % 2 == 0 else (byte & 0xF)
            self.nib += 1
        return self.drive if self.state == "data" else None
