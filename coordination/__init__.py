from otree.api import *
import csv
import random
import time
from pathlib import Path

doc = """
Live coordination pilot (replication of the PNAS 2022 coordination incentive, groups of 4).
Four participants who are online together read the same situations in the same order and judge,
for each one, whether the person violated the rule. They are paid for every other group member who
gives the same answer. No feedback is shown during the study.
"""


def load_cases():
    path = Path(__file__).resolve().parent.parent / 'cases.csv'
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


CASES = load_cases()
CASE_BY_ID = {int(c['case_id']): c for c in CASES}
RULE_IDS = sorted({int(c['rule_id']) for c in CASES})


class C(BaseConstants):
    NAME_IN_URL = 'coordination'
    PLAYERS_PER_GROUP = 4
    NUM_ROUNDS = len(CASES)          # one case per round (18 = 3 rules x 6 cases)


class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    case_order = models.LongStringField()      # filled in round 1: case ids in the order this group saw them


class Player(BasePlayer):
    case_id = models.IntegerField()
    rule_id = models.IntegerField()
    condition = models.StringField()           # core / off / over / under
    difficulty = models.StringField()          # easy (core, off) / hard (over, under)
    yes_left = models.BooleanField()           # True: YES button on the left
    coordinated = models.BooleanField()        # True: paid for matching; False: control (flat pay, alone)
    feedback = models.BooleanField()           # True: agreement shown after each case
    arm = models.StringField()                 # session type: coordination / coordination_feedback / control
    response = models.IntegerField(choices=[[1, 'Yes'], [0, 'No']], blank=True)   # 1 = violated the rule
    rt_ms = models.IntegerField(blank=True)    # ms from page load to click (browser clock)
    timed_out = models.BooleanField(initial=False)
    matches = models.IntegerField()            # how many of the other answering members gave the same answer (coordination only)
    unanimous = models.BooleanField()          # everyone who answered gave the same answer (at least 2 answered)
    points = models.IntegerField()             # points earned for this case
    n_others_answered = models.IntegerField()


# ---- Setup ------------------------------------------------------------------------------------------
def creating_session(subsession):
    session = subsession.session
    coordinated = session.config.get('coordination', True)
    if subsession.round_number == 1:
        for p in subsession.get_players():
            p.participant.yes_left = random.random() < 0.5      # fixed for the whole session
            if not coordinated:                                 # control: each person gets their own order
                p.participant.case_order = ','.join(str(i) for i in make_order())
    for p in subsession.get_players():
        p.coordinated = coordinated
        p.feedback = bool(session.config.get('feedback', False))
        p.arm = session.config['name']
        p.yes_left = p.participant.yes_left
        if not coordinated:
            order = [int(i) for i in p.participant.case_order.split(',')]
            set_case(p, order[subsession.round_number - 1])


def set_case(player, case_id):
    case = CASE_BY_ID[case_id]
    player.case_id = int(case['case_id'])
    player.rule_id = int(case['rule_id'])
    player.condition = case['condition']
    player.difficulty = case['difficulty']


def make_order():
    """Rule blocks in random order; the cases of each rule in random order. One order per group."""
    rules = RULE_IDS[:]
    random.shuffle(rules)
    order = []
    for r in rules:
        ids = [int(c['case_id']) for c in CASES if int(c['rule_id']) == r]
        random.shuffle(ids)
        order += ids
    return order


def compute_round(group):
    """Points for one case. Default rule ('unanimous'): the same number of points for every member who
    answered if everyone who answered gave the same answer (at least two answered), otherwise 0.
    A member who times out earns 0 and does not stop the others from agreeing."""
    cfg = group.session.config
    players = group.get_players()
    answers = {p.id_in_group: p.field_maybe_none('response') for p in players}   # None = no answer
    given = [a for a in answers.values() if a is not None]
    all_agree = len(given) >= 2 and len(set(given)) == 1
    for p in players:
        mine = answers[p.id_in_group]
        others = [a for pid, a in answers.items() if pid != p.id_in_group and a is not None]
        p.n_others_answered = len(others)
        p.matches = 0 if mine is None else sum(1 for a in others if a == mine)
        p.unanimous = bool(all_agree and mine is not None)
        if cfg.get('payoff_rule', 'unanimous') == 'unanimous':
            p.points = cfg.get('unanimity_points', 3) if p.unanimous else 0
        else:
            p.points = p.matches
        p.payoff = p.points


def compute_payoffs(group):
    for rnd in range(1, C.NUM_ROUNDS + 1):
        compute_round(group.in_round(rnd))


# ---- Pages ------------------------------------------------------------------------------------------
class GroupingWaitPage(WaitPage):
    group_by_arrival_time = True
    title_text = 'Please wait'
    body_text = ('We are waiting for three other participants to join you. This can take several minutes. '
                 'Please keep this tab open and in front, and do not refresh the page. The study starts by itself. '
                 'If you switch to another tab, you may be left out of your group.')
    template_name = 'coordination/GroupingWaitPage.html'

    @staticmethod
    def vars_for_template(player):
        cfg = player.session.config
        me = player.participant
        here = 0
        for q in player.subsession.get_players():
            pt = q.participant
            if (pt._gbat_is_connected and not pt._gbat_tab_hidden and not pt._gbat_grouped
                    and pt._index_in_pages == me._index_in_pages
                    and pt._last_request_timestamp >= time.time() - 70):
                here += 1
        here = max(1, min(here, C.PLAYERS_PER_GROUP))
        return dict(
            here=here,
            missing=C.PLAYERS_PER_GROUP - here,
            waiting_code=cfg.get('waiting_code', ''),
            exit_ms=int(cfg.get('exit_after_minutes', 8) * 60000),
            pid_code=me.code,
        )

    @staticmethod
    def is_displayed(player):
        return player.round_number == 1 and player.session.config.get('coordination', True)

    @staticmethod
    def after_all_players_arrive(group):
        order = make_order()
        group.case_order = ','.join(str(i) for i in order)
        for p in group.get_players():
            for rnd in range(1, C.NUM_ROUNDS + 1):
                set_case(p.in_round(rnd), order[rnd - 1])


class RuleBreak(Page):
    """Shown before the first case of the 2nd and 3rd rule."""
    timeout_seconds = 45        # moves on by itself, so nobody holds up their group for long

    @staticmethod
    def is_displayed(player):
        return player.round_number > 1 and player.rule_id != player.in_round(player.round_number - 1).rule_id

    @staticmethod
    def vars_for_template(player):
        seen = []
        for q in player.in_previous_rounds():
            if q.rule_id not in seen:
                seen.append(q.rule_id)
        return dict(done=len(seen), n_rules=len(RULE_IDS))


class Decision(Page):
    form_model = 'player'
    form_fields = ['response', 'rt_ms']

    @staticmethod
    def get_timeout_seconds(player):
        return player.session.config.get('decision_timeout', 120)

    @staticmethod
    def vars_for_template(player):
        case = CASE_BY_ID[player.case_id]
        return dict(
            rule_text=case['rule_text'],
            scenario=case['scenario'],
            yes_left=player.yes_left,
            n=player.round_number,
            total=C.NUM_ROUNDS,
        )

    @staticmethod
    def before_next_page(player, timeout_happened):
        if timeout_happened:
            player.timed_out = True
        if not player.session.config.get('coordination', True):      # control: flat pay per answered case
            answered = player.field_maybe_none('response') is not None
            player.points = player.session.config.get('flat_points', 2) if answered else 0
            player.payoff = player.points

class RoundWaitPage(WaitPage):
    title_text = 'Please wait'
    body_text = 'Waiting for the other members of your group.'
    template_name = 'coordination/RoundWaitPage.html'

    @staticmethod
    def vars_for_template(player):
        cfg = player.session.config
        return dict(
            finish_wait=(player.round_number == C.NUM_ROUNDS
                         and not cfg.get('sync_rounds', True) and not cfg.get('feedback', False)),
            code=cfg.get('completion_code', ''),
        )
    @staticmethod
    def is_displayed(player):
        if not player.session.config.get('coordination', True):
            return False
        cfg = player.session.config
        return cfg.get('sync_rounds', True) or cfg.get('feedback', False) or player.round_number == C.NUM_ROUNDS

    @staticmethod
    def after_all_players_arrive(group):
        if group.session.config.get('feedback', False):
            compute_round(group)                  # needed now: the feedback page shows it
        elif group.round_number == C.NUM_ROUNDS:
            compute_payoffs(group)


class Feedback(Page):
    @staticmethod
    def is_displayed(player):
        return player.session.config.get('feedback', False)

    @staticmethod
    def get_timeout_seconds(player):
        return player.session.config.get('feedback_timeout', 20)

    @staticmethod
    def vars_for_template(player):
        n_others = player.field_maybe_none('n_others_answered') or 0
        matches = player.field_maybe_none('matches') or 0
        given = [q.field_maybe_none('response') for q in player.group.get_players()]
        given = [a for a in given if a is not None]
        top = max(given.count(0), given.count(1)) if given else 0
        split = f'{round(100 * top / len(given))}:{round(100 * (len(given) - top) / len(given))}' if given else ''

        return dict(
            split=split,
            answered=player.field_maybe_none('response') is not None,
            matches=matches,
            unanimous=bool(player.field_maybe_none('unanimous')),
            points=player.field_maybe_none('points') or 0,
            n_others=n_others,
            pct=round(100 * matches / n_others) if n_others else 0,
            n=player.round_number,
            total=C.NUM_ROUNDS,
        )


class Final(Page):
    @staticmethod
    def is_displayed(player):
        return player.round_number == C.NUM_ROUNDS

    @staticmethod
    def vars_for_template(player):
        rounds = player.in_all_rounds()
        total_points = sum(p.field_maybe_none('points') or 0 for p in rounds)
        rate = player.session.config['real_world_currency_per_point']
        return dict(
            bonus=f'{total_points * rate:.2f}',
            rate=f'{rate:.2f}',
            total_points=total_points,
            coordinated=player.session.config.get('coordination', True),
            n_unanswered=sum(1 for p in rounds if p.field_maybe_none('response') is None),
            code=player.session.config.get('completion_code', ''),
        )


page_sequence = [GroupingWaitPage, RuleBreak, Decision, RoundWaitPage, Feedback, Final]
