![GDS](../../workflows/gds/badge.svg) ![Docs](../../workflows/docs/badge.svg) ![Test](../../workflows/test/badge.svg) ![FPGA](../../workflows/fpga/badge.svg)

# Approximate Majority Voter DBI Encoder

## Project Overview

This project implements a 9-bit Data Bus Inversion (DBI) encoder with a selectable accurate or approximate majority voter, written in Verilog HDL.

DBI is a low-power bus encoding technique. Each cycle, the encoder checks how many bus lines would toggle if the new word were sent as is. If a majority would toggle, it sends the inverted word instead and raises a one-bit DBI flag so the receiver can undo the inversion. This keeps the number of transitions on the bus low.

The majority decision is the most expensive part of a DBI encoder. This design places one accurate majority voter and nine approximate voters, built from AOI, NAND and NOR gate networks, on the same chip. A 4-bit select input chooses which voter drives the encoder, and the chip reports on every word whether the selected voter disagreed with the accurate one.

The design is developed for the Tiny Tapeout platform, targeting the GlobalFoundries GF180MCU (gf180mcuD) standard-cell technology.

## Objectives

- Design a 9-bit DBI encoder using Verilog HDL.
- Implement an accurate 9-input majority voter and several low-cost approximate voters.
- Allow the active voter to be selected at run time.
- Report the accurate decision and the voter error for every word, so approximate voters can be measured on silicon.
- Verify the functionality using Cocotb-based simulation.
- Implement the design through the Tiny Tapeout RTL-to-GDS flow on GF180MCU.

## Working Principle

1. The previous registered codeword is `{dout[7:0], inv_flag}`.
2. Each bit of the new input `din` is XORed with the matching bit of the previous `dout`. The previous `inv_flag` is kept as bit 0. This gives a 9-bit vector `d`, where a `1` marks a line that would toggle.
3. The selected voter decides whether a majority of the 9 bits toggle (at least 5 ones).
4. If the voter says yes, `din` is inverted; otherwise it is passed through unchanged.
5. The encoded data and the DBI flag are stored in a 9-bit register on the rising clock edge.
6. The receiver recovers the original data with `din = INV_FLAG ? ~dout : dout`.

The register is cleared to zero by an asynchronous active-low reset (`rst_n`).

## Voter Selection

| `sel` (`uio[4:1]`) | Voter |
|---|---|
| 0 | `accurate_majority`: exact count of ones >= 5 |
| 1 | `conv_nand` |
| 2 | `conv_nor` |
| 3 | `conv_aoi` |
| 4 | `prop_aoi_1` |
| 5 | `prop_aoi_2` |
| 6 | `conv_nand_mod`: three permuted `conv_nand` voters combined by majority |
| 7 | `hybrid_f0_f1_fb`: majority of `conv_nand`, `conv_nor` and `conv_aoi` |
| 8 | `hybrid_f0_f1_p1`: `conv_nand` if it agrees with `conv_nor`, otherwise `prop_aoi_1` |
| 9 | `hybrid_f0_f1_p2`: `conv_nand` if it agrees with `conv_nor`, otherwise `prop_aoi_2` |
| 10 to 15 | Never invert (flag is always 0) |

## Pinout

| Pin | Direction | Function |
|---|---|---|
| `ui[7:0]` | Input | `DIN`: data word to encode |
| `uo[7:0]` | Output | `DOUT`: registered encoded data |
| `uio[0]` | Output | `INV_FLAG`: registered DBI flag |
| `uio[4:1]` | Input | `SEL`: voter select |
| `uio[5]` | Output | `ACC_FLAG`: accurate voter's decision for the current word |
| `uio[6]` | Output | `VOTER_ERR`: 1 when the selected voter differs from the accurate voter |
| `uio[7]` | — | Unused |

## Features

- 9-bit DBI encoding (8 data bits plus 1 flag bit).
- One accurate and nine approximate majority voters on the same chip.
- Run-time voter selection through a 4-bit select input.
- Built-in accuracy monitoring through `ACC_FLAG` and `VOTER_ERR`.
- Registered outputs with asynchronous active-low reset.
- Single-tile (1x1) Tiny Tapeout design.

## Design Specifications

| Parameter | Description |
|---|---|
| Design | 9-bit DBI encoder with selectable majority voter |
| HDL | Verilog |
| Data width | 8 bits + 1 DBI flag |
| Majority threshold | 5 of 9 toggling bits |
| Number of voters | 10 (1 accurate, 9 approximate) |
| Clock frequency | 50 MHz |
| Tile size | 1x1 |
| Verification | Cocotb |
| Target technology | GF180MCU (gf180mcuD) |
| Platform | Tiny Tapeout |

## Verification

The design is verified using Cocotb-based functional simulation, at RTL and at gate level after synthesis. Every voter is checked against a Python reference model.

The testbench checks:

- Reset values and `uio` pin directions.
- Known input vectors with the accurate voter.
- 500 random words with the accurate voter, where `VOTER_ERR` must stay 0.
- 400 random words for each of the 10 voters, checking `DOUT`, `INV_FLAG`, `ACC_FLAG` and `VOTER_ERR` against the model.
- All 256 input words for every voter, starting from both flag states.
- Select values 10 to 15, which must never invert.
- Correct decoding of every word on the receiver side.

## Tools and Technologies

- Verilog HDL
- Cocotb
- Python
- Icarus Verilog
- LibreLane (RTL-to-GDS flow)
- Git and GitHub Actions
- Tiny Tapeout
- GF180MCU technology

## Applications

- Low-power off-chip and on-chip data buses.
- Memory interfaces such as DDR4, GDDR and LPDDR that use DBI.
- Simultaneous switching noise reduction.
- Research on approximate computing and approximate majority logic.
- Silicon comparison of accuracy versus hardware cost for voter circuits.

## Project Documentation

This project was executed by Raghavendra, Raghava Mukunda, Prajwal J, Rohit Iyer and Eleena Mohapatra from RVCE.

We sincerely acknowledge the Centre of Excellence in Integrated Circuits and Systems (CoE-ICAS) and the Department of Electronics and Communication Engineering (ECE), RVCE, for providing the necessary resources.

Our special gratitude goes to Dr. H V Ravish Aradhya (HoD, ECE), Dr. K R Usha Rani (Associate Dean), Dr. K S Geetha (Vice Principal), and Dr. K N Subramanya (Principal) for their encouragement, guidance, and support.We acknowledge the Tiny Tapeout initiative for providing an accessible platform to learn and implement digital hardware designs and gain practical experience with the ASIC design flow.

We acknowledge the Tiny Tapeout initiative and wafer.space for providing an accessible platform to learn and implement digital hardware designs on the GF180MCU process and to gain practical experience with the ASIC design flow.
