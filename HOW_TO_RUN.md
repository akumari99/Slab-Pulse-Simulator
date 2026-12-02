# How to reproduce the analysis

Everything in Section 6 of the report comes from one script. It takes under a
second to run.

## 1 Put the files together

Make a folder containing:

```
analyze_slab.py
OMC_first5cycles_load_LVDT.txt
Saturated_first5cycles_load_LVDT_C1C3_reversed.txt
```

## 2 Install the three libraries

Open a terminal in that folder and run:

```
pip install numpy pandas scipy
```

If `pip` is not recognised, try `python -m pip install numpy pandas scipy`.

## 3 Run it

```
python analyze_slab.py OMC_first5cycles_load_LVDT.txt Saturated_first5cycles_load_LVDT_C1C3_reversed.txt --out results
```

Order matters: OMC file first, saturated file second. The script picks the label
from the filename, so keep "OMC" in the first filename.

## 4 Check these numbers against the report

The script prints three sections. Compare each against Section 6 of the report.

**Section 1, cycle-by-cycle.** You should see a 12-row table per condition and
then:

```
OMC        median growth in deflection magnitude  +6.0 %
           median step between cycles              1.6 %
           channels growing in magnitude          10 of 11
Saturated  median growth in deflection magnitude +22.8 %
           median step between cycles              4.9 %
           channels growing in magnitude          12 of 12
```

Also check the header line reads `peak load 15.82 kip` for OMC and
`15.81 kip` for saturated. That matching is what makes the ratio meaningful.

**Section 2, saturation ratio.**

```
RB2: ratio 2.41, bootstrap 95% CI [2.25, 2.55]
LB2: ratio 2.03, bootstrap 95% CI [1.90, 2.15]
```

The bootstrap uses seed 451, so these reproduce exactly. If they differ, the
seed or the data has changed.

C3 shows a ratio of 23.18 and is flagged `below_noise_floor = True`. That is
expected: C3 barely moves at OMC (0.15 mils), so the ratio is meaningless. No
conclusion in the report rests on it.

**Section 3, surface scope check.**

```
OMC        median error  8.51 mils   panel shape  7.31 mils   error/shape 1.13
Saturated  median error 20.98 mils   panel shape 17.12 mils   error/shape 1.23
full 6-term fit: condition number 1.49e+05, reproduces sensors to 3.0e-18 in
worst case: OMC cycle 3 hold LB3 -> measured 3.389, predicted 13.671 mils
```

The two lines to check together are "reproduces sensors to 3.0e-18" and the
error/shape ratios. The first says the fit is exact at the sensors; the second
says it is wrong by more than the shape itself anywhere else. That contrast is
the scope finding.

## 5 Output files

Three CSVs land in `results/`:

| File | What it holds |
|---|---|
| `cycle_by_cycle.csv` | 24 rows: each sensor's peak value in every cycle, plus growth and step |
| `saturation_ratio.csv` | 12 rows: OMC and saturated peaks with their ratio |
| `surface_check.csv` | 120 rows: every held-out prediction against its measurement |

Commit all three to the repository alongside the script. The submission
checklist asks a reviewer to be able to recreate the main result.

## If something goes wrong

**`missing columns [...]`** — the script matches your exact column names. If you
renamed anything in the data file, update the `COLS` dictionary near the top.

**`FileNotFoundError`** — you are not in the folder holding the data files, or
the filename has a typo. Run `dir` on Windows or `ls` on Mac to check.

**Numbers differ from the report** — check the peak loads first. If they are not
15.82 and 15.81 kip you are running different files.
