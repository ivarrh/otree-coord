# Coordination pilot in oTree (groups of 4, verdicts, no feedback)

**Two session types.** `coordination`: four people who are online at the same time read the same 18 situations (3 rules x 6 cases) in the same order and say whether the person **violated the rule** (Yes/No). 

Each earns one point per other group member who gave the same answer to the same case (0 to 3 per case, 54 maximum). In `coordination` nothing is shown during the study; the total appears at the end.

`coordination_feedback`: the same, but after each case people see how many of the other members agreed with them (and the points earned). Rounds are always in lockstep.

`control`: same cases and instructions page, but each person works alone (no waiting, own random order) and earns a flat 2 points per answered case. Use it for the comparison with coordination.

Every session starts with a consent page (`intro/Consent.html`): fill in the contact email, the ethics approval number and the duration before running anyone.

## What is in it
- `cases.csv`: the 18 cases. Edit it to change rules or situations (columns: case_id, rule_id, rule_text, condition, difficulty, scenario). Currently the English mouse-tracking scenes: cars in the park, shoes in the house, shooting deer. Per rule: 2 easy (core, off) and 4 hard (2 over, 2 under).
- `intro/`: consent and instructions (read before waiting). `DEPLOY.md`: putting it on a server.
- `coordination/__init__.py`: the logic. `coordination/*.html`: the pages. `settings.py`: sessions and payment.
- Groups form by arrival time (plain waiting room, no bots, no timeout). Rule blocks come in random order and the cases within a rule in random order, once per group. The Yes button side (left or right) is random per person and fixed for the session.

## Run it on your computer
```
python3 -m venv .venv && source .venv/bin/activate
pip install "otree==5.11.8"
otree devserver
```
Open http://localhost:8000, go to Demo, open the "Coordination pilot" link, then open the four participant links in four different browser windows (use private windows).

Check the logic without a browser: `otree test coordination 4` and `otree test coordination_feedback 4` and `otree test control 4` (bots; they also check the points).

## Put it on the VPS and Prolific
1. Copy this folder to the server, `pip install -r requirements.txt`, and set `OTREE_ADMIN_PASSWORD` and `OTREE_SECRET_KEY`. Run `otree prodserver 8000` behind your usual web server.
2. In `settings.py`, set `completion_code` and the bonus per point (`real_world_currency_per_point`, default EUR 0.03).
3. Admin > Rooms > "Prolific link": create the session with a multiple of 4 participants and give Prolific the room URL with `?participant_label={{%PROLIFIC_PID%}}`.
4. Data: Admin > Data > coordination (one row per participant and case). Columns: arm, coordinated, feedback, case_id, rule_id, condition, difficulty, yes_left, response (1 = violated), rt_ms, timed_out, matches, n_others_answered, points, payoff, group.case_order.

## Things to know
- **Waiting and dropouts.** With the default session (`sync_rounds=True`) everyone waits for their group after each case, so one person who leaves stalls three others. `coordination_nosync` lets people go at their own pace and computes points at the end; only the last wait page can stall. Run the first sessions with a scheduled time slot or a small bonus for waiting.
- **Timeout.** Each case times out after 120 s (`decision_timeout`) and then counts as unanswered. It cannot detect someone who closes the browser.
- **Pay.** Points are computed after the last case, not during the study.
- **Not checked against the paper.** The payoff rule (points per matching group member) and the question wording ("Did this person violate the rule?") follow your description and the earlier rule-template study, not the 2022 PNAS materials.
- Tested here with bots on oTree 5.11.8 (python 3.13): groups form, orders are shared within a group, points are right, a timed-out player is handled, and both session types run. Not tested with real browsers or on your server.
