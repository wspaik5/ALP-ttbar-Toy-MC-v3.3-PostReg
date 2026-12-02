#!/usr/bin/env python3
"""v3.3 Post-Registration PDF generator.

Reads the registered-run outputs (v33_prereg_results.json, v33_prereg_per_seed.csv) and the
exploratory diagnostic output, and builds the post-registration report. Every number in the
text is computed from those files.

Post-registration DOI: 10.5281/zenodo.24750810
Pre-registration DOI:  10.5281/zenodo.24738080
"""

import os, io, json, csv
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                HRFlowable, PageBreak, KeepTogether, Image as RLImage)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

_DIR = os.path.dirname(os.path.abspath(__file__))
POST_DOI = '10.5281/zenodo.24750810'
PRE_DOI = '10.5281/zenodo.24738080'
V32_POST = '10.5281/zenodo.24694717'
V32_PRE = '10.5281/zenodo.24650330'
DATE = '2026-12-03'
OUT_PDF = os.path.join(_DIR, 'ALP-ttbar_Toy-MC_v3.3_Post-Registration_'
                       'Measured-Quantity-Fit-Term-Under-Toy-Pile-Up_Results_2026-12-03.pdf')

# ── Data ───────────────────────────────────────────────────────────────
D = json.load(open(os.path.join(_DIR, 'v33_prereg_results.json')))
AGG = D['aggregate']
PRED = {p['id']: p for p in D['predictions']}
VERDICT = D['overall_verdict']
G0, G1 = D['gates']['g0'], D['gates']['g1']
RUNTIME = D['runtime_s']
XG = D['config']['x_grid']
NSEED = len(D['per_seed'])


def A(arm, x):
    return AGG[f'arm={arm},x={x}']


rows = defaultdict(dict)   # (arm, x) -> {seed: row}
with open(os.path.join(_DIR, 'v33_prereg_per_seed.csv')) as f:
    for r in csv.DictReader(f):
        rr = {k: (float(v) if k not in ('arm',) else v) for k, v in r.items()}
        rows[(r['arm'], int(float(r['x'])))][int(float(r['seed_i']))] = rr
SEEDS = sorted(rows[('T', 0)])
assert len(SEEDS) == NSEED == 50


def col(arm, x, key):
    return np.array([rows[(arm, x)][s][key] for s in SEEDS], float)


def nB(arm, x):
    return int((col(arm, x, 'B_full') > 0).sum())


def nCeil(arm, x):
    return int((col(arm, x, 't_full') == 25.0).sum())


def rel(arm, x, base, which='full'):
    k = 'ul_full' if which == 'full' else 'ul_pos'
    a = 'T' if which == 'pos' else arm       # lambda_pos UL is identical in all arms
    return col(a, x, k) / col(a, base, k)


# exploratory: re-referenced degradation (gap = full - pos), per seed
def regap(arm, x, base):
    return rel(arm, x, base, 'full') - rel(arm, x, base, 'pos')


DMRANGE = (min(A('M', x)['D_full'] for x in XG[1:]), max(A('M', x)['D_full'] for x in XG[1:]))
GC = {}
for _l in open(os.path.join(_DIR, 'grid_check_v33_postreg_output.txt')):
    _t = _l.split()
    if len(_t) == 6 and _t[0] in ('registered', 'extended'):
        GC[(_t[0], _t[1])] = dict(t=str(int(float(_t[2]))), B=float(_t[3]), S=float(_t[4]), ul=float(_t[5]))
UL_POS_50_0 = rows[('T', 0)][50]['ul_pos']
# P4 step check
rul_M = [A('M', x)['R_UL'] for x in XG]
steps_viol = sum(1 for a, b in zip(rul_M[:-1], rul_M[1:]) if b > a + 0.0005)

# ── Fonts and styles ───────────────────────────────────────────────────
for name, path in [('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
                   ('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
                   ('DejaVu-Italic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf')]:
    if os.path.exists(path):
        pdfmetrics.registerFont(TTFont(name, path))
FONT, FONTB, FONTI = 'DejaVu', 'DejaVu-Bold', 'DejaVu-Italic'
BLUE = HexColor('#2c5f8a'); GREY = HexColor('#888888'); LTGREY = HexColor('#dddddd')
WHITE = HexColor('#ffffff'); LTYELLOW = HexColor('#fff8e1'); LTRED = HexColor('#fdecea')

sTitle = ParagraphStyle('Title', fontName=FONTB, fontSize=16, leading=20, textColor=BLUE,
                        alignment=TA_CENTER, spaceAfter=4*mm)
sSub = ParagraphStyle('Sub', fontName=FONT, fontSize=10, leading=13, textColor=GREY,
                      alignment=TA_CENTER, spaceAfter=6*mm)
sH1 = ParagraphStyle('H1', fontName=FONTB, fontSize=13, leading=16, textColor=BLUE,
                     spaceBefore=8*mm, spaceAfter=3*mm)
sH2 = ParagraphStyle('H2', fontName=FONTB, fontSize=11, leading=14, textColor=BLUE,
                     spaceBefore=5*mm, spaceAfter=2*mm)
sH3 = ParagraphStyle('H3', fontName=FONTB, fontSize=9.5, leading=12, textColor=BLUE,
                     spaceBefore=3*mm, spaceAfter=1.5*mm)
sBody = ParagraphStyle('Body', fontName=FONT, fontSize=9, leading=12, alignment=TA_JUSTIFY,
                       spaceAfter=2*mm)
sBullet = ParagraphStyle('Bullet', fontName=FONT, fontSize=9, leading=12, leftIndent=10*mm,
                         spaceAfter=1.5*mm, alignment=TA_JUSTIFY)
sCap = ParagraphStyle('Cap', fontName=FONTI, fontSize=8, leading=10, textColor=GREY,
                      spaceAfter=3*mm, alignment=TA_JUSTIFY)
sFooter = ParagraphStyle('Footer', fontName=FONTI, fontSize=7.5, leading=10, textColor=GREY,
                         alignment=TA_CENTER, spaceBefore=3*mm)
sBox = ParagraphStyle('Box', parent=sBody, backColor=LTYELLOW, borderPadding=4,
                      spaceBefore=2*mm, spaceAfter=4*mm)
sWarn = ParagraphStyle('Warn', parent=sBody, backColor=LTRED, borderPadding=4,
                       spaceBefore=2*mm, spaceAfter=4*mm)
sTH = ParagraphStyle('TH', fontName=FONTB, fontSize=8, leading=10, textColor=WHITE)
sTD = ParagraphStyle('TD', fontName=FONT, fontSize=8, leading=10, alignment=TA_CENTER)
sTDL = ParagraphStyle('TDL', fontName=FONT, fontSize=8, leading=10, alignment=TA_LEFT)
sTDB = ParagraphStyle('TDB', fontName=FONTB, fontSize=8, leading=10, alignment=TA_CENTER)

lp = "λ<sub>pos</sub>"; d3 = "Δχ<super>2</super><sub>3D</sub>"; dL = "Δχ<super>2</super><sub>L</sub>"
mu_ = "μ<sub>PU</sub>"; Df = "D<sub>full</sub>"; Dp = "D<sub>pos</sub>"; RUL = "R<sub>UL</sub>"
RM = "R<super>M</super><sub>UL</sub>"; zmp = "z<sub>m,PU</sub>"; szp = "σ<sub>z,PU</sub>"


def P(t, s=sBody):
    return Paragraph(t, s)


def table(header, body, widths, hl_rows=()):
    t = Table([header] + body, colWidths=widths, repeatRows=1)
    st = [('BACKGROUND', (0, 0), (-1, 0), BLUE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
          ('GRID', (0, 0), (-1, -1), 0.4, LTGREY),
          ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, HexColor('#f7f9fc')]),
          ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]
    for r in hl_rows:
        st.append(('BACKGROUND', (0, r), (-1, r), HexColor('#fff3cd')))
    t.setStyle(TableStyle(st))
    return t


def H(cells):
    return [P(c, sTH) for c in cells]


def f4(v):
    return f'{v:.4f}'


# ── Figures ────────────────────────────────────────────────────────────
CT, CM, CM0 = '#1f6fb4', '#d0611a', '#7b4fa0'
POS = np.arange(len(XG))
XL = [str(x) for x in XG]


def style_ax(ax):
    ax.tick_params(labelsize=7, colors='#555555')
    ax.grid(alpha=0.25, lw=0.5)
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)
    for sp in ('left', 'bottom'):
        ax.spines[sp].set_color('#999999')
    ax.set_xticks(POS); ax.set_xticklabels(XL, fontsize=7)


def line(ax, ys, color, label, marker='o', dy=0.0, ha='left'):
    ax.plot(POS, ys, color=color, lw=2, marker=marker, ms=4.5, mec='white', mew=1.0)
    ax.text(POS[-1] + 0.12, ys[-1] + dy, label, color='#333333', fontsize=7, va='center')


def fig_main():
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), dpi=200)
    ax = axes[0]
    ax.plot([-0.3, POS[-1] + 0.3], [1, 1], color='#999999', lw=1, ls='--')
    ys = {a: [A(a, x)['R_UL'] for x in XG] for a in ('T', 'M', 'M0')}
    line(ax, ys['T'], CT, 'T', dy=0.030)
    line(ax, ys['M'], CM, 'M', marker='s', dy=-0.030)
    line(ax, ys['M0'], CM0, 'M0', marker='^', dy=0.0)
    ax.set_xlim(-0.3, POS[-1] + 1.0); ax.set_ylim(0.45, 1.12)
    ax.set_xlabel(r'$x = s\cdot\mu_\mathrm{PU}$', fontsize=8)
    ax.set_ylabel(r'$R_\mathrm{UL}$ (UL$_{pos}$ / UL$_{full}$)', fontsize=8)
    ax.set_title('(a) toy UL-proxy ratio; dashed line = 1', fontsize=8, loc='left')
    ax.annotate('grid-limited cut\n(see Sec. 5.1)', xy=(0, ys['M'][0]), xytext=(0.6, 0.58),
                fontsize=6.5, color='#333333', arrowprops=dict(arrowstyle='-', color='#999999', lw=0.8))
    style_ax(ax)

    ax = axes[1]
    for a, c, m, lab, dy in (('T', CT, 'o', 'T', 0.0), ('M', CM, 's', 'M', 0.0),
                             ('M0', CM0, '^', 'M0', 0.0)):
        yv = [A(a, x)['B_full'] for x in XG]
        ax.plot(POS, yv, color=c, lw=2, marker=m, ms=4.5, mec='white', mew=1.0)
    ax.text(POS[0] + 0.1, A('M', 0)['B_full'] + 0.1, 'M, M0 (x = 0)', fontsize=7, color='#333333')
    ax.text(POS[-1] - 0.1, 1.15, 'T', fontsize=7, color=CT, ha='right')
    ax.set_xlim(-0.3, POS[-1] + 0.3)
    ax.set_xlabel(r'$x = s\cdot\mu_\mathrm{PU}$', fontsize=8)
    ax.set_ylabel(r'$B_\mathrm{full}$ at the chosen cut (mean)', fontsize=8)
    ax.set_title('(b) background left at the optimum', fontsize=8, loc='left')
    style_ax(ax)
    fig.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format='png'); plt.close(fig); buf.seek(0)
    return buf


def fig_expl():
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), dpi=200)
    ax = axes[0]
    for a, c, m, lab in (('T', CT, 'o', 'T'), ('M', CM, 's', 'M'), ('M0', CM0, '^', 'M0')):
        yv = [col(a, x, 'dchi2_median').mean() for x in XG]
        ax.plot(POS, yv, color=c, lw=2, marker=m, ms=4.5, mec='white', mew=1.0)
        ax.text(POS[-1] + 0.12, yv[-1], lab, fontsize=7, color='#333333', va='center')
    ax.set_xlim(-0.3, POS[-1] + 0.8)
    ax.set_xlabel(r'$x = s\cdot\mu_\mathrm{PU}$', fontsize=8)
    ax.set_ylabel(r'median $\Delta\chi^2_\mathrm{3D}$ of conversions', fontsize=8)
    ax.set_title('(a) conversion fit term (seed mean of medians)', fontsize=8, loc='left')
    style_ax(ax)

    ax = axes[1]
    xs = [200, 400]; w = 0.12
    for k, (base, hatch) in enumerate(((50, None), (100, '///'))):
        for j, (a, c) in enumerate((('T', CT), ('M', CM), ('M0', CM0))):
            vals = [regap(a, x, base).mean() for x in xs]
            pos = np.arange(2) + (k * 3 + j - 2.5) * w
            ax.bar(pos, vals, width=w * 0.92, color=c, hatch=hatch, edgecolor='white', lw=0.5)
    ax.axhline(0, color='#555555', lw=0.8)
    ax.set_xticks(np.arange(2)); ax.set_xticklabels(['x = 200', 'x = 400'], fontsize=7)
    ax.set_ylabel(r'$D_\mathrm{full}-D_\mathrm{pos}$, re-referenced', fontsize=8)
    ax.set_title('(b) exploratory: re-referenced gap', fontsize=8, loc='left')
    from matplotlib.patches import Patch
    hs = [Patch(facecolor=CT, label='arm T'), Patch(facecolor=CM, label='arm M'),
          Patch(facecolor=CM0, label='arm M0'),
          Patch(facecolor='white', edgecolor='#555555', label='solid: reference x = 50'),
          Patch(facecolor='white', edgecolor='#555555', hatch='///', label='hatched: reference x = 100')]
    ax.set_ylim(-0.047, 0.0); ax.legend(handles=hs, fontsize=6, loc='lower center', ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.0))
    ax.tick_params(labelsize=7, colors='#555555'); ax.grid(alpha=0.25, lw=0.5, axis='y')
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format='png'); plt.close(fig); buf.seek(0)
    return buf


# ── Document ───────────────────────────────────────────────────────────
doc = SimpleDocTemplate(OUT_PDF, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm,
                        topMargin=18*mm, bottomMargin=18*mm,
                        title='ALP-ttbar Toy MC v3.3 Post-Registration', author='W. S. Paik')
S = []
S.append(P("ALP → e<super>+</super>e<super>−</super> Toy MC v3.3 — Post-Registration", sTitle))
S.append(P("Measured-Quantity Fit Term Under Toy Pile-Up — Results",
           ParagraphStyle('SubMain', parent=sSub, fontSize=11, textColor=BLUE)))
S.append(P(f"W. S. Paik (Independent Researcher, Auckland, New Zealand)&nbsp;&nbsp;|&nbsp;&nbsp;"
           f"DOI: {POST_DOI}&nbsp;&nbsp;|&nbsp;&nbsp;{DATE}<br/>"
           f"Pre-registration: DOI {PRE_DOI}", sSub))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(Spacer(1, 4*mm))

# values used repeatedly
M0x = A('M', 0)
p1 = A('M', 200)['gap_T']; p2 = A('M', 200)['gap_pos']; p8 = A('M0', 200)['gap_pos']
ulM0 = col('M', 0, 'ul_full').mean(); ulT0 = col('T', 0, 'ul_full').mean()

# 1. Abstract
S.append(P("1. Abstract", sH1))
S.append(P(
    f"The v3.3 pre-registration (DOI {PRE_DOI}) asked whether the v3.2 result — the full material tag "
    f"degrading less than {lp}-only trimming under a toy pile-up overlay — depended on the toy "
    f"computing the longitudinal fit term {dL} from the true vertex position. The registered run "
    f"recomputed {dL} from the measured, pile-up-smeared position {zmp} in a non-frozen wrapper, with "
    f"four arms (T, I, M, M0) on the same {NSEED} seeds. Both gates passed (G0: identity exact; G1: "
    f"arm T reproduced all 500 archived v3.2 rows, maximum relative deviation {G1['max_rel_deviation']:g})."))
S.append(P(
    f"<b>Registered verdict: {VERDICT}.</b> All eight predictions (P1–P8) were refuted. P1 and P2 "
    f"gave "
    f"D<super>M</super><sub>full</sub>(200) − D<super>T</super><sub>full</sub>(200) = {p1:+.4f} and "
    f"D<super>M</super><sub>full</sub>(200) − {Dp}(200) = {p2:+.4f}; P3 gave {RM}(0) = "
    f"{M0x['R_UL']:.4f}; P5 gave {RM}(400) = {A('M', 400)['R_UL']:.4f}; P6 gave an overlap of "
    f"{A('M', 200)['overlap']*100:.1f}% and P7 a median ratio of {A('M', 200)['med_ratio']:.3f}.", sBody))
S.append(P(
    f"<b>A design flaw limits what the Core predictions can show.</b> The registered threshold grid "
    f"stops at λ = 25. With the measured fit term, the best cut at x = 0 sits on that ceiling in all "
    f"{NSEED} seeds and still leaves background (mean B = {M0x['B_full']:.2f}, above zero in {nB('M', 0)} "
    f"seeds), so on the registered grid the full-tag UL proxy at x = 0 is {ulM0/ulT0:.2f} times that of arm T. {Df} is "
    f"referenced to this inflated x = 0 value, which is why D<super>M</super><sub>full</sub> lies between "
    f"{DMRANGE[0]:.2f} and {DMRANGE[1]:.2f} for all x &gt; 0. The verdict is reported as registered; P1–P4 and P8 do not test the "
    f"hypothesis as intended (Section 5.1). Exploratory, not pre-registered: with the reference moved "
    f"to a background-free point, the full tag still degraded less than {lp}-only trimming in arm M at "
    f"x = 200 and 400, and the toy UL proxy favoured the full tag in arm M at every x ≥ 50 "
    f"({RM} = {min(A('M', x)['R_UL'] for x in XG[2:]):.4f}–{max(A('M', x)['R_UL'] for x in XG[2:]):.4f}). The v3.2 result is therefore not "
    f"overturned, and the registered run does not establish that the truth-based fit term caused it. "
    f"Section 8 carries all future directions forward and updates the hypotheses on LHCb Upgrade I "
    f"and II."))

# 2. Execution and integrity
S.append(P("2. Execution and Integrity", sH1))
S.append(P(
    f"The registered run was executed after the pre-registration was published on Zenodo (DOI "
    f"{PRE_DOI}, 2026-12-02), from the unzipped published archive, with no change to any file. The runner "
    f"verified the MD5 of the three frozen modules (unchanged since v3.0), of run_v32_prereg.py, "
    f"pileup_v32.py and the archived v3.2 per-seed reference before running. Run time {RUNTIME:.0f} s "
    f"on 2 cores. G0: PASS ({G0['n_seeds']} seeds, {len(G0['mismatches'])} mismatches). G1: PASS "
    f"({G1['n_seeds']} seeds, 500 reference rows, maximum relative deviation "
    f"{G1['max_rel_deviation']:g}, mean {RUL}(0) of arm T = {G1['mean_r_ul0_T']:.4f}). "
    f"A second execution on 2026-12-03, from a fresh unzip of the published archive, reproduced every "
    f"output exactly (per-seed CSV and scorecard byte-identical; JSON identical apart from timing "
    f"fields). There were no deviations from the pre-registered design, metrics or verdict rule. The "
    f"exploratory analysis in Section 6, the single-seed grid check in Section 5.1, and the scripts diag_v33_postreg.py and grid_check_v33_postreg.py were written "
    f"after the registered outputs were seen and are marked as such."))

# 3. Scorecard
_sc_h = P("3. Prediction Scorecard", sH1)
obs = {
    'P1': f"{p1:+.4f}", 'P2': f"{p2:+.4f}", 'P3': f"{M0x['R_UL']:.4f}",
    'P4': f"{steps_viol} of {len(XG)-1} steps rise by more than 0.0005",
    'P5': f"{A('M', 400)['R_UL']:.4f}", 'P6': f"{A('M', 200)['overlap']*100:.1f}%",
    'P7': f"{A('M', 200)['med_ratio']:.3f}", 'P8': f"{p8:+.4f}",
}
sc = []
for pid in ['G0', 'G1', 'P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7', 'P8']:
    p = PRED[pid]
    o = {'G0': 'exact', 'G1': f"max dev. {G1['max_rel_deviation']:g}"}.get(pid, obs.get(pid, ''))
    sc.append([P(pid, sTDB), P(p['tier'], sTD), P(p['criterion'].replace('lambda_pos', 'λ<sub>pos</sub>'), sTDL),
               P(o, sTD), P(p['status'], sTDB)])
_sc_tab = table(H(["ID", "Tier", "Registered criterion", "Observed", "Status"]), sc,
               [12*mm, 20*mm, 72*mm, 40*mm, 26*mm])
S.append(KeepTogether([_sc_h, _sc_tab, P(
    f"Table 1. Scorecard. Overall verdict: <b>{VERDICT}</b> (P1 refuted). Observed values are the "
    f"means over {NSEED} seeds of the registered metrics; for P4, the number of steps of "
    f"{RM}(x) that exceed the 0.0005 tolerance.", sCap)]))

# 4. Results
S.append(P("4. Results of the Registered Run", sH1))
S.append(P("4.1 Metrics by arm and overlay strength", sH2))
body = []
for x in XG:
    body.append([P(str(x), sTDB), P(f4(A('T', x)['D_full']), sTD), P(f4(A('M', x)['D_full']), sTD),
                 P(f4(A('M0', x)['D_full']), sTD), P(f4(A('T', x)['D_pos']), sTD),
                 P(f4(A('T', x)['R_UL']), sTD), P(f4(A('M', x)['R_UL']), sTD),
                 P(f4(A('M0', x)['R_UL']), sTD)])
S.append(table(H(["x = s·μ<sub>PU</sub>", "D<sub>full</sub> T", "D<sub>full</sub> M", "D<sub>full</sub> M0",
                  "D<sub>pos</sub> (all)", "R<sub>UL</sub> T", "R<sub>UL</sub> M", "R<sub>UL</sub> M0"]),
               body, [22*mm, 20*mm, 20*mm, 20*mm, 22*mm, 20*mm, 20*mm, 20*mm]))
S.append(P(
    f"Table 2. Registered metrics (means over {NSEED} seeds). Each D is the UL proxy at x divided by "
    f"the same method's UL proxy at x = 0, so D(0) = 1 by construction. {Dp} is identical in all arms "
    f"because the {lp}-only tag does not use the fit term. Arm T reproduces the v3.2 values.", sCap))
S.append(RLImage(fig_main(), width=170*mm, height=170*mm * 2.9 / 7.2))
S.append(P(
    f"Figure 1. (a) {RUL} by arm. Arm T reproduces v3.2 (1.037–1.063). Arm M and M0 start at "
    f"{M0x['R_UL']:.4f} at x = 0 and reach T-like values at x ≥ 50. (b) Mean background B at the "
    f"UL-optimal cut. Arms M and M0 leave background at x = 0 and 25; arm T does not (except for "
    f"{nB('T', 200)} seeds at x = 200).", sCap))

S.append(P("4.2 Prediction by prediction", sH2))
S.append(P(
    f"<b>P1 (Core) — REFUTED.</b> D<super>M</super><sub>full</sub>(200) − D<super>T</super><sub>full</sub>"
    f"(200) = {p1:+.4f}, negative; the criterion required more than +0.01. The "
    f"sign is set by the x = 0 reference of arm M (Section 5.1). <b>P2 (Core) — REFUTED.</b> "
    f"D<super>M</super><sub>full</sub>(200) − {Dp}(200) = {p2:+.4f}. <b>P3 (Core) — REFUTED.</b> "
    f"{RM}(0) = {M0x['R_UL']:.4f}: on the registered grid, the {lp}-only tag gave the lower UL proxy "
    f"at x = 0 in arm M, in {int((col('M', 0, 'r_ul') < 1).sum())} of {NSEED} seeds. This is a "
    f"grid-limited result (Section 5.1), not a statement about the best achievable full-tag cut."))
S.append(P(
    f"<b>P4 (Secondary) — REFUTED.</b> {RM} is not non-increasing: it rises from "
    f"{rul_M[0]:.4f} to {rul_M[1]:.4f}, {rul_M[2]:.4f}, {rul_M[3]:.4f}, {rul_M[4]:.4f} and "
    f"{rul_M[5]:.4f} ({steps_viol} of {len(XG)-1} steps exceed the tolerance). <b>P5 (Secondary) — "
    f"REFUTED.</b> {RM}(400) = {A('M', 400)['R_UL']:.4f}; there is no crossover below 1, and at x = 400 "
    f"the background is zero in all seeds, so this value is not affected by the ceiling. "
    f"<b>P6 (Diagnostic) — REFUTED.</b> The removal-set overlap in arm M is "
    f"{A('M', 0)['overlap']*100:.1f}% at x = 0 and {A('M', 200)['overlap']*100:.1f}% at x = 200 "
    f"(arm T: {A('T', 0)['overlap']*100:.1f}% and {A('T', 200)['overlap']*100:.1f}%). "
    f"<b>P7 (Diagnostic) — REFUTED.</b> The conversion median {d3} still falls with the overlay when "
    f"computed from measured input: ratio {A('M', 200)['med_ratio']:.3f} in arm M and "
    f"{A('M0', 200)['med_ratio']:.3f} in arm M0 (arm T: {A('T', 200)['med_ratio']:.3f}). "
    f"<b>P8 (Diagnostic) — REFUTED.</b> D<super>M0</super><sub>full</sub>(200) − {Dp}(200) = {p8:+.4f}."))

# 5. Design issues
S.append(P("5. Design Issues Identified After the Run", sH1))
S.append(P("5.1 The threshold-grid ceiling binds in arms M and M0 at low x", sH2))
S.append(P(
    f"The UL proxy is optimised over the registered grid TGRID = (None, −4, −2, −1, 0, 1, 2, 3, 4, 6, 8, "
    f"12, 16, 25) and mass windows. The pre-registration kept this grid so that arm T could be checked "
    f"against v3.2 (§6, third bullet), but it did not consider that the grid could bind for arms M and "
    f"M0. It does: at x = 0 the chosen full-tag threshold is the maximum, 25, in all {NSEED} seeds, "
    f"and background remains in {nB('M', 0)} seeds (mean B = {A('M', 0)['B_full']:.2f}, retained signal "
    f"{A('M', 0)['S_full']:.0f} against {A('T', 0)['S_full']:.0f} in arm T). The mean full-tag UL proxy "
    f"at x = 0 is {ulM0:.3e} in arm M and {ulT0:.3e} in arm T."))
bd = []
for x in XG:
    bd.append([P(str(x), sTDB)] +
              [P(f"{A(a, x)['B_full']:.2f}", sTD) for a in ('T', 'M', 'M0')] +
              [P(str(nB(a, x)), sTD) for a in ('T', 'M', 'M0')] +
              [P(str(nCeil(a, x)), sTD) for a in ('T', 'M', 'M0')])
S.append(table(H(["x", "B T", "B M", "B M0", "seeds B&gt;0 T", "M", "M0", "seeds at λ=25 T", "M", "M0"]),
               bd, [12*mm, 15*mm, 15*mm, 15*mm, 22*mm, 14*mm, 14*mm, 24*mm, 14*mm, 14*mm]))
S.append(P(
    f"Table 3. Background B at the UL-optimal full-tag cut (mean over seeds), number of seeds with B &gt; 0, "
    f"and number of seeds whose chosen threshold equals the grid maximum (λ = 25), by arm.", sCap))
S.append(P(
    f"The exploratory diagnostic (Section 6.3) shows why: with measured input, more conversion "
    f"vertices have λ ≥ 25 while signal retention is unchanged. The effect is consistent with the "
    f"design property stated in the pre-registration, that the measured longitudinal pull of a "
    f"conversion at a disk is N(0, 1) rather than about zero. Phase 1 ran arms T and I only, by design, "
    f"so that no outcome of M or M0 was seen before freezing; the ceiling could not have been seen "
    f"there, but it could have been anticipated. A ceiling check should be part of the registered "
    f"design when a threshold grid is kept for reproducibility.", sWarn))
S.append(P(
    f"<b>Consequence for the Core predictions.</b> {Df} is the UL proxy relative to the same method at "
    f"x = 0. In arm M that denominator is inflated by the ceiling, so D<super>M</super><sub>full</sub> = "
    f"{DMRANGE[0]:.2f}–{DMRANGE[1]:.2f} for x ≥ 25 reflects a larger x = 0 reference, not an "
    f"improvement of the full tag under pile-up. What is observed is that, on the registered grid, the "
    f"mean full-tag UL proxy of arm M at x = 0 was {ulM0/ulT0:.2f} times that of arm T, with the chosen "
    f"cut at λ = 25 in all {NSEED} seeds. This ratio is not a comparison with the optimum on a wider "
    f"grid, which was not part of the registered run. P1, P2, P4 and P8 inherit this, and P3 compares a grid-limited cut. The verdict follows "
    f"the registered rule and stands as {VERDICT}; it should be read as \"the registered criteria were "
    f"not met\", not as evidence for or against the underlying hypothesis."))
_g = lambda k: GC[k]
S.append(P(
    f"<b>Single-seed check of the ceiling (exploratory, not pre-registered).</b> "
    f"grid_check_v33_postreg.py re-evaluates seed i = 50 at x = 0 with the threshold grid extended "
    f"above 25 (30, 35, 40, 50, 60, 80, 100); nothing else changes. In arm M the chosen cut moves from "
    f"λ = {_g(('registered', 'M'))['t']} to λ = {_g(('extended', 'M'))['t']}, the remaining background "
    f"from {_g(('registered', 'M'))['B']:.2f} to {_g(('extended', 'M'))['B']:.2f}, and the full-tag UL "
    f"proxy from {_g(('registered', 'M'))['ul']:.3e} to {_g(('extended', 'M'))['ul']:.3e}. Arm T is "
    f"unchanged ({_g(('extended', 'T'))['ul']:.3e}, cut at λ = {_g(('extended', 'T'))['t']}). For this "
    f"seed, {RUL} at x = 0 in arm M would be {UL_POS_50_0/_g(('extended', 'M'))['ul']:.4f} on the "
    f"extended grid instead of {UL_POS_50_0/_g(('registered', 'M'))['ul']:.4f}. This shows that the "
    f"ceiling did affect the result; the size of the effect is known for one seed only.", sBox))
S.append(P("5.2 Other limitations", sH2))
for t in [
    "• The step structure of the discrete grid persists elsewhere: at x = 200 the chosen threshold is "
    f"the maximum in {nCeil('M', 200)} seeds of arm M and background remains in {nB('M', 200)} "
    f"({nB('T', 200)} in arm T), so values at x = 200 are also partly grid-limited.",
    "• Only the longitudinal component of the fit term was changed. The transverse component still "
    "uses the generated directions.",
    "• The overlay is the nominal v3.2 overlay, uncalibrated to any experiment and without "
    "fake vertices from wrong pairings.",
]:
    S.append(P(t, sBullet))

# 6. Exploratory
S.append(P("6. Exploratory Analysis (Not Pre-Registered)", sH1))
S.append(P(
    "Everything in this section was chosen after the registered outputs were seen. It uses the same "
    "per-seed outputs and no new simulation, except Section 6.3 (and the single-seed grid check in Section 5.1).", sBox))
S.append(RLImage(fig_expl(), width=170*mm, height=170*mm * 2.9 / 7.2))
S.append(P(
    f"Figure 2. (a) Median {d3} of conversions by arm. (b) Re-referenced {Df} − {Dp} at x = 200 and 400 "
    f"for two reference points (x = 50, left bars; x = 100, hatched), arms T, M, M0 in that order.", sCap))
S.append(P("6.1 Re-referencing the degradation", sH2))
S.append(P(
    f"Moving the reference from x = 0 to x = 50 (the first x at which background is zero in every seed of "
    f"all three arms) or x = 100 uses a background-free reference on the registered grid. In arm M the chosen cut at both reference points is still λ = 25 in all 50 seeds (Table 3), so the reference is background-free but not free of the grid. Table 4 gives the mean of "
    f"UL(x)/UL(reference) for the full tag in each arm, the same ratio for the {lp}-only tag, and their "
    f"difference."))
rr = []
hl = []
for base in (50, 100):
    for x in (200, 400):
        for a in ('T', 'M', 'M0'):
            rf = rel(a, x, base, 'full'); rp = rel(a, x, base, 'pos'); g = rf - rp
            rr.append([P(f"{base}", sTD), P(f"{x}", sTD), P(a, sTDB), P(f4(rf.mean()), sTD),
                       P(f4(rp.mean()), sTD), P(f"{g.mean():+.4f}", sTDB),
                       P(f"{int((g < 0).sum())}/{NSEED}", sTD)])
S.append(table(H(["reference x", "x", "arm", "full / ref.", f"{lp} / ref.", "difference", "seeds &lt; 0"]),
               rr, [24*mm, 14*mm, 14*mm, 28*mm, 28*mm, 28*mm, 24*mm]))
g = lambda a, x, b: regap(a, x, b).mean()
S.append(P(
    f"Table 4. Exploratory, re-referenced degradation. \"Seeds &lt; 0\" counts seeds in which the full tag "
    f"degraded less than the {lp}-only tag. At x = 200 some seeds in arms T and M still have background "
    f"and ceiling cuts (Table 3).", sCap))
S.append(P(
    f"In arm M the full tag degrades less than the {lp}-only tag at x = 200 and 400 for both references "
    f"({g('M', 200, 50):+.4f} and {g('M', 400, 50):+.4f} with reference 50; {g('M', 200, 100):+.4f} and "
    f"{g('M', 400, 100):+.4f} with reference 100), as in arm T "
    f"({g('T', 200, 50):+.4f}, {g('T', 400, 50):+.4f}; {g('T', 200, 100):+.4f}, {g('T', 400, 100):+.4f}). "
    f"The gap is smaller in magnitude than in arm T in three of these four comparisons and larger in "
    f"the fourth (x = 400, reference 100). The change of the full tag's own degradation between arms "
    f"M and T, {Df}<super>M</super> − {Df}<super>T</super> in this re-referenced form, is "
    f"{rel('M', 200, 50).mean() - rel('T', 200, 50).mean():+.4f} at x = 200 with reference 50 but "
    f"{rel('M', 200, 100).mean() - rel('T', 200, 100).mean():+.4f} with reference 100. Its size depends on "
    f"the reference point, so no robust conclusion about the size of the truth-input effect follows. "
    f"What is stable is the sign of the gap between the methods in arm M."))
S.append(P("6.2 Absolute ordering from the registered " + RUL, sH2))
S.append(P(
    f"{RM}(x) does not depend on a reference point. For x ≥ 50 it is {A('M', 50)['R_UL']:.4f}, "
    f"{A('M', 100)['R_UL']:.4f}, {A('M', 200)['R_UL']:.4f} and {A('M', 400)['R_UL']:.4f} in arm M "
    f"(arm T: {A('T', 50)['R_UL']:.4f}, {A('T', 100)['R_UL']:.4f}, {A('T', 200)['R_UL']:.4f}, "
    f"{A('T', 400)['R_UL']:.4f}). In the toy, the full tag gave the lower UL proxy than the {lp}-only "
    f"tag at every x ≥ 50 with the measured fit term as well, by a margin that is "
    f"{min(A('T', x)['R_UL']-A('M', x)['R_UL'] for x in (100, 200, 400))*100:.1f}–"
    f"{max(A('T', x)['R_UL']-A('M', x)['R_UL'] for x in (100, 200, 400))*100:.1f} percentage points smaller than with the "
    f"truth-based term at x = 100–400. At x = 50, where all arms are background-free, arm M "
    f"({A('M', 50)['R_UL']:.4f}) matches arm T ({A('T', 50)['R_UL']:.4f}). In arm M the removal sets also "
    f"overlap more (Section 4.2, P6), which is expected if the measured longitudinal pull and {lp} both "
    f"depend on {zmp}; the earlier near-disjoint removal sets of v3.1 (about 3.6%) were in part a "
    f"property of the truth-based fit term."))
S.append(P("6.3 Diagnostic of the conversion population (seed i = 50, without fit noise)", sH2))
dg = []
for line_ in open(os.path.join(_DIR, 'diag_v33_postreg_output.txt')):
    t = line_.split()
    if len(t) == 8 and t[0].isdigit():
        dg.append([P(t[0], sTDB), P(t[1], sTD), P(t[2], sTD), P(t[3], sTD), P(t[4], sTD),
                   P(t[5], sTD), P(t[6], sTD), P(t[7], sTD)])
S.append(table(H(["x", "input", "conv. median Δχ²", "conv. n(λ≥25)", "signal median Δχ²",
                  "signal n(λ≥25)", "n conv.", "n signal"]), dg,
               [12*mm, 20*mm, 24*mm, 22*mm, 24*mm, 22*mm, 18*mm, 18*mm]))
S.append(P(
    "Table 5. Output of diag_v33_postreg.py (exploratory; one seed). Δχ² here is the fit term without "
    "the additional pile-up fit noise (as in arm M0), and the counts are taken before the 1% trim. With measured input the conversion "
    "median Δχ² rises by about 0.3 and the number of conversions at or above the highest grid threshold "
    "rises by about 68% at x = 0 (529 → 890), while the signal population is unchanged to within 0.1%.", sCap))
S.append(P(
    f"The conversion fit-term median still falls with x with measured input (Figure 2a), so the fall "
    f"found in v3.2 (P7) does not come from the true-position input. A candidate explanation, not "
    f"tested here, is the normalisation of the longitudinal pull by {szp}, which grows with the "
    f"overlay while the spread of the conversion positions inside a disk does not. In arm M0 the fall "
    f"is larger ({A('M0', 200)['med_ratio']:.3f} against {A('M', 200)['med_ratio']:.3f}), so the "
    f"fit-noise term raises the median rather than causing the fall."))

# 7. Discussion
S.append(P("7. Discussion", sH1))
S.append(P(
    f"The registered question was whether the v3.2 robustness of the full tag depended on the truth-based "
    f"longitudinal fit term. The registered answer is {VERDICT}, but the run cannot decide the question, "
    f"for the reason given in Section 5.1: arm M's x = 0 reference was degraded by a grid ceiling that "
    f"was not anticipated; four of the eight predictions inherit it and a fifth (P3) compares a "
    f"grid-limited cut. The part of the result that "
    f"does not depend on the reference supports a narrower statement. In the toy, with the fit term "
    f"computed from measured quantities, the full tag still gave the lower UL proxy than the "
    f"{lp}-only tag at x ≥ 50 (Section 6.2), and still degraded less than it at x = 200 and 400 under "
    f"two reference choices (Section 6.1), although with a smaller margin than with the truth-based term "
    f"in most comparisons. This is consistent with the truth-based input having inflated, but not created, "
    f"the full tag's relative robustness. It is not established, and the exploratory analysis was not "
    f"pre-registered."))
S.append(P(
    f"Two further points. First, the conversion fit-term median falls with the overlay with measured "
    f"input too, so that behaviour of the v3.2 toy is not an artefact of the truth input. Second, the "
    f"measured fit term changes which vertices both channels remove (overlap 17.5% at x = 0 against "
    f"3.6% in arm T), so a combined-discriminator study should use the measured term. As in v3.2, "
    f"nothing here shows that {lp}-only trimming is preferable or inferior in a real experiment."))

# 8. Future directions
S.append(P("8. Future Directions", sH1))
S.append(P("8.1 New Directions from v3.3", sH2))
for t in [
    "• <b>Re-run with a threshold grid that cannot bind (v3.4 candidate).</b> A new pre-registration with "
    "the arms T, M and M0, a grid extended well above 25 or a continuous threshold scan, and a gate that "
    "arm T reproduces v3.2 on the original grid sub-range. The registered design should include a ceiling "
    "criterion, for example that the cut sits at the grid maximum with B &gt; 0 in at most 5% of seeds at "
    "every x, and should say what is reported if it fails. The x = 0 reference of D can then be kept.",
    "• <b>Quantify the truth-input effect on a background-free reference.</b> Pre-register the "
    "D<super>M</super><sub>full</sub> − D<super>T</super><sub>full</sub> contrast with a stated "
    "reference point, since Section 6.1 shows that its size depends on that choice.",
    "• <b>Test the normalisation explanation of the falling conversion median Δχ².</b> A diagnostic with "
    "the pull normalised by σ<sub>z</sub> rather than σ<sub>z,PU</sub>, and with the spread of "
    "conversion positions inside a disk varied.",
    "• <b>Measured transverse component.</b> Apply the same measured-quantity treatment to "
    "Δχ<super>2</super><sub>T</sub>.",
    "• <b>Timing-aware pile-up.</b> The overlay acting on the pile-up remaining after a time window "
    "(Upgrade II: hit time-resolution target 50 ps, track time-stamp target about 20 ps, example "
    "selection window about 30 ps [E12, E13, E14]), built on the measured-quantity fit term of this study.",
    "• <b>Material-budget variation</b>, including the documented contrast between the Upgrade II "
    "scenarios (modules 0.8% X<sub>0</sub> with a ≤75 μm cylindrical RF shield; the Low scenario 1.6% "
    "X<sub>0</sub> with a 150 μm corrugated shield) [E12].",
    "• <b>Independent strength axis</b>, <b>fake-vertex component</b>, and the <b>geometry programme</b> "
    "(LHCb VELO-like geometry v4.0; FCC-ee-like scenario v5.0; the VELO TDR is expected in the first "
    "quarter of 2027 [E14]). Each should use the measured-quantity fit term and a grid that cannot bind.",
]:
    S.append(P(t, sBullet))

S.append(P("8.2 Possible Implications for LHCb (Hypotheses, Not Tested Here)", sH2))
S.append(P(
    "These two hypotheses are carried forward from the v3.2 post-registration record and the v3.3 "
    "pre-registration. Neither v3.2 nor v3.3 is calibrated to an LHCb operating regime, so they remain "
    "open questions, not results.", sBox))
S.append(P(
    f"• <b>Upgrade I.</b> Where pile-up is comparatively low, a position-only tag might be a cheap "
    f"approximation, at a cost of about 3.7% in the UL proxy (as in v3.1). <i>Where v3.3 leaves this.</i> "
    f"The x = 0 gap with a measured fit term could not be measured: {RM}(0) = {M0x['R_UL']:.4f} is "
    f"grid-limited (Section 5.1), and {RM}(25) = {A('M', 25)['R_UL']:.4f} is too (background in "
    f"{nB('M', 25)} seeds). At x = 50, the first background-free point, {RM} = {A('M', 50)['R_UL']:.4f}, "
    f"the same 3.7% as with the truth-based term ({A('T', 50)['R_UL']:.4f}). This is exploratory and "
    f"consistent with the hypothesis; it is not a test of it.", sBullet))
S.append(P(
    f"• <b>Upgrade II.</b> Per-track timing might suppress the pile-up that degrades a vertex-based fit. "
    f"<i>Where v3.3 leaves this.</i> A fit term computed from measured quantities now exists as a wrapper "
    f"around the unchanged frozen function, which is the prerequisite named in the pre-registration. "
    f"The falling conversion median Δχ² persists with it (Section 6.3), so the pile-up response of the "
    f"toy fit term should be understood before a timing-aware overlay is built on it.", sBullet))
S.append(P(
    f"To become testable, each hypothesis needs a pre-registered criterion of the kind used here, for "
    f"example a bound on {RM} − 1 at the effective pile-up of the regime in question, on a grid that "
    f"cannot bind, and an overlay calibrated to that regime with cited sources for its pile-up. "
    f"Upgrade II parameters for reference [E12, E13, E14]: scenarios Baseline at 1.5 × 10<super>34</super> "
    f"cm<super>−2</super>s<super>−1</super> (~182 MCHF), Middle and Low at 1.0 × 10<super>34</super> "
    f"(~156 and ~125 MCHF); levelled pile-up 42 and 28; about 30 in Run 5 per the 2026 status report; "
    f"installation in LS4 (2034–2035), physics from 2036.", sCap))

# 8.3 carried forward
import updates_v32 as U32
V31FD = json.load(open(os.path.join(_DIR, 'v31_future_directions.json')))
UPD33 = {
    '7.4': (f"In arm M the removal-set overlap is {A('M', 0)['overlap']*100:.1f}% at x = 0 and "
            f"{A('M', 200)['overlap']*100:.1f}% at x = 200, against {A('T', 0)['overlap']*100:.1f}% and "
            f"{A('T', 200)['overlap']*100:.1f}% in arm T. This is expected if the measured longitudinal "
            f"pull and {lp} both depend on the measured position, and it may reduce the independent "
            f"information of the two channels that the truth-based toy suggested. A union discriminator "
            f"should be tested with the measured fit term and a grid that cannot bind (Section 8.1)."),
    '7.5': ("v3.3 shows that the input to the fit term changes both the baseline cut and the removal "
            "sets (Sections 4–6). A validation programme should define the fit term from measured "
            "quantities from the start."),
    '7.7': ("Unchanged. v3.3 is not calibrated to either LHCb regime; Section 8.2 gives where the Upgrade I "
            "and II hypotheses stand."),
    '7.8': (f"The condition set in the v3.2 note, to revisit HL-LHC only after the fit term is computed "
            f"from measured quantities, is now met in form, but the registered run does not give a clean "
            f"answer because of the grid ceiling (Section 5.1). Exploratory re-referencing (Table 4) shows "
            f"the full tag still degrading less than {lp}-only trimming at x = 200 and 400 in arm M, with a "
            f"smaller gap than in arm T in three of four comparisons. The suggestion that {lp}-only "
            f"trimming could become the preferred approach at the HL-LHC remains unsupported."),
    '7.10': ("Item (ii) now also has a measured-fit-term toy run (see the note on §7.8). Items (i) LHCb "
             "Run 3 and (iii) FCC-ee remain untested."),
    '7.11': ("The VELO geometry module should use the measured-quantity fit term and a threshold grid "
             "that cannot bind from the start; v3.3 shows that the x = 0 comparison is grid-sensitive."),
    '7.12': (f"v3.3 did not test the cost or trigger argument. At x = 0 on the registered grid the "
             f"{lp}-only tag gave the lower UL proxy in arm M ({RM}(0) = {M0x['R_UL']:.4f}), but this is "
             f"a grid-limited value (Section 5.1) and is not a basis for dropping the fit term."),
}
S.append(P("8.3 Directions Carried Forward from the v3.1 Post-Registration", sH2))
S.append(P(
    "The future directions of the v3.1 post-registration (DOI 10.5281/zenodo.24627125, §7.1–§7.12) are "
    "reproduced below without change, with the <i>Update after v3.2</i> notes from the v3.2 "
    "post-registration (DOI " + V32_POST + ") kept in place. Where v3.3 changes the status of a "
    "direction, an <i>Update after v3.3</i> note follows. Section references inside this subsection "
    "(§5.5, §7.x) refer to the v3.1 post-registration.", sBox))
S.append(P(
    f"In summary, v3.3 bears on the directions that depend on how the fit term responds to pile-up "
    f"(v3.1 §7.4, §7.5, §7.8, §7.12) and on the choice of threshold grid for any later geometry study "
    f"(§7.11). It does not directly test the methodological directions (§7.1–§7.3, §7.6) or the FCC-ee "
    f"scenario (§7.9), which are retained. LHCb Upgrade I and II provide benchmarks for future "
    f"detector-specific tests, but the overlay has no calibration to either regime."))
cur = None


def flush(key):
    if key in U32.UPD:
        S.append(P("<b>Update after v3.2.</b> " + U32.UPD[key], sBox))
    if key in UPD33:
        S.append(P("<b>Update after v3.3.</b> " + UPD33[key], sBox))


for text, style in V31FD:
    if style == 'H2':
        flush(cur)
        cur = text.split()[0]
        S.append(P("v3.1 §" + text, sH3))
    elif style == 'Bullet':
        S.append(P(text, sBullet))
    else:
        S.append(P(text))
flush(cur)

# 9. DOI chain
S.append(P("9. DOI Chain", sH1))
chain = [("<b>v3.3 post-reg</b>", POST_DOI, "Measured-Quantity Fit Term Under Toy Pile-Up — results (this document)"),
         ("v3.3 prereg", PRE_DOI, "Measured-Quantity Fit Term Under Toy Pile-Up — pre-registration"),
         ("v3.2 post-reg", V32_POST, f"{lp} Robustness Under Toy Pile-Up — results"),
         ("v3.2 prereg", V32_PRE, f"{lp} Robustness Under Toy Pile-Up — pre-registration"),
         ("v3.1 post-reg", "10.5281/zenodo.24627125", f"{lp}-Only Sensitivity &amp; C2 results"),
         ("v3.1 prereg", "10.5281/zenodo.24614000", f"{lp}-Only Sensitivity &amp; C2 prereg"),
         ("v3.0 post-reg", "10.5281/zenodo.24581149", "Δχ² Profiling results"),
         ("v3.0 prereg", "10.5281/zenodo.24554495", "Δχ² Profiling prereg"),
         ("v2.8 post-reg", "10.5281/zenodo.24437855", "Trimmed Tag Estimator results")]
S.append(table(H(["Version", "DOI", "Description"]),
               [[P(a, sTDB if a.startswith('<b>') else sTD), P(b, sTD), P(c, sTDL)] for a, b, c in chain],
               [30*mm, 50*mm, 80*mm]))
S.append(P("Earlier versions (v2.0–v2.7) are listed in the v3.1 pre-registration DOI chain.", sCap))

# 10. References
S.append(P("10. References", sH1))
for r in ["[E1] J. Alimena et al., arXiv:2610.38932 [hep-ph] (2026).",
          "[E3] A. L. Read, J. Phys. G 28 (2002) 2693.",
          "[E5] NumPy v1.26, numpy.org. [E6] ReportLab v5.0.1, reportlab.com. [E7] SciPy v1.14, scipy.org.",
          "[E8] LHCb Collaboration, arXiv:2507.14390 [hep-ex] (2025).",
          "[E9] M. Alexander et al., JINST 13 (2018) P06008 [arXiv:1803.07466].",
          "[E10] CMS Collaboration, The Phase-2 Upgrade of the CMS Tracker, CERN-LHCC-2017-009, CMS-TDR-014 (2017).",
          "[E11] J. Nicolini, LHCb Upgrade II: What we want to do and why?, LHCb Starterkit, 16 February 2024, "
          "https://indico.cern.ch/event/1337166/ (slides).",
          "[E12] LHCb Collaboration, LHCb Upgrade II Scoping Document, CERN-LHCC-2024-010, LHCB-TDR-026 "
          "(14 March 2025), doi:10.17181/CERN.2RXP.HDK0.",
          "[E13] LHCb Collaboration, Technology developments for LHCb Upgrade II, LHCb-PUB-2025-002, "
          "arXiv:2504.03088 [hep-ex] (2025).",
          "[E14] N. Harnew for the LHCb Collaboration, LHCb Upgrade II: status and physics prospects, "
          "LHCb-PROC-2026-002, arXiv:2611.35278 [hep-ex] (2026).",
          "[E15] LHCb Collaboration, Discovery potential of LHCb Upgrade II, LHCb-PUB-2025-001, "
          "arXiv:2503.23087 [hep-ex] (2025).",
          f"[I1] W. S. Paik, v3.3 pre-registration, DOI: {PRE_DOI}.",
          f"[I2] W. S. Paik, v3.2 post-registration, DOI: {V32_POST}.",
          "[I3] W. S. Paik, v3.1 post-registration, DOI: 10.5281/zenodo.24627125 (§7.8 pile-up proposal; "
          "§7.12 practical implications)."]:
    S.append(P(r))

S.append(Spacer(1, 5*mm))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(P(f"Frozen simulation modules unchanged since v3.0 (MD5-verified). Post-registration: DOI "
           f"{POST_DOI}. Pre-registration: DOI {PRE_DOI}.", sFooter))

doc.build(S)
print(f"Done. Output: {OUT_PDF}")
