"""Do groups that rely on the text of the rule earn more? And groups that rely on its purpose?
Usage: python3 group_correlations.py data/nosync_long.csv
Per group: hard-case text contrast = P(violated | over-inclusive case) - P(violated | under-inclusive case)  [the clean measure: easy cases excluded]
           easy-case accuracy = mean of P(violated | core) and 1 - P(violated | off)  [consistency on the clear cases]
           text reliance    = P(violated | letter violated) - P(violated | letter not violated)   [core+over vs off+under]
           purpose reliance = P(violated | purpose violated) - P(violated | purpose not violated) [core+under vs off+over]
Reward = mean total points per member. Spearman correlation with an exact permutation p-value (two-sided)."""
import sys, itertools
import numpy as np, pandas as pd
from scipy.stats import spearmanr

d = pd.read_csv(sys.argv[1])
d['points'] = d.points.fillna(0)
d = d[d.response.notna()].copy()
d['text'] = d.condition.isin(['core', 'over'])
d['purpose'] = d.condition.isin(['core', 'under'])

rows = []
for g, x in d.groupby('group'):
    pv = x.groupby('condition').response.mean()
    rows.append(dict(group=g, n=x.pid.nunique(),
                     reward=x.groupby('pid').points.sum().mean(),
                     hard_text=pv.get('over', np.nan) - pv.get('under', np.nan),
                     easy_acc=(pv.get('core', np.nan) + 1 - pv.get('off', np.nan)) / 2,
                     text=x[x.text].response.mean() - x[~x.text].response.mean(),
                     purpose=x[x.purpose].response.mean() - x[~x.purpose].response.mean()))
g = pd.DataFrame(rows).set_index('group')
print(g.round(2).to_string())

def perm_p(x, y, n_random=20000, seed=0):
    r0 = spearmanr(x, y)[0]; k = len(x)
    if k <= 8:
        perms = itertools.permutations(y)
    else:
        rng = np.random.default_rng(seed); perms = (rng.permutation(y) for _ in range(n_random))
    rs = np.array([spearmanr(x, np.array(p))[0] for p in perms])
    return r0, float((np.abs(rs) >= abs(r0) - 1e-12).mean())

print(f"\n{len(g)} groups. Spearman correlation with reward (exact permutation p, two-sided):")
for v in ['hard_text', 'easy_acc', 'text', 'purpose']:
    r, p = perm_p(g[v].values, g.reward.values)
    pr = np.corrcoef(g[v], g.reward)[0, 1]
    print(f"  {v:9s}: rho = {r:.2f}, permutation p = {p:.3f}   (Pearson r = {pr:.2f})")
