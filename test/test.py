# SPDX-FileCopyrightText: © 2024 Tiny Tapeout
# SPDX-License-Identifier: Apache-2.0

import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge, Timer

NUM_VOTERS = 10


# ----------------------------------------------------------------------------
# Python reference models of every voter. `d` is the 9-bit vector, d[0] is LSB.
# ----------------------------------------------------------------------------
def b(d, i):
    return (d >> i) & 1


def _aoi(d):
    """The four AND-OR-INVERT terms shared by several voters."""
    a1 = 1 - ((b(d, 3) & b(d, 2)) | (b(d, 1) & b(d, 0)))
    a2 = 1 - ((b(d, 4) & b(d, 3)) | (b(d, 2) & b(d, 1)))
    a3 = 1 - ((b(d, 7) & b(d, 6)) | (b(d, 5) & b(d, 4)))
    a4 = 1 - ((b(d, 8) & b(d, 7)) | (b(d, 6) & b(d, 5)))
    return a1, a2, a3, a4


def accurate_majority(d):
    return int(bin(d).count("1") >= 5)


def conv_nand(d):
    a1, a2, a3, a4 = _aoi(d)
    return 1 - ((a1 | a2) & (a3 | a4))


def conv_nor(d):
    a1 = 1 - ((b(d, 3) | b(d, 2)) & (b(d, 1) | b(d, 0)))
    a2 = 1 - ((b(d, 4) | b(d, 3)) & (b(d, 2) | b(d, 1)))
    a3 = 1 - ((b(d, 7) | b(d, 6)) & (b(d, 5) | b(d, 4)))
    a4 = 1 - ((b(d, 8) | b(d, 7)) & (b(d, 6) | b(d, 5)))
    return 1 - ((a1 & a2) | (a3 & a4))


def conv_aoi(d):
    a1, a2, a3, a4 = _aoi(d)
    return 1 - ((a1 & a2) | (a3 & a4))


def prop_aoi_1(d):
    a1 = b(d, 8) & b(d, 7) & b(d, 6) & b(d, 5)
    a2 = b(d, 4) | b(d, 3) | b(d, 2) | b(d, 1)
    f1 = a1 & (a2 | b(d, 0))
    f2 = conv_aoi(d)
    b1 = b(d, 0) & b(d, 1) & b(d, 2) & b(d, 3)
    b2 = b(d, 4) | b(d, 5) | b(d, 6) | b(d, 7)
    f3 = b1 & (b2 | b(d, 8))
    return f1 | f2 | f3


def prop_aoi_2(d):
    a1, a2, a3, a4 = _aoi(d)
    f2 = 1 - ((a1 & a2) | (a3 & a4))
    f1 = 1 - (a1 | a2)
    f3 = 1 - (a3 | a4)
    return f1 | f2 | f3


def _permute(d, msb_first_indices):
    """Build a vector from a Verilog-style concatenation {d[i8], ..., d[i0]}."""
    out = 0
    for i, src in enumerate(reversed(msb_first_indices)):
        out |= b(d, src) << i
    return out


def conv_nand_mod(d):
    d1 = _permute(d, [4, 3, 5, 8, 0, 6, 2, 1, 7])
    d2 = _permute(d, [1, 5, 8, 2, 4, 7, 6, 3, 0])
    f0, f1, f2 = conv_nand(d), conv_nand(d1), conv_nand(d2)
    return (f0 & f1) | (f1 & f2) | (f0 & f2)


def hybrid_f0_f1_fb(d):
    f0, f1, fb = conv_nand(d), conv_nor(d), conv_aoi(d)
    return (f0 & f1) | (f1 & fb) | (f0 & fb)


def hybrid_f0_f1_p1(d):
    f0, f1 = conv_nand(d), conv_nor(d)
    return f0 if f0 == f1 else prop_aoi_1(d)


def hybrid_f0_f1_p2(d):
    f0, f1 = conv_nand(d), conv_nor(d)
    return f0 if f0 == f1 else prop_aoi_2(d)


VOTERS = [
    accurate_majority,  # 0
    conv_nand,          # 1
    conv_nor,           # 2
    conv_aoi,           # 3
    prop_aoi_1,         # 4
    prop_aoi_2,         # 5
    conv_nand_mod,      # 6
    hybrid_f0_f1_fb,    # 7
    hybrid_f0_f1_p1,    # 8
    hybrid_f0_f1_p2,    # 9
]


def voter(sel, d):
    return VOTERS[sel](d) if sel < NUM_VOTERS else 0


class Model:
    """Cycle-accurate model of the DBI encoder."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.dout = 0
        self.flag = 0

    def vector(self, din):
        return ((din ^ self.dout) << 1) | self.flag

    def step(self, din, sel):
        d = self.vector(din)
        flag = voter(sel, d)
        self.dout = (~din & 0xFF) if flag else din
        self.flag = flag


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
async def start(dut, sel=0):
    clock = Clock(dut.clk, 10, unit="us")
    cocotb.start_soon(clock.start())
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = sel << 1
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 2)


async def apply_reset(dut, sel):
    dut.rst_n.value = 0
    dut.ui_in.value = 0
    dut.uio_in.value = sel << 1
    await ClockCycles(dut.clk, 3)
    dut.rst_n.value = 1
    await Timer(1, unit="us")


async def send_word(dut, model, din, sel):
    """Drive one word, check the combinational flags, clock it, check the registers."""
    dut.ui_in.value = din
    dut.uio_in.value = sel << 1
    await Timer(1, unit="us")  # let combinational logic settle

    # Combinational diagnostics (computed from the current din and stored codeword)
    d = model.vector(din)
    exp_acc = accurate_majority(d)
    exp_sel = voter(sel, d)
    uio = int(dut.uio_out.value)
    assert (uio >> 5) & 1 == exp_acc, f"ACC_FLAG sel={sel} din={din:#04x} d={d:#05x}"
    assert (uio >> 6) & 1 == (exp_sel ^ exp_acc), f"VOTER_ERR sel={sel} din={din:#04x} d={d:#05x}"

    model.step(din, sel)
    await RisingEdge(dut.clk)
    await Timer(1, unit="us")

    assert int(dut.uo_out.value) == model.dout, (
        f"dout mismatch sel={sel} din={din:#04x}: got {int(dut.uo_out.value):#04x}, "
        f"exp {model.dout:#04x}"
    )
    assert int(dut.uio_out.value) & 1 == model.flag, f"INV_FLAG mismatch sel={sel} din={din:#04x}"

    # Receiver side must always recover the original data
    flag = int(dut.uio_out.value) & 1
    dout = int(dut.uo_out.value)
    recovered = (~dout & 0xFF) if flag else dout
    assert recovered == din, f"decode failed sel={sel} din={din:#04x}"
    return exp_acc ^ exp_sel


# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------
@cocotb.test()
async def test_reset_and_pin_directions(dut):
    dut._log.info("Reset state and IO direction")
    await start(dut)
    assert int(dut.uo_out.value) == 0
    assert int(dut.uio_out.value) & 1 == 0
    # uio[0], uio[5], uio[6] are outputs; uio[1..4] and uio[7] are inputs
    assert int(dut.uio_oe.value) == 0b01100001


@cocotb.test()
async def test_accurate_known_vectors(dut):
    dut._log.info("Hand-checked vectors with the accurate voter (sel=0)")
    await start(dut, sel=0)
    model = Model()

    # After reset: codeword = 0, so d = {din, 0}; majority of ones in din decides.
    # 0x00 -> 0 ones -> no invert -> dout=0x00 flag=0
    await send_word(dut, model, 0x00, 0)
    assert int(dut.uo_out.value) == 0x00 and int(dut.uio_out.value) & 1 == 0
    # 0xFF vs previous 0x00 -> d = {0xFF, 0} has 8 ones -> invert -> dout=0x00 flag=1
    await send_word(dut, model, 0xFF, 0)
    assert int(dut.uo_out.value) == 0x00 and int(dut.uio_out.value) & 1 == 1
    # 0xFF again: prev dout=0x00, prev flag=1 -> d = {0xFF,1} -> invert -> dout=0x00 flag=1
    await send_word(dut, model, 0xFF, 0)
    assert int(dut.uo_out.value) == 0x00 and int(dut.uio_out.value) & 1 == 1


@cocotb.test()
async def test_accurate_random(dut):
    dut._log.info("Random data with the accurate voter, VOTER_ERR must stay 0")
    await start(dut, sel=0)
    model = Model()
    random.seed(1)
    for _ in range(500):
        err = await send_word(dut, model, random.getrandbits(8), 0)
        assert err == 0


@cocotb.test()
async def test_all_voters_random(dut):
    dut._log.info("Every voter against its Python reference model")
    await start(dut, sel=0)
    random.seed(2)
    for sel in range(NUM_VOTERS):
        await apply_reset(dut, sel)
        model = Model()
        errors = 0
        for _ in range(400):
            errors += await send_word(dut, model, random.getrandbits(8), sel)
        dut._log.info(f"voter {sel} ({VOTERS[sel].__name__}): {errors}/400 decisions differ from accurate")


@cocotb.test()
async def test_voters_exhaustive_d(dut):
    dut._log.info("All 512 d-vectors for every voter (combinational diagnostics)")
    await start(dut, sel=0)
    # With codeword = 0 after reset: d = {din, 0}. Walk all 256 din values from reset
    # state, plus the same with flag=1 reached via a prior inversion.
    for sel in range(NUM_VOTERS):
        for din in range(256):
            await apply_reset(dut, sel)
            model = Model()
            await send_word(dut, model, din, sel)
        # Reach flag=1 state, then sweep
        for din in range(256):
            await apply_reset(dut, sel)
            model = Model()
            await send_word(dut, model, 0xFF, sel)
            await send_word(dut, model, din, sel)


@cocotb.test()
async def test_invalid_select_never_inverts(dut):
    dut._log.info("sel = 10..15 must never invert")
    await start(dut, sel=0)
    random.seed(3)
    for sel in range(NUM_VOTERS, 16):
        await apply_reset(dut, sel)
        model = Model()
        for _ in range(100):
            din = random.getrandbits(8)
            await send_word(dut, model, din, sel)
            assert int(dut.uio_out.value) & 1 == 0
            assert int(dut.uo_out.value) == din
