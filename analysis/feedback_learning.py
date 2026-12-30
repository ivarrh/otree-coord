"""What did people do after feedback in the feedback condition?
Usage: python3 feedback_learning.py data/feedback_long.csv[,data/feedback2_long.csv]
Trial t is a 'transition' if the same person answered trial t-1 (same rule block, consecutive trials) and t-1 was a HARD case
(over/under-inclusive), because success is only informative there (core/off nearly always succeed).
prev_success = the group was unanimous on t-1 (the participant saw 'Success!'); otherwise 'did not coordinate'.
A. Raw repeat rate, and textual answers on hard cases, by previous outcome.
B. Mixed logit (current answer, all case types): (text + purpose) * prev_success + prev_response * prev_success.
C. Mixed logit on hard cases: textual answer ~ prev_textual * prev_success.
Needs pandas, numpy, statsmodels."""
import sys
import numpy as np, pandas as pd
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
import statsmodels.formula.api as smf

frames = []
for i, f in enumerate(sys.argv[1].split(',')):
    x = pd.read_csv(f); x['pid'] = f'f{i}_' + x.pid.astype(str); x['group'] = f'f{i}_' + x.group.astype(str); frames.append(x)
d = pd.concat(frames, ignore_index=True).sort_values(['pid', 'case_number']).reset_index(drop=True)
d['unanimous'] = d.unanimous.astype(str).str.lower().map({'true': 1, 'false': 0, '1.0': 1, '0.0': 0, '1': 1, '0': 0})
d['rule_id'] = d.rule_id.astype(str)
d['text'] = d.condition.isin(['core', 'over']).astype(int)
d['purpose'] = d.condition.isin(['core', 'under']).astype(int)
d['hard'] = d.condition.isin(['over', 'under'])
d['textual'] = np.where(d.condition == 'over', d.response, np.where(d.condition == 'under', 1 - d.response, np.nan))

g = d.groupby('pid')
for c in ['response', 'unanimous', 'condition', 'rule_id', 'case_number', 'textual']:
    d['prev_' + c] = g[c].shift(1)
t = d[(d.prev_case_number == d.case_number - 1) & (d.prev_rule_id == d.rule_id) & d.prev_condition.isin(['over', 'under'])
      & d.response.notna() & d.prev_response.notna() & d.prev_unanimous.notna()].copy()
t['prev_success'] = t.prev_unanimous.astype(int)
t['response'] = t.response.astype(int); t['prev_response'] = t.prev_response.astype(int)
print(f"{t.pid.nunique()} participants, {len(t)} transitions after a hard case "
      f"({int(t.prev_success.sum())} after success, {int((1 - t.prev_success).sum())} after non-coordination)")

# ---- A. descriptives ---------------------------------------------------------------------------------
t['repeat'] = (t.response == t.prev_response).astype(int)
t['prev_kind'] = np.where(t.prev_textual == 1, 'previous answer textual', 'previous answer purposive')
t['prev_out'] = np.where(t.prev_success == 1, 'success', 'no coordination')
print("\nA1. P(same response as on the previous trial), by previous outcome and previous answer (all current case types):")
print(t.pivot_table(index='prev_kind', columns='prev_out', values='repeat', aggfunc=['mean', 'size']).round(2).to_string())
h = t[t.hard & t.textual.notna()]
print("\nA2. P(textual answer on this hard case), by previous outcome and previous answer:")
print(h.pivot_table(index='prev_kind', columns='prev_out', values='textual', aggfunc=['mean', 'size']).round(2).to_string())

# ---- B. does success change the text / purpose weights, or favour repeating? ----------------------------
vc = {'participant': '0 + C(pid)', 'rule': '0 + C(rule_id)'}
m = BinomialBayesMixedGLM.from_formula('response ~ (text + purpose) * prev_success + prev_response * prev_success', vc, t)
r = m.fit_vb()
out = pd.DataFrame({'estimate': r.fe_mean, 'SD': r.fe_sd}, index=m.exog_names); out['z'] = out.estimate / out.SD
print("\nB. Mixed logit, log-odds of 'violated' on trial t:")
print(out.round(3).to_string())
print("   text:prev_success / purpose:prev_success = change in the text / purpose effect after success;")
print("   prev_response:prev_success = extra tendency to repeat the previous response after success.")

# ---- C. hard cases: does success reinforce the principle used? -------------------------------------------
if len(h) > 20:
    h = h.assign(prev_textual=h.prev_textual.astype(int), textual=h.textual.astype(int))
    c = smf.logit('textual ~ prev_textual * prev_success', h).fit(disp=0, cov_type='cluster',
            cov_kwds={'groups': h.group.astype('category').cat.codes})
    print("\nC. Hard cases only: textual answer ~ previous answer textual x previous success (SEs clustered by group):")
    print(pd.DataFrame({'estimate': c.params, 'SE': c.bse, 'z': c.tvalues, 'p': c.pvalues}).round(3).to_string())
    print("   prev_textual:prev_success > 0 means: after success, people stick with the principle that worked.")
