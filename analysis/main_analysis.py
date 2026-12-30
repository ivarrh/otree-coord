"""Main analysis: response ~ text + purpose + (1|rule) + (1|participant)   (logistic mixed model)
Usage: python3 main_analysis.py data/control_long.csv
text    = 1 if the case violates the letter of the rule   (core, over)
purpose = 1 if the case violates the purpose of the rule   (core, under)
Needs: pip install pandas statsmodels
Note: statsmodels fits mixed logits by variational Bayes (posterior mean / SD), not by Laplace ML like R's glmer.
"""
import sys
import numpy as np, pandas as pd
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
import statsmodels.formula.api as smf

d = pd.read_csv(sys.argv[1])
d = d[d.response.notna()].copy()                       # drop timed-out cases
d['response'] = d.response.astype(int)
d['text'] = d.condition.isin(['core', 'over']).astype(int)
d['purpose'] = d.condition.isin(['core', 'under']).astype(int)

print(f"{d.pid.nunique()} participants, {len(d)} answered cases, {d.rule_id.nunique()} rules")
print("\n% 'violated' by condition:")
print((d.groupby('condition').response.mean() * 100).round(1).to_string())

# Mixed logit with crossed random intercepts
vc = {'participant': '0 + C(pid)', 'rule': '0 + C(rule_id)'}
m = BinomialBayesMixedGLM.from_formula('response ~ text + purpose', vc, d)
r = m.fit_vb()
names = list(m.exog_names)
k = len(names)
out = pd.DataFrame({'estimate': r.fe_mean, 'SD': r.fe_sd}, index=names)
out['z'] = out.estimate / out.SD
out['odds_ratio'] = np.exp(out.estimate)
print("\nFixed effects (log-odds of answering 'violated'):")
print(out.round(3).to_string())
print("\nRandom-effect SDs (log scale, posterior mean):")
print(pd.Series(np.exp(r.vcp_mean), index=['participant', 'rule']).round(3).to_string())

# Robustness check: ordinary logit, standard errors clustered by participant
c = smf.logit('response ~ text + purpose', d).fit(disp=0, cov_type='cluster', cov_kwds={'groups': d.pid.astype('category').cat.codes})
print("\nCheck: logit with participant-clustered SEs")
print(pd.DataFrame({'estimate': c.params, 'SE': c.bse, 'z': c.tvalues, 'p': c.pvalues}).round(4).to_string())
