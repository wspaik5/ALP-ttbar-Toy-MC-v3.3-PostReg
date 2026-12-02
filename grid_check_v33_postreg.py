#!/usr/bin/env python3
"""Exploratory single-seed check of the threshold-grid ceiling (NOT pre-registered).

Seed i = 50, x = 0. Re-evaluates the UL-proxy scan for arms T and M with the registered
threshold grid and with the grid extended above 25. Registered code unchanged; the grid is
replaced only inside this script (run_v32_prereg.TGRID is patched in memory).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_v33_prereg as R
from run_v33_prereg import v32

EXT = tuple(v32.TGRID) + (30, 35, 40, 50, 60, 80, 100)
ctx = R.make_context(50)
print('seed i = 50, x = 0; columns: grid, arm, t_full, B_full, S_full, ul_full')
for name, grid in (('registered', tuple(v32.TGRID)), ('extended', EXT)):
    v32.TGRID = grid
    for arm in ('T', 'M'):
        r = R.evaluate_arm(arm, ctx, 0)
        print(f"{name:10s} {arm:2s} {r['t_full']!s:>5s} {r['B_full']:8.3f} {r['S_full']:10.2f} {r['ul_full']:.4e}")
