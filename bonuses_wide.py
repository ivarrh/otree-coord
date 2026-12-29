"""Bonuses from an oTree all_apps_wide export, for ONE arm.
Usage: python3 bonuses_wide.py all_apps_wide-DATE.csv coordination_nosync [pounds_per_point] [session_code]
(session_code: only that session, needed when the same arm was run more than once)
Writes bonuses_<arm>.csv (Prolific ID, bonus; no header) and lists anyone who needs a look."""
import sys, re
import pandas as pd

src, arm = sys.argv[1], sys.argv[2]
rate = float(sys.argv[3]) if len(sys.argv) > 3 else 0.03
sess = sys.argv[4] if len(sys.argv) > 4 else None
d = pd.read_csv(src)
d = d[d['participant.label'].notna() & ~d['participant.label'].astype(str).str.lower().str.startswith('test')]
d = d[~d['participant.label'].astype(str).str.contains('{', regex=False)]   # e.g. a literal {{%PROLIFIC_PID%}} test visit
d = d[d['coordination.1.player.arm'] == arm]
if sess:
    d = d[d['session.code'] == sess]
d = d.copy()

pts = sorted([c for c in d.columns if re.fullmatch(r'coordination\.\d+\.player\.points', c)])
resp = [c for c in d.columns if re.fullmatch(r'coordination\.\d+\.player\.response', c)]
d['answered'] = d[resp].notna().sum(axis=1)
d['points'] = d[pts].fillna(0).sum(axis=1)
d['points_computed'] = d[pts].notna().all(axis=1)      # False: group never finished, points were never computed
d['bonus'] = (d.points * rate).round(2)

d[['participant.label', 'bonus']].to_csv(f'bonuses_{arm}{"_" + sess if sess else ""}.csv', index=False, header=False)
print(f'{len(d)} participants in {arm}; total bonus {d.bonus.sum():.2f} at {rate} per point')
bad = d[~d.points_computed | (d.answered < len(resp))]
print(f'\n{len(bad)} need a look (answered fewer than {len(resp)} cases, or group never finished so points are missing):')
print(bad[['participant.label', 'answered', 'points_computed', 'points', 'bonus']].to_string(index=False))
print('\nbonus distribution:'); print(d.bonus.describe().round(2).to_string())
