#!/usr/bin/env python3
"""v3.3 Pre-Registration PDF generator.

Measured-Quantity Fit Term Under Toy Pile-Up (from v3.2 post-registration §8.1).
"""

import os, sys, io, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, HRFlowable, PageBreak, Image as RLImage)

_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _DIR)
import pileup_v32 as pu

PREREG_DOI = os.environ.get('V33_DOI', '10.5281/zenodo.24738080')
DATE = '2026-12-02'
V32_POST = '10.5281/zenodo.24694717'
V32_PRE = '10.5281/zenodo.24650330'

CL = json.load(open(os.path.join(_DIR, 'v33_prefreeze_closure.json')))

# ── Fonts ──
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
for name, path in [
    ('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
    ('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
    ('DejaVu-Italic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf'),
]:
    if os.path.exists(path):
        pdfmetrics.registerFont(TTFont(name, path))
FONT, FONTB, FONTI = 'DejaVu', 'DejaVu-Bold', 'DejaVu-Italic'

BLUE = HexColor('#2c5f8a'); GREY = HexColor('#888888'); LTGREY = HexColor('#dddddd')
WHITE = HexColor('#ffffff'); LTYELLOW = HexColor('#fff8e1')

sTitle = ParagraphStyle('Title', fontName=FONTB, fontSize=16, leading=20, textColor=BLUE,
                        alignment=TA_CENTER, spaceAfter=4*mm)
sSubTitle = ParagraphStyle('SubTitle', fontName=FONT, fontSize=10, leading=13, textColor=GREY,
                           alignment=TA_CENTER, spaceAfter=6*mm)
sH1 = ParagraphStyle('H1', fontName=FONTB, fontSize=13, leading=16, textColor=BLUE,
                     spaceBefore=8*mm, spaceAfter=3*mm)
sH2 = ParagraphStyle('H2', fontName=FONTB, fontSize=11, leading=14, textColor=BLUE,
                     spaceBefore=5*mm, spaceAfter=2*mm)
sBody = ParagraphStyle('Body', fontName=FONT, fontSize=9, leading=12, alignment=TA_JUSTIFY,
                       spaceAfter=2*mm)
sEq = ParagraphStyle('Eq', fontName=FONT, fontSize=9, leading=13, alignment=TA_CENTER,
                     spaceBefore=1*mm, spaceAfter=2*mm)
sBullet = ParagraphStyle('Bullet', fontName=FONT, fontSize=9, leading=12, leftIndent=10*mm,
                         spaceAfter=1.5*mm, alignment=TA_JUSTIFY)
sCaption = ParagraphStyle('Caption', fontName=FONTI, fontSize=8, leading=10, textColor=GREY,
                          spaceAfter=3*mm, alignment=TA_JUSTIFY)
sFooter = ParagraphStyle('Footer', fontName=FONTI, fontSize=7.5, leading=10, textColor=GREY,
                         alignment=TA_CENTER, spaceBefore=3*mm)
sBox = ParagraphStyle('Box', parent=sBody, backColor=LTYELLOW, borderPadding=4,
                      spaceBefore=2*mm, spaceAfter=4*mm)
sTH = ParagraphStyle('TH', fontName=FONTB, fontSize=8, leading=10, textColor=WHITE)
sTD = ParagraphStyle('TD', fontName=FONT, fontSize=8, leading=10, alignment=TA_CENTER)
sTDL = ParagraphStyle('TDL', fontName=FONT, fontSize=8, leading=10, alignment=TA_LEFT)
sTDB = ParagraphStyle('TDB', fontName=FONTB, fontSize=8, leading=10, alignment=TA_CENTER)

lp = "λ<sub>pos</sub>"
d3 = "Δχ<super>2</super><sub>3D</sub>"
dL = "Δχ<super>2</super><sub>L</sub>"
dz = "Δχ<super>2</super><sub>z</sub>"
sz = "σ<sub>z</sub>"
szp = "σ<sub>z,PU</sub>"
zm = "z<sub>m</sub>"
zmp = "z<sub>m,PU</sub>"
mu = "μ<sub>PU</sub>"
Df = "D<sub>full</sub>"
Dp = "D<sub>pos</sub>"
RUL = "R<sub>UL</sub>"
DfM = "D<super>M</super><sub>full</sub>"
DfT = "D<super>T</super><sub>full</sub>"
DfM0 = "D<super>M0</super><sub>full</sub>"
RM = "R<super>M</super><sub>UL</sub>"


def P(t, s=sBody):
    return Paragraph(t, s)


def make_table(header, rows, widths):
    t = Table([header] + rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), BLUE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.4, LTGREY),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, HexColor('#f7f9fc')]),
        ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]))
    return t


def H(cells):
    return [P(c, sTH) for c in cells]


# ── Figure 1: design inputs only (no outcome of arms M or M0) ──
def fig_design():
    xs = np.linspace(0, 400, 401)
    grid = np.array([0, 25, 50, 100, 200, 400])
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7), dpi=200)
    ax = axes[0]
    for fn, c, lab in [(lambda x: pu.sz_factor(x, 1.0), '#1f6fb4', r'$\sigma_{z,\mathrm{PU}}/\sigma_z$'),
                       (lambda x: np.sqrt(x / pu.MU_REF), '#d0611a', r'$\tau/\tau_0$')]:
        ax.plot(xs, fn(xs), color=c, lw=2)
        ax.plot(grid, fn(grid), 'o', color=c, ms=4.5, mec='white', mew=1.2)
        ax.text(405, fn(400.0), lab, color='#333333', fontsize=7, va='center')
    ax.set_xlim(0, 470); ax.set_xticks(grid)
    ax.set_xticklabels(['0', '25', '50', '100', '200', '400'], fontsize=6.5)
    ax.set_xlabel(r'$x = s\cdot\mu_\mathrm{PU}$ (registered axis)', fontsize=8)
    ax.set_ylabel('overlay factor', fontsize=8)
    ax.set_title('(a) v3.2 overlay, unchanged', fontsize=8, loc='left')

    ax = axes[1]
    # Longitudinal pull of a conversion exactly at a disk, per arm (analytic, from the code)
    ax.plot(xs, np.zeros_like(xs), color='#7b4fa0', lw=2)
    ax.text(405, 0.07, 'truth z (arm T)', color='#333333', fontsize=7, va='bottom')
    ax.fill_between(xs, -1, 1, color='#1f6fb4', alpha=0.15, lw=0)
    ax.plot(xs, np.ones_like(xs), color='#1f6fb4', lw=1.2)
    ax.plot(xs, -np.ones_like(xs), color='#1f6fb4', lw=1.2)
    ax.text(405, 1.0, r'measured $z_m$' + '\n(arms M, M0): ±1σ', color='#333333',
            fontsize=7, va='center')
    ax.set_xlim(0, 470); ax.set_ylim(-1.8, 1.8); ax.set_xticks(grid)
    ax.set_xticklabels(['0', '25', '50', '100', '200', '400'], fontsize=6.5)
    ax.set_xlabel(r'$x = s\cdot\mu_\mathrm{PU}$', fontsize=8)
    ax.set_ylabel(r'pull $(z_\mathrm{in}-Z_d)/\sigma_{z,\mathrm{PU}}$', fontsize=8)
    ax.set_title('(b) pull of a conversion at a disk', fontsize=8, loc='left')
    for a in axes:
        a.tick_params(labelsize=7, colors='#555555')
        a.grid(alpha=0.25, lw=0.5)
        for sp in ('top', 'right'):
            a.spines[sp].set_visible(False)
        for sp in ('left', 'bottom'):
            a.spines[sp].set_color('#999999')
    fig.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format='png'); plt.close(fig); buf.seek(0)
    return buf


OUT_PDF = os.path.join(_DIR,
    'ALP-ttbar_Toy-MC_v3.3_Pre-Registration_Measured-Quantity-Fit-Term-Under-Toy-Pile-Up_2026-12-02.pdf')
doc = SimpleDocTemplate(OUT_PDF, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm,
                        topMargin=18*mm, bottomMargin=18*mm,
                        title='ALP-ttbar Toy MC v3.3 Pre-Registration', author='W. S. Paik')
S = []

# ── Title ──
S.append(P("ALP → e<super>+</super>e<super>−</super> Toy MC v3.3 — Pre-Registration", sTitle))
S.append(P("Measured-Quantity Fit Term Under Toy Pile-Up",
           ParagraphStyle('SubMain', parent=sSubTitle, fontSize=11, textColor=BLUE)))
S.append(P(f"W. S. Paik (Independent Researcher, Auckland, New Zealand)&nbsp;&nbsp;|&nbsp;&nbsp;"
           f"DOI: {PREREG_DOI}&nbsp;&nbsp;|&nbsp;&nbsp;{DATE}<br/>"
           f"Predecessor: v3.2 post-registration, DOI {V32_POST}", sSubTitle))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(Spacer(1, 4*mm))

# ── 1. Abstract ──
S.append(P("1. Abstract", sH1))
S.append(P(
    f"The v3.2 post-registration (DOI {V32_POST}) refuted its central prediction: under a "
    f"preregistered toy pile-up overlay, the full material tag degraded less than {lp}-only "
    f"trimming (at {mu} = 200, {Df} = 1.0009 and {Dp} = 1.0215; {Df} − {Dp} = −0.0206, negative "
    f"in all 50 seeds). It also identified a feature of the toy that may have favoured the full "
    f"tag: the frozen simulator computes the longitudinal part of the fit term, {dL}, from the "
    f"<i>true</i> vertex position, while {lp} uses the <i>measured</i> position {zm}. This was "
    f"reported as a plausible contributing factor, not an established cause."))
S.append(P(
    f"This pre-registration tests that factor directly. A non-frozen wrapper recomputes {dL} from "
    f"the measured, pile-up-smeared position {zmp} by calling the unchanged frozen function, and the "
    f"v3.2 overlay is otherwise kept exactly as it was. Four arms run on the same 50 seeds, samples "
    f"and pile-up random numbers: the truth-based v3.2 control (T), an identity check (I), the "
    f"measured-position arm (M, primary) and a measured-position arm without the ad hoc fit noise "
    f"(M0, sensitivity). The overlay is scanned along the single axis it actually depends on, "
    f"x = s·{mu} ∈ {{0, 25, 50, 100, 200, 400}}, which removes the degeneracy reported in v3.2."))
S.append(P(
    f"Two gates and eight predictions (3 Core, 2 Secondary, 3 Diagnostic) are fixed below. Before "
    f"freezing, both gates were run on the registered seeds: the identity arm reproduced arm T "
    f"exactly, and arm T reproduced all 500 archived v3.2 per-seed rows with zero deviation. No "
    f"output of arms M or M0 on the registered seeds exists at the time of freezing. Section 8 "
    f"carries the future directions forward and records, as hypotheses, possible implications for "
    f"LHCb Upgrade I and II."))

# ── 2. Motivation ──
S.append(P("2. Motivation and Context", sH1))
S.append(P("2.1 v3.2 Results Relevant to This Study", sH2))
ref_rows = [
    ["0", "1.0000", "1.0000", "1.0374", "4.92"],
    ["25", "1.0033", "1.0033", "1.0374", "4.72"],
    ["50", "1.0064", "1.0064", "1.0375", "4.60"],
    ["100", "1.0005", "1.0120", "1.0493", "4.36"],
    ["200", "1.0009", "1.0215", "1.0587", "3.91"],
    ["400", "1.0114", "1.0367", "1.0634", "3.27"],
]
S.append(make_table(H(["x = s·μ<sub>PU</sub>", Df, Dp, RUL, f"median {d3} (conv.)"]),
                    [[P(r[0], sTDB)] + [P(c, sTD) for c in r[1:]] for r in ref_rows],
                    [30*mm, 30*mm, 30*mm, 30*mm, 40*mm]))
S.append(P(
    f"Table 1. Published v3.2 values (means over 50 seeds), regrouped by x. These are the values "
    f"arm T must reproduce (gate G1). Where v3.2 ran several (μ<sub>PU</sub>, s) pairs with the same "
    f"x, the results were identical.", sCaption))
S.append(P(
    f"Three features of v3.2 shape this design. First, at every optimum the background was below the "
    f"floor of the UL formula (B ≤ 2.2), so the UL proxy was 3/S and the differences were differences "
    f"in retained signal. Second, the median {d3} of conversions <i>fell</i> as the overlay grew "
    f"(4.92 → 3.27), which is unexpected for a fit term that should become less, not more, "
    f"conversion-like under pile-up. Third, the overlay depended only on s·{mu}, so the strength "
    f"scan was not independent of the {mu} scan."))

S.append(P("2.2 Why the Input to the Fit Term Matters", sH2))
S.append(P(
    f"In the frozen function compute_dchi2_endcap(), the longitudinal component is the squared pull "
    f"of the vertex to the nearest disk, {dL} = (min<sub>d</sub> |z − Z<sub>d</sub>| / {sz})<super>2"
    f"</super> plus fixed-seed noise, with z the <b>true</b> vertex position. In v3.2 the overlay "
    f"inflated {sz} to {szp} and re-smeared {zm}, but z stayed the truth. For a conversion produced "
    f"at a disk the truth pull is therefore close to zero at every overlay strength, and it only "
    f"shrinks as {szp} grows; the fit term cannot see the extra smearing that the position term "
    f"sees. A real vertex fit has no access to the true position. If the full tag's robustness in "
    f"v3.2 came from this, it should weaken when {dL} is built from {zmp}. If it came from something "
    f"else (for example the threshold re-optimisation noted in v3.2), it should survive.", sBox))

# ── 3. Design ──
S.append(PageBreak())
S.append(P("3. Experimental Design", sH1))
S.append(P("3.1 Configuration (unchanged from v3.1 and v3.2)", sH2))
cfg = [
    ["Configuration", "E3: f = 0.25, η<sub>ref</sub> = 2.0, B = 3.8 T, 17-band endcap geometry "
     "(f and B set explicitly by the v3.2 runner)"],
    ["Signal mass", "m<sub>a</sub> = 17 MeV"],
    ["Seeds", "i = 50–99 (50 seeds); data seeds 100·i + 5 (conversions), 100·i + 11 (signal); "
     "pile-up seeds 100·i + 77, 100·i + 78"],
    ["Sample sizes", "1.5 M conversions / 300 k signal generated; capped to 100 k / 50 k base"],
    ["Trimming", "k = 1% from each tail of the tag distribution over base conversions"],
    ["UL proxy", "Threshold × mass-window scan (registered TGRID), frozen upper_limit()"],
    ["Frozen modules", "endcap_sim.py (7daa81b2…), mtag_v24.py (39451a21…), mtag_v22.py (a687701e…)"],
    ["Unchanged v3.2 code", "run_v32_prereg.py (c6b7c539…), pileup_v32.py (86c676c5…); "
     "reference data v32_prereg_per_seed.csv (79950bec…)"],
    ["New module", "fitterm_v33.py (non-frozen wrapper); runner run_v33_prereg.py"],
]
S.append(make_table(H(["Item", "Value"]), [[P(a, sTDL), P(b, sTDL)] for a, b in cfg],
                    [34*mm, 126*mm]))

S.append(P("3.2 Measured-Quantity Fit Term", sH2))
S.append(P(
    f"The wrapper passes the frozen function a copy of each sample in which the true position z is "
    f"replaced by the measured position after the overlay, {zmp}. Everything else in the function is "
    f"unchanged: the transverse component Δχ<super>2</super><sub>T</sub>, the disk positions, the "
    f"normalisation {szp} and the fixed noise seeds. The two versions of the longitudinal term are:"))
S.append(P(f"truth (v3.2, arm T):&nbsp;&nbsp; {dL} = (min<sub>d</sub> |z − Z<sub>d</sub>| / "
           f"{szp})<super>2</super>", sEq))
S.append(P(f"measured (v3.3, arms M, M0):&nbsp;&nbsp; {dL} = (min<sub>d</sub> |{zmp} − "
           f"Z<sub>d</sub>| / {szp})<super>2</super>", sEq))
S.append(P(
    f"Because {zm} = z + {sz}·ξ in the frozen simulator and the overlay adds an independent "
    f"√({szp}<super>2</super> − {sz}<super>2</super>)·u<sub>z</sub>, the total smearing of {zmp} "
    f"equals {szp}. For a conversion produced exactly at a disk, the measured pull is therefore "
    f"distributed as N(0, 1) at every x, whereas the truth pull is zero (Figure 1b). This is a "
    f"property of the design, derived from the code, not a result. It means the measured fit term "
    f"is already less favourable to the full tag at x = 0, which is why P3 asks whether the full "
    f"tag still improves the toy UL proxy there."))

S.append(P("3.3 Arms", sH2))
arms = [
    ["T", "true z", "v3.2 overlay (σ<sub>z</sub>, z<sub>m</sub>, fit noise)",
     "The unchanged v3.2 function evaluate_config(); control"],
    ["I", "true z", "v3.2 overlay", "v3.3 code path with the truth input; must equal T exactly "
     "(gate G0)"],
    ["M", "measured z<sub>m,PU</sub>", "v3.2 overlay, including the fit noise with the v3.2 "
     "τ<sub>0</sub>", "<b>Primary.</b> Only the input to Δχ<super>2</super><sub>L</sub> differs "
     "from T"],
    ["M0", "measured z<sub>m,PU</sub>", "σ<sub>z</sub> and z<sub>m</sub> only, no fit noise",
     "Sensitivity: degradation from the measurement alone"],
]
S.append(make_table(H(["Arm", f"{dL} input", "Overlay", "Role"]),
                    [[P(a, sTDB), P(b, sTD), P(c, sTDL), P(d, sTDL)] for a, b, c, d in arms],
                    [12*mm, 30*mm, 55*mm, 63*mm]))
S.append(Spacer(1, 2*mm))
S.append(P(
    f"In arm M the fit-noise amplitude τ<sub>0</sub> is the v3.2 value for the same seed (the median "
    f"truth-based {d3} of base conversions at x = 0), so the overlay is identical to v3.2 in "
    f"absolute terms and the arm differs from T in one respect only. At x = 0 the overlay is the "
    f"identity, so arms M and M0 coincide there. {lp} does not use the fit term, so UL<sub>pos</sub> "
    f"and {Dp} are the same in every arm (checked in the smoke test)."))

S.append(P("3.4 Overlay Axis", sH2))
S.append(P(
    f"v3.2 showed after the run that its overlay depends only on the product x = s·{mu}: its ten "
    f"(μ<sub>PU</sub>, s) configurations sampled six distinct values of x. v3.3 therefore registers "
    f"x itself as the only axis, x ∈ {{0, 25, 50, 100, 200, 400}}, evaluated at s = 1 and "
    f"{mu} = x. These are exactly the six values v3.2 sampled, so every point of arm T has an archived "
    f"v3.2 counterpart. x is a nominal toy label and is not calibrated to any experiment. A strength "
    f"factor acting on a different part of the model is left to a later version (Section 8)."))

S.append(RLImage(fig_design(), width=165*mm, height=165*mm * 2.7 / 7.2))
S.append(P(
    f"Figure 1. Design inputs only. (a) The unchanged v3.2 overlay factors versus x, with the six "
    f"registered points. (b) Longitudinal pull entering {dL} for a conversion produced exactly at a "
    f"disk: zero with the truth input, N(0, 1) with the measured input at every x (shaded ±1σ). No "
    f"outcome of any arm is shown.", sCaption))

S.append(P("3.5 Pre-Freeze Checks (Disclosed)", sH2))
g1 = CL['g1']; g0 = CL['g0']
S.append(P(
    f"Three checks were run before freezing. None produced any output of arms M or M0 on the "
    f"registered seeds."))
S.append(P(
    f"• <b>Phase 1 on the registered seeds (arms T and I only).</b> G0: arm I equalled arm T exactly "
    f"for all {g0['n_seeds']} seeds, all six x and every recorded field "
    f"({len(g0['mismatches'])} mismatches). G1: arm T reproduced all "
    f"{g1['n_reference_rows']} archived v3.2 per-seed rows (maximum relative deviation "
    f"{g1['max_rel_deviation']:.0f}; best-cut thresholds identical; mean {RUL}(0) = "
    f"{g1['mean_r_ul0_T']:.4f}). Runtime {CL['runtime_s']:.0f} s on two cores. This reproduces "
    f"published v3.2 values and reveals no new outcome.", sBullet))
S.append(P(
    f"• <b>Smoke test (unregistered seed i = 0).</b> All four arms ran at all six x and returned "
    f"finite metrics; I equalled T; M equalled M0 at x = 0; UL<sub>pos</sub> was identical in T and "
    f"M. The runner prints pass/fail only; no metric values were displayed. Runtime ≈ 23 s.",
    sBullet))
S.append(P(
    f"• <b>Decision-logic tests (synthetic inputs only, 26 cases).</b> Gates failed, as required, "
    f"for a single differing field, a missing seed, a non-finite value, a duplicate reference row off "
    f"by 2×10<super>−7</super> relative, and a different best-cut threshold. With a gate failed every "
    f"prediction was NOT EVALUATED. Margin ties (0.01, and 0.01 + 10<super>−13</super>) were "
    f"REFUTED; non-finite metrics were NOT EVALUABLE; the P4 and P7 boundaries behaved as specified. "
    f"A zero x = 0 median in the P7 ratio gives a non-finite value (P7 NOT EVALUABLE, null in the "
    f"JSON) without stopping the run, and the other predictions are still evaluated.",
    sBullet))
S.append(P("Both gates are re-evaluated in the registered run and gate all predictions (§5.3)."))

# ── 4. Metrics ──
S.append(PageBreak())
S.append(P("4. Metrics", sH1))
S.append(P(
    f"For each seed, arm A and x, UL<super>A</super><sub>full</sub>(x) and UL<sub>pos</sub>(x) are "
    f"the optimised UL proxies after full-tag and {lp}-only trimming. Per seed:"))
S.append(P(f"D<super>A</super><sub>full</sub>(x) = UL<super>A</super><sub>full</sub>(x) / "
           f"UL<super>A</super><sub>full</sub>(0);&nbsp;&nbsp; {Dp}(x) = UL<sub>pos</sub>(x) / "
           f"UL<sub>pos</sub>(0);&nbsp;&nbsp; R<super>A</super><sub>UL</sub>(x) = UL<sub>pos</sub>(x) "
           f"/ UL<super>A</super><sub>full</sub>(x)", sEq))
S.append(P(
    f"Each arm is normalised to its own x = 0 value, so {DfM} measures how the measured-input full "
    f"tag degrades from its own starting point. Predictions use the mean over the 50 seeds of the "
    f"per-seed quantity named in the criterion (for differences, the mean of the per-seed "
    f"difference). The median {d3} ratio is med<super>A</super>(x)/med<super>A</super>(0) per seed, "
    f"where med is the median over base conversions of the {d3} that enters the tag (after the fit "
    f"noise where applied). The overlap and {dz}-ratio diagnostics keep their v3.1/v3.2 definitions. "
    f"Seed SDs are reported for every mean; if any seed value of a metric is non-finite, the metric "
    f"is non-finite. Best-cut S, B and thresholds are recorded for every point."))

# ── 5. Predictions ──
S.append(P("5. Hypothesis and Predictions", sH1))
S.append(P(
    f"<b>Hypothesis H<sub>3.3</sub>.</b> The full tag's <i>relative</i> pile-up robustness in v3.2 "
    f"depended on the truth-based input to its fit term. With the fit term computed from the measured "
    f"position (so that the fit term and the position term share the same measurement), the full "
    f"tag's UL proxy degrades, relative to its own x = 0 value, by more than in the truth-based arm "
    f"(P1) and by more than the {lp}-only proxy (P2), while the full tag still gives the better toy "
    f"UL proxy at x = 0 (P3). P1 and P2 compare relative degradation; which method has the lower "
    f"absolute UL proxy at each x is given by {RM}(x) (P4, P5).", sBox))
pr = [
    ["G0", "Gate", "Identity: v3.3 code path with true z equals the v3.2 function",
     "exact for all seeds, all x, all fields"],
    ["G1", "Gate", "Arm T reproduces archived v3.2 per-seed values",
     f"all 50 seeds, all x, every matching v3.2 row: UL<sub>full</sub>, UL<sub>pos</sub>, {RUL} "
     f"within relative 10<super>−9</super>; thresholds identical; mean {RUL}(0) = 1.0374"],
    ["P1", "Core", "Measured fit term degrades the full tag more than the truth-based one",
     f"mean[{DfM}(200) − {DfT}(200)] &gt; 0.01"],
    ["P2", "Core", f"With the measured fit term, the full tag degrades faster than {lp}",
     f"mean[{DfM}(200) − {Dp}(200)] &gt; 0.01"],
    ["P3", "Core", "Full tag (measured fit term) still improves the toy UL proxy at x = 0",
     f"{RM}(0) &gt; 1"],
    ["P4", "Secondary", f"{RM} non-increasing in x",
     f"{RM}(x<sub>k+1</sub>) ≤ {RM}(x<sub>k</sub>) + 0.0005 for all five steps"],
    ["P5", "Secondary", "Crossover at the strongest overlay", f"{RM}(400) &lt; 1"],
    ["P6", "Diagnostic", "Removal sets remain distinct (M)", "overlap<super>M</super>(200) &lt; 10%"],
    ["P7", "Diagnostic", f"Conversion {d3} median does not fall (M)",
     "mean[med<super>M</super>(200) / med<super>M</super>(0)] ≥ 0.90"],
    ["P8", "Diagnostic", "P2 without the ad hoc fit noise (M0)",
     f"mean[{DfM0}(200) − {Dp}(200)] &gt; 0.01"],
]
S.append(make_table(H(["ID", "Tier", "Prediction", "Criterion"]),
                    [[P(r[0], sTDB), P(r[1], sTD), P(r[2], sTDL), P(r[3], sTDL)] for r in pr],
                    [12*mm, 20*mm, 62*mm, 66*mm]))
S.append(Spacer(1, 2*mm))
S.append(P("x = 200 corresponds to the v3.2 headline point (μ<sub>PU</sub> = 200, s = 1).", sCaption))

S.append(P("5.1 Rationale", sH2))
S.append(P(
    f"P1 and P2 follow if the fit term's resistance to the overlay in v3.2 came from the truth input: "
    f"with {zmp} the fit term sees the same extra smearing as the position term, and the full tag "
    f"contains both. The opposite outcome is plausible and would be informative. Because the "
    f"measured fit term is already less favourable to the full tag at x = 0 (Section 3.2), {DfM} "
    f"starts from a weaker point and may have less to lose, so P1 could be refuted even if the fit "
    f"term is weaker overall; this is why P3 and the absolute {RM} values are reported alongside. "
    f"If P1 is refuted, the change of input did not degrade the full tag by more than the registered "
    f"0.01 margin at x = 200; the truth-based input is then not shown to explain v3.2, and the "
    f"threshold and retained-signal mechanism identified there becomes the leading candidate."))
S.append(P(
    f"P4 and P5 ask whether {lp}-only trimming catches up with, or overtakes, the full tag as the "
    f"overlay grows once the fit term is realistic. P4 allows a step tolerance of 0.0005, about 40% "
    f"of the seed SD of the v3.2 gap at x = 200 (0.0013), so that seed-level jitter in a flat "
    f"curve does not count as an increase; it is fixed here, before any arm-M output exists. P6–P8 "
    f"are diagnostics and do not enter the verdict. P7 tests the design expectation of Section 3.2: "
    f"in arm T the conversion median fell to 0.80 of its x = 0 value at x = 200 (Table 1); with the "
    f"measured input it is expected to stay within 10%. P8 checks whether P2 depends on the ad hoc "
    f"fit noise, which has no physical model behind it."))

S.append(P("5.2 Interpretation Map", sH2))
imap = [
    ["P1 ✓, P2 ✓, P3 ✓", "SUPPORTED", "The v3.2 relative robustness of the full tag was tied to "
     "the truth input: with the measured fit term its UL proxy degrades, relative to x = 0, by more "
     "than in arm T and by more than the λ<sub>pos</sub>-only proxy, while it still gives the better "
     "toy UL proxy at x = 0. Whether λ<sub>pos</sub>-only trimming also reaches the lower absolute UL "
     "proxy under pile-up is read from R<super>M</super><sub>UL</sub>(x) (P4, P5), not from this "
     "verdict."],
    ["P1 ✓, P2 or P3 ✗", "PARTIAL", "The input change degraded the full tag by more than 0.01 beyond "
     "arm T, but either its relative degradation did not exceed that of λ<sub>pos</sub> by more than "
     "0.01 (P2 ✗), or it no longer gave the better toy UL proxy at x = 0 (P3 ✗)."],
    ["P1 ✗", "NOT SUPPORTED", "The input change did not degrade the full tag by more than the "
     "registered 0.01 margin at x = 200; within this toy, the truth-based input is not shown to "
     "explain the v3.2 result."],
]
S.append(make_table(H(["Core outcome", "Verdict", "Reading"]),
                    [[P(a, sTD), P(b, sTDB), P(c, sTDL)] for a, b, c in imap],
                    [32*mm, 28*mm, 100*mm]))

S.append(P("5.3 Decision Rules", sH2))
for t in [
    "• <b>Gates first.</b> The registered run computes arms T and I for all 50 seeds and all x, then "
    "evaluates G0 and G1. Arms M and M0 are run only if both pass. If either fails, every prediction "
    "is recorded as NOT EVALUATED, the run is reported as a code failure, and the cause is "
    "investigated before any re-run, which would be declared as a deviation.",
    "• <b>Thresholds are fixed.</b> The 0.01 margin applies to P1, P2 and P8. A difference of 0.01 "
    "or less counts as REFUTED; differences are rounded to 10 decimal places before comparison, so "
    "floating-point error cannot push a tie over the margin. The same rounding applies to P3, P4, "
    "P5 and P7.",
    "• <b>Non-finite values.</b> A prediction whose metric is non-finite is NOT EVALUABLE, distinct "
    "from REFUTED, and is written as null in the JSON output.",
    "• <b>Overall verdict.</b> NOT EVALUATED if a gate fails; INDETERMINATE if any of P1–P3 is NOT "
    "EVALUABLE; NOT SUPPORTED if P1 is refuted; SUPPORTED if P1, P2 and P3 are all confirmed; "
    "PARTIAL otherwise. The runner writes the verdict to the scorecard CSV and the results JSON.",
    "• <b>Reporting.</b> All predictions are reported, including refutations, together with arm M0 "
    "and the best-cut S, B and thresholds. Any deviation from this document is listed explicitly in "
    "the post-registration.",
]:
    S.append(P(t, sBullet))

# ── 6. Limitations ──
S.append(P("6. Interpretive Limits", sH1))
for t in [
    f"• Only the longitudinal component changes. The transverse component Δχ<super>2</super><sub>T"
    f"</sub> still uses the generated track directions plus fixed-seed noise, and the overlay does "
    f"not act on it. v3.3 therefore removes the truth input that v3.2 identified, not every "
    f"idealisation of the toy fit.",
    "• The overlay is the v3.2 overlay: nominal, uncalibrated to any experiment, and without fake "
    "vertices from wrong pairings of pile-up tracks. x is a toy label.",
    "• The registered threshold grid is kept so that arm T can be checked against v3.2. The step "
    "structure it produces in the UL proxy (seen in Table 1) remains; a finer grid is a separate "
    "study.",
    f"• P1 and P2 compare relative degradation, each method against its own x = 0 value; P3 "
    f"compares the two toy UL proxies at x = 0 only. Even if all three are confirmed, the full tag "
    f"can still have the lower absolute UL proxy at x &gt; 0; "
    f"the absolute ordering is given only by {RM}(x). No statement about which method is better "
    f"under pile-up follows from the Core verdict alone.",
    f"• A SUPPORTED verdict would show that the v3.2 relative-robustness result depended on one toy "
    f"feature. It would not show that {lp}-only trimming is preferable in a real experiment, which "
    f"still requires the validation programme of the v3.1 post-registration (§7.5).",
]:
    S.append(P(t, sBullet))

# ── 7. Outputs ──
S.append(P("7. Archived Code and Outputs", sH1))
S.append(P(
    "run_v33_prereg.py (runner, with --closure and --smoke modes), fitterm_v33.py (wrapper), "
    "generate_v33_prereg.py (this document), v33_prefreeze_closure.json (Phase 1 gate results), the "
    "unchanged v3.2 modules run_v32_prereg.py and pileup_v32.py, the archived v3.2 per-seed reference "
    "v32_prereg_per_seed.csv, and the three frozen modules. The runner verifies the MD5 of the frozen "
    "modules, the v3.2 modules and the reference file before running. The registered run writes "
    "v33_prereg_results.json, v33_prereg_per_seed.csv and v33_prereg_prediction_scorecard.csv."))

# ── 8. Future directions ──
S.append(P("8. Future Directions", sH1))
S.append(P("8.1 Programme after v3.3", sH2))
for t in [
    "• <b>Timing-aware pile-up (v3.4 candidate).</b> A variant in which the overlay acts on the "
    "pile-up remaining after a time window rather than on the nominal pile-up. LHCb Upgrade II plans "
    "a hit time-resolution target of 50 ps, a track time-stamp target of about 20 ps and, as an "
    "example, a selection window of about 30 ps [E12, E13, E14]. This should be built on whichever "
    "fit term v3.3 shows to be appropriate.",
    "• <b>Material-budget variation.</b> Per-layer material scale, and the documented contrast "
    "between the LHCb Upgrade II scenarios (modules 0.8% X<sub>0</sub> with a ≤75 μm cylindrical RF "
    "shield; the Low scenario with 1.6% X<sub>0</sub> modules and a 150 μm corrugated shield) [E12]. "
    "This changes the baseline itself and is kept for a separate pre-registration, so that its effect "
    "is not mixed with the fit-term question.",
    "• <b>Independent strength axis.</b> A strength factor acting on a different part of the model "
    "from μ<sub>PU</sub> (for example separate factors for resolution and fit noise), now that the "
    "single-axis scan is in place.",
    "• <b>Fake-vertex component</b> from wrong pairings of pile-up tracks, and a <b>finer threshold "
    "scan</b> to remove the step structure in the UL proxy.",
    "• <b>Geometry programme.</b> The LHCb VELO-like geometry module (v4.0) and the FCC-ee-like "
    "ultra-low-material scenario (v5.0) remain open. The VELO TDR is expected in the first quarter of "
    "2027 [E14]; toy parameters should follow it.",
    "• <b>Retained directions.</b> All v3.1 future directions reproduced in the v3.2 post-registration "
    "(§8.2, with Update-after-v3.2 notes) stay in force; v3.3 does not test them.",
]:
    S.append(P(t, sBullet))

S.append(P("8.2 Possible Implications for LHCb (Hypotheses, Not Tested Here)", sH2))
S.append(P(
    "The following carries forward, unchanged in substance, the paragraph added to the v3.2 "
    "post-registration record description. Neither v3.2 nor v3.3 is calibrated to an LHCb operating "
    "regime, so these are open questions, not results.", sBox))
S.append(P(
    f"• <b>Upgrade I.</b> Where pile-up is comparatively low, a position-only tag might be a cheap "
    f"approximation: at the weakest v3.2 overlay the two methods degraded by nearly the same amount, "
    f"at a cost of about 3.7% in the UL proxy (as in v3.1).", sBullet))
S.append(P(
    f"• <b>Upgrade II.</b> Per-track timing might suppress the pile-up that degrades a vertex-based "
    f"fit. Testing this requires the timing-aware overlay of Section 8.1, together with a fit term "
    f"computed from measured quantities.", sBullet))
S.append(P(
    f"<b>How v3.3 bears on them.</b> Both hypotheses compare the two trimming methods at low "
    f"effective pile-up. v3.3 measures, for the first time with a measured fit term, the gap at "
    f"x = 0 ({RM}(0), P3) and how it evolves at small x (25, 50). If {RM}(0) stays close to the "
    f"truth-based 1.0374, the Upgrade I statement keeps its quantitative basis at x = 0; if it moves "
    f"towards 1, the cost of a position-only tag at x = 0 is smaller than v3.1 suggested; if it falls "
    f"below 1, the full tag would no longer give the better toy UL proxy at x = 0. The ordering at "
    f"x = 25 and 50 is read from {RM}(25) and {RM}(50) at those points. For Upgrade II, v3.3 "
    f"decides which fit term the timing-aware overlay should be built on. To become testable, each "
    f"hypothesis needs a pre-registered criterion of the kind used here, for example a bound on "
    f"{RM} − 1 at the effective pile-up of the regime in question, and an overlay calibrated to that "
    f"regime with cited sources for its pile-up.", sBody))
S.append(P(
    "LHCb Upgrade II parameters for reference [E12, E13, E14]: scenarios Baseline at "
    "1.5 × 10<super>34</super> cm<super>−2</super>s<super>−1</super> (~182 MCHF), Middle and Low at "
    "1.0 × 10<super>34</super> (~156 and ~125 MCHF); levelled pile-up 42 at 1.5 × 10<super>34</super> "
    "and 28 at 1.0 × 10<super>34</super>, about 30 in Run 5 per the 2026 status report; installation "
    "in LS4 (2034–2035), physics from 2036; Upgrade II VELO closest element 7.2 mm from the beam "
    "(5.2 mm today).", sCaption))

# ── 9. DOI chain ──
S.append(P("9. DOI Chain", sH1))
chain = [
    ("<b>v3.3 prereg</b>", PREREG_DOI, "Measured-Quantity Fit Term Under Toy Pile-Up (this document)"),
    ("v3.2 post-reg", V32_POST, f"{lp} Robustness Under Toy Pile-Up — results (NOT SUPPORTED)"),
    ("v3.2 prereg", V32_PRE, f"{lp} Robustness Under Toy Pile-Up"),
    ("v3.1 post-reg", "10.5281/zenodo.24627125", f"{lp}-Only Sensitivity &amp; C2 results"),
    ("v3.1 prereg", "10.5281/zenodo.24614000", f"{lp}-Only Sensitivity &amp; C2 prereg"),
    ("v3.0 post-reg", "10.5281/zenodo.24581149", "Δχ² Profiling results"),
    ("v3.0 prereg", "10.5281/zenodo.24554495", "Δχ² Profiling prereg"),
    ("v2.8 post-reg", "10.5281/zenodo.24437855", "Trimmed Tag Estimator results (frozen modules)"),
]
S.append(make_table(H(["Version", "DOI", "Description"]),
                    [[P(a, sTDB if a.startswith('<b>') else sTD), P(b, sTD), P(c, sTDL)]
                     for a, b, c in chain], [30*mm, 55*mm, 75*mm]))
S.append(P("Earlier versions (v2.0–v2.7) are listed in the v3.1 pre-registration DOI chain.",
           sCaption))

# ── 10. References ──
S.append(P("10. References", sH1))
for r in [
    "[E1] J. Alimena et al., arXiv:2610.38932 [hep-ph] (2026).",
    "[E3] A. L. Read, J. Phys. G 28 (2002) 2693.",
    "[E5] NumPy v1.26, numpy.org. [E6] ReportLab v5.0.1, reportlab.com. [E7] SciPy v1.14, scipy.org.",
    "[E12] LHCb Collaboration, LHCb Upgrade II Scoping Document, CERN-LHCC-2024-010, LHCB-TDR-026 "
    "(14 March 2025), doi:10.17181/CERN.2RXP.HDK0.",
    "[E13] LHCb Collaboration, Technology developments for LHCb Upgrade II, LHCb-PUB-2025-002, "
    "arXiv:2504.03088 [hep-ex] (2025).",
    "[E14] N. Harnew for the LHCb Collaboration, LHCb Upgrade II: status and physics prospects, "
    "LHCb-PROC-2026-002, arXiv:2611.35278 [hep-ex] (2026).",
    f"[I1] W. S. Paik, v3.2 post-registration, DOI: {V32_POST} (§5.2 truth-based fit term; §8.1 "
    "measured-quantity fit term — motivates this study).",
    f"[I2] W. S. Paik, v3.2 pre-registration, DOI: {V32_PRE}.",
    "[I3] W. S. Paik, v3.1 post-registration, DOI: 10.5281/zenodo.24627125.",
]:
    S.append(P(r))

S.append(Spacer(1, 5*mm))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(P(f"Frozen simulation modules unchanged since v3.0 (MD5-verified). Pre-registration: "
           f"DOI {PREREG_DOI}. Predecessor: DOI {V32_POST} (v3.2 post-registration).", sFooter))

doc.build(S)
print(f"Done. Output: {OUT_PDF}")
