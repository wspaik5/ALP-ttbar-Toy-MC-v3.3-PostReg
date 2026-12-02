#!/usr/bin/env python3
"""Exploratory diagnostic for the v3.3 post-registration (NOT pre-registered).

Seed i = 50 (first registered seed). For each overlay strength x in {0, 25, 50} and each
input mode (truth z, measured z_m,PU) it prints, for the conversion-background and signal
populations: the median Delta-chi2_3D, and the number of vertices with lambda >= 25 (the
largest threshold on the registered grid). Uses the registered code unchanged.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import run_v33_prereg as R
from run_v33_prereg import endcap_sim, mtag_v24, pu, ft, v32

ctx = R.make_context(50)
print('seed i = 50; columns: x, input, conv median dchi2, conv n(lambda>=25), sig median dchi2, sig n(lambda>=25), n_conv, n_sig')
for x in (0, 25, 50):
    for mode in ('true', 'measured'):
        conv = pu.apply_position(ctx['conv'], x, 1.0, ctx['uz_c'])
        sig = pu.apply_position(ctx['sig'], x, 1.0, ctx['uz_s'])
        dc = ft.dchi2_3d(conv, mode); ds = ft.dchi2_3d(sig, mode)
        b = conv['base']; sb = sig['base']
        lc = mtag_v24.lam(conv['zm'], conv['sz'], dc); ls = mtag_v24.lam(sig['zm'], sig['sz'], ds)
        print(f"{x:4d} {mode:9s} {np.median(dc[b]):7.3f} {int((lc[b] >= 25).sum()):7d} "
              f"{np.median(ds[sb]):9.3g} {int((ls[sb] >= 25).sum()):7d} {int(b.sum()):7d} {int(sb.sum()):7d}")
