from os import environ

# ---- Sessions -------------------------------------------------------------------------------------
# Number of participants must be a multiple of 4 (one group = 4 people who are online together).
SESSION_CONFIGS = [
    dict(
        name='coordination',
        display_name='Coordination: groups of 4, paid for matching, no feedback',
        app_sequence=['intro', 'coordination'],
        num_demo_participants=4,
        coordination=True,
        sync_rounds=True,         # True: everyone waits for their group after each case (live feel).
                                  # False: people go at their own pace; matches are computed at the end.
        decision_timeout=60,     # seconds per case; on timeout the case counts as unanswered
        completion_code='C1I4NBNS',   # Prolific completion code shown on the last page
    ),
    dict(
        name='coordination_nosync',
        display_name='Coordination, own pace (matches computed at the end)',
        app_sequence=['intro', 'coordination'],
        num_demo_participants=4,
        coordination=True,
        sync_rounds=False,
        decision_timeout=60,
        completion_code='C1I4NBNS',
    ),
    dict(
        name='coordination_feedback',
        display_name='Coordination + agreement shown after each case (lockstep)',
        app_sequence=['intro', 'coordination'],
        num_demo_participants=4,
        coordination=True,
        feedback=True,            # after each case: how many of the other members gave the same answer
        sync_rounds=True,         # feedback needs everyone's answer, so rounds are always in lockstep
        decision_timeout=60,
        feedback_timeout=8,      # seconds before the feedback page moves on by itself
        completion_code='C1I4NBNS',
        waiting_code='C1Q671MP',   # the second Prolific completion code
        exit_after_minutes=8,
    ),
    dict(
        name='control',
        display_name='Control: same cases, flat pay, alone (no waiting)',
        app_sequence=['intro', 'coordination'],
        num_demo_participants=4,
        coordination=False,
        flat_points=2,            # points per answered case (coordination pays 0-3, mean about 2)
        decision_timeout=60,
        completion_code='C1I4NBNS',
    ),
]

SESSION_CONFIG_DEFAULTS = dict(
    real_world_currency_per_point=0.03,   # EUR per point (coordination: max 3 per case x 18 cases = 54 points)
    payoff_rule='unanimous',              # 'unanimous' or 'matches' (one point per agreeing member)
    unanimity_points=3,                   # points per case when the group is unanimous
    participation_fee=0.00,               # pay the base fee through Prolific, this is the bonus only
    doc='',
)

PARTICIPANT_FIELDS = ['yes_left', 'case_order']
SESSION_FIELDS = []

LANGUAGE_CODE = 'en'
REAL_WORLD_CURRENCY_CODE = 'EUR'
USE_POINTS = True
POINTS_CUSTOM_NAME = 'points'

ROOMS = [
    dict(name='coord', display_name='Coordination'),
    dict(name='coord_fb', display_name='Coordination + feedback'),
    dict(name='coord_own', display_name='Coordination, own pace'),
    dict(name='control', display_name='Control'),
]

ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = environ.get('OTREE_ADMIN_PASSWORD')

DEMO_PAGE_INTRO_HTML = ''
SECRET_KEY = environ.get('OTREE_SECRET_KEY', 'change-me-before-going-online')
INSTALLED_APPS = ['otree']
