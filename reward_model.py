"""response ~ (text + purpose) * reward + (1|participant) + (1|rule) + (1|group)
reward = group-level reward (mean total points per member of the group), z-scored.
Usage: python3 reward_model.py data/nosync_long.csv
Needs pandas, statsmodels."""
import sys
import numpy as np, pandas as pd
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
import statsmodels.formula.api as smf

d = pd.read_csv(sys.argv[1])
d['points'] = d.points.fillna(0)
d = d[d.response.notna()].copy()                 # only people who answered (so empty groups do not distort the z-scores)
tot = d.groupby('pid').points.sum().groupby(d.groupby('pid').group.first()).mean()     # reward per group
d['reward'] = d.group.map(tot)
d['reward_z'] = (d.reward - tot.mean()) / tot.std()
d['response'] = d.response.astype(int)
d['text'] = d.condition.isin(['core', 'over']).astype(int)
d['purpose'] = d.condition.isin(['core', 'under']).astype(int)
print(f"{d.pid.nunique()} participants in {d.group.nunique()} groups, {len(d)} answered cases")
print(f"reward per member (points): mean {tot.mean():.1f}, SD {tot.std():.1f}, range {tot.min():.1f}-{tot.max():.1f}")

vc = {'participant': '0 + C(pid)', 'rule': '0 + C(rule_id)', 'group': '0 + C(group)'}
m = BinomialBayesMixedGLM.from_formula('response ~ (text + purpose) * reward_z', vc, d)
r = m.fit_vb()
out = pd.DataFrame({'estimate': r.fe_mean, 'SD': r.fe_sd}, index=m.exog_names)
out['z'] = out.estimate / out.SD
print("\nMixed logit (variational Bayes), log-odds of 'violated'; reward in SD units:")
print(out.round(3).to_string())
print("\nRandom-effect SDs:", dict(zip(['participant', 'rule', 'group'], np.exp(r.vcp_mean).round(3))))

hard = d[d.condition.isin(['over', 'under'])]      # core/off are near-deterministic (separation), so check on the hard cases only
c = smf.logit('response ~ text * reward_z', hard).fit(disp=0, cov_type='cluster',
                                                      cov_kwds={'groups': hard.group.astype('category').cat.codes})
print("\nCheck on hard cases only: over vs under (= 'text') x reward, logit with SEs clustered by group (few groups: rough)")
print(pd.DataFrame({'estimate': c.params, 'SE': c.bse, 'z': c.tvalues, 'p': c.pvalues}).round(3).to_string())