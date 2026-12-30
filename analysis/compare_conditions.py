"""Do the text and purpose effects differ across conditions?
Usage: python3 compare_conditions.py control=data/control_long.csv nosync=data/nosync_long.csv feedback=data/feedback_long.csv,data/feedback2_long.csv
(label=file[,file...]; several files under one label are pooled. The first label is the reference condition.)
text    = 1 for core/over (letter violated); purpose = 1 for core/under (purpose violated).
Needs pandas, numpy, statsmodels."""
import sys
import numpy as np, pandas as pd
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
import statsmodels.formula.api as smf

frames, labels = [], []
for a in sys.argv[1:]:
    lab, files = a.split('=', 1); labels.append(lab)
    for i, f in enumerate(files.split(',')):
        x = pd.read_csv(f); x['arm_label'] = lab
        x['pid'] = f'{lab}{i}_' + x.pid.astype(str)          # ids restart in every file
        frames.append(x)
d = pd.concat(frames, ignore_index=True)
d = d[d.response.notna()].copy()
d['response'] = d.response.astype(int)
d['text'] = d.condition.isin(['core', 'over']).astype(int)
d['purpose'] = d.condition.isin(['core', 'under']).astype(int)
d['rule_id'] = d.rule_id.astype(str)
d['cond'] = pd.Categorical(d.arm_label, categories=labels)
print(d.groupby('cond', observed=True).agg(participants=('pid', 'nunique'), answers=('response', 'size')).to_string())
print("\n% 'violated' by case type:")
print((d.pivot_table(index='cond', columns='condition', values='response', aggfunc='mean', observed=True)
       [['core', 'off', 'over', 'under']] * 100).round(1).to_string())

# ---- 1. effects on the probability scale, bootstrap over participants ---------------------------------
def effects(x):
    return (x[x.text == 1].response.mean() - x[x.text == 0].response.mean(),
            x[x.purpose == 1].response.mean() - x[x.purpose == 0].response.mean())
rng = np.random.default_rng(1)
boot = {}
for lab in labels:
    x = d[d.arm_label == lab]
    groups = [g for _, g in x.groupby('pid')]
    res = []
    for _ in range(2000):
        s = pd.concat([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        res.append(effects(s))
    boot[lab] = np.array(res)
print("\nEffects as differences in P('violated') (95% bootstrap CI over participants):")
for lab in labels:
    t, p = effects(d[d.arm_label == lab]); ci = np.percentile(boot[lab], [2.5, 97.5], axis=0)
    print(f"  {lab:10s} text {t:+.2f} [{ci[0,0]:+.2f}, {ci[1,0]:+.2f}]   purpose {p:+.2f} [{ci[0,1]:+.2f}, {ci[1,1]:+.2f}]")
ref = labels[0]
print(f"\nDifference from {ref}:")
for lab in labels[1:]:
    n = min(len(boot[lab]), len(boot[ref])); dd = boot[lab][:n] - boot[ref][:n]; ci = np.percentile(dd, [2.5, 97.5], axis=0)
    t0 = np.array(effects(d[d.arm_label == lab])) - np.array(effects(d[d.arm_label == ref]))
    print(f"  {lab:10s} text {t0[0]:+.2f} [{ci[0,0]:+.2f}, {ci[1,0]:+.2f}]   purpose {t0[1]:+.2f} [{ci[0,1]:+.2f}, {ci[1,1]:+.2f}]")

# ---- 2. mixed logit with condition interactions --------------------------------------------------------
vc = {'participant': '0 + C(pid)', 'rule': '0 + C(rule_id)'}
m = BinomialBayesMixedGLM.from_formula('response ~ (text + purpose) * C(cond, Treatment(reference=0))', vc, d)
r = m.fit_vb()
out = pd.DataFrame({'estimate': r.fe_mean, 'SD': r.fe_sd}, index=m.exog_names); out['z'] = out.estimate / out.SD
out.index = [i.replace('C(cond, Treatment(reference=0))', 'cond') for i in out.index]
print(f"\nMixed logit (variational Bayes); reference condition = {ref}. Interaction rows test the difference from {ref}:")
print(out.round(3).to_string())

# ---- 3. hard cases only: text (over vs under) x condition, clustered by participant --------------------
hard = d[d.condition.isin(['over', 'under'])]
c = smf.logit('response ~ text * C(cond)', hard).fit(disp=0, cov_type='cluster',
              cov_kwds={'groups': hard.pid.astype('category').cat.codes})
print("\nCheck on hard cases (over vs under = 'text') x condition, logit with SEs clustered by participant:")
print(pd.DataFrame({'estimate': c.params, 'SE': c.bse, 'z': c.tvalues, 'p': c.pvalues}).round(3).to_string())
