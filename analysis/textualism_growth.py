"""Does textualism grow at different rates in the conditions?
Usage: python3 textualism_growth.py [--trial] control=data/control_long.csv nosync=data/nosync_long.csv feedback=data/feedback_long.csv,data/feedback2_long.csv
Textual answer (hard cases only): 'violated' on over-inclusive cases, 'not violated' on under-inclusive cases.
--trial: time = trial number 1-18 instead of rule block; the slope is then per 6 trials (same units as per block).
Block = which rule the person is on (1st, 2nd, 3rd; rule order is randomised, so block and rule are not confounded).
Needs pandas, numpy, statsmodels."""
import sys
import numpy as np, pandas as pd
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
import statsmodels.formula.api as smf

TRIAL = '--trial' in sys.argv
args = [a for a in sys.argv[1:] if a != '--trial']
frames, labels = [], []
for a in args:
    lab, files = a.split('=', 1); labels.append(lab)
    for i, f in enumerate(files.split(',')):
        x = pd.read_csv(f); x['arm_label'] = lab; x['pid'] = f'{lab}{i}_' + x.pid.astype(str)
        x['group'] = f'{lab}{i}_' + x.group.astype(str) if 'group' in x else x.pid; frames.append(x)
d = pd.concat(frames, ignore_index=True)
d = d[d.condition.isin(['over', 'under']) & d.response.notna()].copy()
d['textual'] = np.where(d.condition == 'over', d.response, 1 - d.response).astype(int)
d['block'] = ((d.case_number - 1) / 6) if TRIAL else ((d.case_number - 1) // 6)   # TRIAL: 0..2.83 (units of 6 trials)
d['bin'] = ((d.case_number - 1) // 3 + 1) if TRIAL else (d.block + 1)
d['rule_id'] = d.rule_id.astype(str)
d['cond'] = pd.Categorical(d.arm_label, categories=labels)
print(d.groupby('cond', observed=True).agg(participants=('pid', 'nunique'), answers=('textual', 'size')).to_string())
print("\n% textual answers on hard cases, by " + ("trial bin (1 = trials 1-3 ... 6 = trials 16-18):" if TRIAL else "rule block (1st / 2nd / 3rd):"))
print((d.pivot_table(index='cond', columns='bin', values='textual', aggfunc='mean', observed=True) * 100).round(1).to_string())
print("\nnumber of answers:"); print(d.pivot_table(index='cond', columns='bin', values='textual', aggfunc='size', observed=True).to_string())

# slope per condition (log-odds per block), participant-clustered
print("\nSlope of textualism across " + ("trials (log-odds per 6 trials" if TRIAL else "blocks (log-odds per block") + "; SEs clustered by participant), by condition:")
for lab in labels:
    x = d[d.arm_label == lab]
    m = smf.logit('textual ~ block', x).fit(disp=0, cov_type='cluster', cov_kwds={'groups': x.pid.astype('category').cat.codes})
    print(f"  {lab:10s} {m.params['block']:+.2f}  (SE {m.bse['block']:.2f}, p = {m.pvalues['block']:.3f})")

# interaction: block x condition
c = smf.logit('textual ~ block * C(cond)', d).fit(disp=0, cov_type='cluster', cov_kwds={'groups': d.pid.astype('category').cat.codes})
print(f"\nBlock x condition (logit, SEs clustered by participant; reference = {labels[0]}):")
print(pd.DataFrame({'estimate': c.params, 'SE': c.bse, 'z': c.tvalues, 'p': c.pvalues}).round(3).to_string())

# mixed model
vc = {'participant': '0 + C(pid)', 'rule': '0 + C(rule_id)'}
m = BinomialBayesMixedGLM.from_formula('textual ~ block * C(cond)', vc, d); r = m.fit_vb()
out = pd.DataFrame({'estimate': r.fe_mean, 'SD': r.fe_sd}, index=m.exog_names); out['z'] = out.estimate / out.SD
print("\nMixed logit (variational Bayes; SDs optimistic), random intercepts for participant and rule:")
print(out.round(3).to_string())
