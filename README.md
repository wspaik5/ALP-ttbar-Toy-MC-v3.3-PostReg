# ALP-ttbar Toy MC v3.3 — Post-Registration

**Measured-Quantity Fit Term Under Toy Pile-Up — Results**

- DOI: [10.5281/zenodo.24750810](https://doi.org/10.5281/zenodo.24750810)
- Pre-registration: [10.5281/zenodo.24738080](https://doi.org/10.5281/zenodo.24738080)
- Date: 2026-12-03
- Author: W. S. Paik (Independent Researcher, Auckland, New Zealand)

## Result

**Registered verdict: NOT SUPPORTED** (P1–P8 all refuted; gates G0 and G1 passed). The registered run was
executed after the pre-registration was published, from the unchanged published archive.

| Quantity (mean of 50 seeds) | Observed | Registered criterion |
|---|---|---|
| P1: D_full^M(200) − D_full^T(200) | −0.4822 | > 0.01 |
| P2: D_full^M(200) − D_pos(200) | −0.5027 | > 0.01 |
| P3: R_UL^M(0) | 0.5305 | > 1 |
| P5: R_UL^M(400) | 1.0529 | < 1 |
| P6: overlap^M(200) | 25.8% | < 10% |
| P7: med ratio^M(200) | 0.844 | ≥ 0.90 |

## Design flaw disclosed

The registered threshold grid stops at λ = 25. With the measured fit term the best full-tag cut at x = 0
sits on that ceiling in all 50 seeds and still leaves background (mean B = 6.21), so on the registered grid
the full-tag UL proxy at x = 0 is 1.96 times that of arm T. D_full is referenced to that inflated x = 0 value (D_full^M ≈ 0.51–0.54
for x ≥ 25), so P1–P4 and P8 do not test the hypothesis as intended. The verdict is reported as registered.
The registered run does not decide whether the truth-based fit term caused the v3.2 result.
A single-seed check (exploratory, seed i = 50, x = 0) with the grid extended above 25 moves the arm-M cut
from λ = 25 to 30 and the full-tag UL proxy from 4.008e-4 to 2.143e-4, so the ceiling did affect the result.

Exploratory (not pre-registered, PDF §6): with the reference moved to a background-free point the full tag
still degraded less than the λ_pos-only tag in arm M at x = 200 and 400, and R_UL^M ≥ 1.037 at every x ≥ 50.

## Possible implications for LHCb (hypotheses, not tested here)

Upgrade I: where pile-up is comparatively low, a position-only tag might be a cheap approximation; the
x = 0 gap with a measured fit term could not be measured on the registered grid (PDF §8.2). Upgrade II:
per-track timing might suppress the pile-up that degrades a vertex-based fit; this needs a timing-aware
overlay built on a measured-quantity fit term. Neither v3.2 nor v3.3 is calibrated to an LHCb regime.

## Contents

```
├── ALP-ttbar_Toy-MC_v3.3_Post-Registration_Measured-Quantity-Fit-Term-Under-Toy-Pile-Up_Results_2026-12-03.pdf
├── README.md
├── v33_prereg_results.json              (registered run: gates, aggregates, per-seed)
├── v33_prereg_per_seed.csv              (registered run: per-seed rows, all arms)
├── v33_prereg_prediction_scorecard.csv  (registered run: scorecard)
├── run.log                              (registered run log)
├── reproduction_run.log                 (second execution, 2026-12-03; identical outputs)
├── generate_v33_postreg.py              (this report; reads the files above)
├── updates_v32.py                       ("Update after v3.2" notes, verbatim from v3.2)
├── v31_future_directions.json           (v3.1 future directions, verbatim)
├── diag_v33_postreg.py                  (exploratory diagnostic, seed i = 50)
├── diag_v33_postreg_output.txt          (its output)
├── grid_check_v33_postreg.py            (exploratory single-seed grid-ceiling check)
├── grid_check_v33_postreg_output.txt    (its output)
├── run_v33_prereg.py, fitterm_v33.py, generate_v33_prereg.py, v33_prefreeze_closure.json
│                                        (registered code, unchanged from the pre-registration archive)
├── run_v32_prereg.py, pileup_v32.py, v32_prereg_per_seed.csv   (unchanged v3.2 files)
└── frozen/                              (MD5-verified, unchanged since v3.0)
    ├── endcap_sim.py   (MD5: 7daa81b2723a1c13df68ee69b428c2d0)
    ├── mtag_v24.py     (MD5: 39451a2189d71ec4a9d5990eacb54c6e)
    └── mtag_v22.py     (MD5: a687701efe4476a999e27b32341c8c39)
```

## Reproducing

```bash
pip install numpy scipy reportlab matplotlib
python run_v33_prereg.py            # registered run (~10 min on 2 cores); overwrites the result files
python diag_v33_postreg.py          # exploratory diagnostic
python grid_check_v33_postreg.py    # exploratory single-seed grid check
python generate_v33_postreg.py      # rebuild the PDF from the result files
```

PDF generation requires the DejaVu Sans fonts.

## PDF SHA-256

Regenerating the PDF locally may give a different hash (embedded timestamps, font paths).

```
51c958ad4f2c73583e0165f0c075d60cdb6a715e1fb98328f5735b4f1b6a7657
```
