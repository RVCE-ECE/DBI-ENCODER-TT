<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

This project is a 9-bit Data Bus Inversion (DBI) encoder. It sends an 8-bit input word onto an 8-bit output bus, optionally inverted, together with a one-bit flag that tells the receiver whether the word was inverted. The goal of DBI is to reduce switching activity on the bus, so the encoder decides each cycle whether inverting the data causes fewer transitions than sending it as is.

**Datapath**

1. The previous registered codeword is `{dout[7:0], inv_flag}`.
2. Each bit of the new input `din` is XORed with the matching bit of the previous `dout`. The previous `inv_flag` is kept as bit 0. This gives a 9-bit vector `d` in which a `1` marks a bit that would toggle.
3. A *voter* looks at `d` and decides whether a majority of the 9 bits toggle (at least 5 ones). If so, the word is inverted, otherwise it is sent unchanged.
4. The word `din` is inverted or passed through according to the voter's decision, and `{encoded data, flag}` is stored in a 9-bit register on the rising clock edge.
5. The register drives `uo[7:0]` (encoded data) and `uio[0]` (the DBI flag).

The register is cleared to zero by reset (`rst_n` low, asynchronous).

**Selectable voter**

The accurate majority function is expensive in hardware, so the design includes several approximate voters built from AOI, NAND and NOR gate networks. All voters run in parallel on the same `d`, and the 4-bit select input `uio[4:1]` chooses which one drives the encoder:

| `sel` | Voter |
|-------|-------|
| 0 | `accurate_majority` (exact count of ones >= 5) |
| 1 | `conv_nand` |
| 2 | `conv_nor` |
| 3 | `conv_aoi` |
| 4 | `prop_aoi_1` |
| 5 | `prop_aoi_2` |
| 6 | `conv_nand_mod` (three permuted `conv_nand` voters combined by majority) |
| 7 | `hybrid_f0_f1_fb` (majority of `conv_nand`, `conv_nor`, `conv_aoi`) |
| 8 | `hybrid_f0_f1_p1` (`conv_nand` and `conv_nor` agree, otherwise `prop_aoi_1`) |
| 9 | `hybrid_f0_f1_p2` (`conv_nand` and `conv_nor` agree, otherwise `prop_aoi_2`) |
| 10-15 | Never invert (flag is always 0) |

The accurate voter is always evaluated, so the chip also reports the exact decision for the current word and whether the selected approximate voter disagreed with it. This makes it easy to measure the error rate of each approximate voter on real input patterns.

**Pins**

| Pin | Direction | Function |
|-----|-----------|----------|
| `ui[7:0]` | in | `din`, data to encode |
| `uo[7:0]` | out | `dout`, registered encoded data |
| `uio[0]` | out | `INV_FLAG`, registered DBI flag |
| `uio[4:1]` | in | `sel`, voter select |
| `uio[5]` | out | `ACC_FLAG`, accurate voter's decision for the current `din` |
| `uio[6]` | out | `VOTER_ERR`, `1` if the selected voter differs from the accurate voter for the current `din` |
| `uio[7]` | unused | |

## How to test

1. Apply `rst_n = 0` for a few clock cycles, then release it. `dout` and `INV_FLAG` read 0 after reset.
2. Set `uio[4:1]` to the voter you want to test (use 0 for the exact reference).
3. Put a byte on `ui[7:0]`. Combinationally, `ACC_FLAG` and `VOTER_ERR` already show the accurate decision and whether the selected voter differs for this word, based on the current `din` and the previously registered output.
4. On the next rising clock edge, `uo[7:0]` and `INV_FLAG` update to the encoded word. The receiver recovers the original data with `din = INV_FLAG ? ~dout : dout`.
5. Repeat with different data. To compare voters, send the same data sequence once per `sel` value and count how often `VOTER_ERR` is high. With `sel = 0`, `VOTER_ERR` is always 0.

Keep `sel` stable while a sequence runs, because the encoded history depends on which voter was used.

## External hardware

None. A logic analyzer or microcontroller to drive `ui` and `sel` and read `uo` and `uio` is helpful but not required.
