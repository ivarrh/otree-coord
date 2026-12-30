"""Proportion of textual answers over the study, by condition.
Usage: python3 plot_textualism.py control=data/control_long.csv nosync=data/nosync_long.csv feedback=data/feedback_long.csv,data/feedback2_long.csv [--bin 3] [--out textualism_by_trial.png]
Hard cases only: textual = 'violated' on over-inclusive cases, 'not violated' on under-inclusive cases.
Dots   = share of textual answers in each bin of trials (default 3 trials per bin).
Line   = logistic trend over trials 1-18; band = its 95% CI (standard errors clustered by participant).
Needs pandas, numpy, matplotlib, statsmodels."""
import sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import statsmodels.formula.api as smf

args = sys.argv[1:]
BIN = int(args[args.index('--bin') + 1]) if '--bin' in args else 3
OUT = args[args.index('--out') + 1] if '--out' in args else 'textualism_by_trial.png'
skip = {i for k, a in enumerate(args) if a in ('--bin', '--out') for i in (k, k + 1)}
specs = [a for k, a in enumerate(args) if k not in skip]

frames, labels = [], []
for a in specs:
    lab, files = a.split('=', 1); labels.append(lab)
    for i, f in enumerate(files.split(',')):
        x = pd.read_csv(f); x['cond'] = lab; x['pid'] = f'{lab}{i}_' + x.pid.astype(str); frames.append(x)
d = pd.concat(frames, ignore_index=True)
d = d[d.condition.isin(['over', 'under']) & d.response.notna()].copy()
d['textual'] = np.where(d.condition == 'over', d.response, 1 - d.response).astype(int)
d['trial'] = d.case_number.astype(float)
d['bin'] = (d.case_number - 1) // BIN
nb = int(d.bin.max()) + 1
xpos = np.array([(b * BIN + (BIN + 1) / 2) for b in range(nb)])           # centre of each bin, in trial numbers

# palette: categorical slots 1-3 (validated for all pairs, light surface), text tokens
SERIES = ['#257de0', '#f47230', '#00b894']
INK, INK2, GRID, SURF = '#191919', '#666666', '#e6e6e6', '#ffffff'
expit = lambda z: 1 / (1 + np.exp(-z))
grid = np.linspace(1, 18, 120)

fig, ax = plt.subplots(figsize=(8, 4.8), dpi=200)
fig.patch.set_facecolor(SURF); ax.set_facecolor(SURF)
offs = np.linspace(-0.12, 0.12, len(labels)) * BIN                          # small offsets so dots do not hide each other
ends = []
for j, lab in enumerate(labels):
    x = d[d.cond == lab]; col = SERIES[j]
    m = smf.logit('textual ~ trial', x).fit(disp=0, cov_type='cluster',
                                             cov_kwds={'groups': x.pid.astype('category').cat.codes})
    X = np.column_stack([np.ones_like(grid), grid]); eta = X @ m.params.values
    se = np.sqrt(np.einsum('ij,jk,ik->i', X, m.cov_params().values, X))
    ax.fill_between(grid, expit(eta - 1.96 * se) * 100, expit(eta + 1.96 * se) * 100, color=col, alpha=0.12, linewidth=0, zorder=1)
    ax.plot(grid, expit(eta) * 100, color=col, linewidth=2, solid_capstyle='round', zorder=3)
    b = x.groupby('bin').textual.mean()
    ax.plot(xpos[b.index.values] + offs[j], b.values * 100, 'o', ms=8, mfc=col, mec=SURF, mew=2, zorder=4)
    ends.append((lab, expit(eta[-1]) * 100, col, x.pid.nunique()))
ax.axhline(50, color=INK2, linewidth=1.5, linestyle=(0, (6, 4)), zorder=2)
ax.text(0.55, 51.2, '50%: evenly split', color=INK2, fontsize=9, va='bottom', ha='left',
        bbox=dict(facecolor=SURF, edgecolor='none', pad=1.5), zorder=5)
ax.set_ylim(25, 100); ax.set_xlim(0.4, 18.6)
ax.set_xticks(range(1, 19, 1) if BIN == 1 else xpos)
ax.set_xticklabels([str(i) for i in range(1, 19)] if BIN == 1 else [f'{b*BIN+1}–{min((b+1)*BIN, 18)}' for b in range(nb)], color=INK2, fontsize=9)
ax.set_yticks(range(30, 101, 10)); ax.set_yticklabels([f'{v}%' for v in range(30, 101, 10)], color=INK2, fontsize=9)
ax.grid(axis='y', color=GRID, linewidth=1); ax.set_axisbelow(True)
for s in ('top', 'right', 'left'): ax.spines[s].set_visible(False)
ax.spines['bottom'].set_color(GRID); ax.tick_params(length=0)
ax.set_xlabel('Trial', color=INK2, fontsize=10)
ax.set_title('Share of textual answers on hard cases, by trial', loc='left', color=INK, fontsize=13, fontweight='bold', pad=26)
ax.text(0, 1.04, f'Over- and under-inclusive cases only. Dots: {BIN}-trial bins. Line and band: logistic trend, 95% CI (clustered by participant).',
        transform=ax.transAxes, color=INK2, fontsize=9, va='bottom')
# direct end labels at the end of each trend line; nudge apart with leader lines when they would collide
ends.sort(key=lambda e: e[1]); ys = [e[1] for e in ends]
for i in range(1, len(ys)):
    if ys[i] - ys[i - 1] < 7: ys[i] = ys[i - 1] + 7
for (lab, y, col, n), yl in zip(ends, ys):
    ax.plot([18.7, 18.95], [y, yl], color=col, linewidth=1, zorder=2, clip_on=False)
    ax.plot([19.15], [yl], 's', ms=7, color=col, clip_on=False)
    ax.text(19.6, yl, f'{lab} (n = {n})', color=INK, fontsize=9.5, va='center', clip_on=False)
fig.tight_layout(); fig.subplots_adjust(right=0.78)
fig.savefig(OUT, facecolor=SURF)
print('saved', OUT)
