"""Exploratory: are rewards bigger in more textualist groups?
Usage: python3 group_reward_analysis.py data/nosync_long.csv
Textual answer on a hard case: over-inclusive case -> 'violated' (1), under-inclusive case -> 'not violated' (0).
Group textualism T_g = mean textual answer of its members over the hard cases. Reward R_g = mean points per member.
A. group level: Spearman(T_g, R_g) and OLS (few groups!).
B. case level, leave-one-case-out (avoids circularity): P(group unanimous on hard case c) ~ T_g computed on the OTHER hard cases.
C. your direction: P(textual answer on case c) ~ group reward on the OTHER cases (reverse-causality caveat).
Needs pandas, scipy, statsmodels."""
import sys
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
import statsmodels.api as sm
from scipy.stats import spearmanr

d = pd.read_csv(sys.argv[1])
d['points'] = d.points.fillna(0)
d['key'] = d.group.astype(str)

# ---- per group x case: unanimous? ------------------------------------------------------------------
def unanimous(s):
    s = s.dropna()
    return int(len(s) >= 2 and s.nunique() == 1)
gc = d.groupby(['key', 'case_number']).agg(unan=('response', unanimous), condition=('condition', 'first'),
                                           pts=('points', 'mean')).reset_index()

# ---- textual answers on hard cases -----------------------------------------------------------------
h = d[d.condition.isin(['over', 'under']) & d.response.notna()].copy()
h['textual'] = np.where(h.condition == 'over', h.response, 1 - h.response)

# A. group level
g = h.groupby('key').textual.mean().rename('T').to_frame().join(d.groupby('key').points.sum().div(d.groupby('key').pid.nunique()).rename('R'))
print(f"{len(g)} groups")
print(g.round(2).to_string())
rho, p = spearmanr(g['T'], g['R'])
print(f"\nA. group level: Spearman rho(T, R) = {rho:.2f}, p = {p:.3f}  (n = {len(g)} groups: very low power)")
ols = smf.ols('R ~ T', g).fit()
print(f"   OLS: points per member rise {ols.params['T']:.1f} per 1.0 of textualism (SE {ols.bse['T']:.1f})")

# B. case level, leave-one-case-out textualism
rows = []
for (k, c), r in gc[gc.condition.isin(['over', 'under'])].groupby(['key', 'case_number']):
    other = h[(h.key == k) & (h.case_number != c)]
    rows.append(dict(key=k, case_number=c, condition=r.condition.iloc[0], unan=r.unan.iloc[0], T_loo=other.textual.mean()))
b = pd.DataFrame(rows).dropna()
m = smf.gee('unan ~ T_loo + C(condition)', 'key', data=b, family=sm.families.Binomial(),
            cov_struct=sm.cov_struct.Exchangeable()).fit()
print(f"\nB. P(unanimous on a hard case) ~ group textualism on the other hard cases   ({len(b)} group-cases, GEE clustered by group)")
print(pd.DataFrame({'estimate': m.params, 'SE': m.bse, 'z': m.tvalues, 'p': m.pvalues}).round(3).to_string())

# C. reward predicts textual answers (leave-one-case-out reward)
tot = gc.groupby('key').pts.sum(); n = gc.groupby('key').size()
h = h.merge(gc[['key', 'case_number', 'pts']], on=['key', 'case_number'])
h['R_loo'] = h.apply(lambda r: (tot[r.key] - r.pts) / (n[r.key] - 1), axis=1)
m2 = smf.gee('textual ~ R_loo + C(condition)', 'key', data=h, family=sm.families.Binomial(),
             cov_struct=sm.cov_struct.Exchangeable()).fit()
print(f"\nC. P(textual answer) ~ group reward on the other cases   ({len(h)} answers, GEE clustered by group)")
print(pd.DataFrame({'estimate': m2.params, 'SE': m2.bse, 'z': m2.tvalues, 'p': m2.pvalues}).round(3).to_string())
