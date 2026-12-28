from otree.api import *

doc = "Consent and instructions, shown before anyone waits for a group."


class C(BaseConstants):
    NAME_IN_URL = 'intro'
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 1


class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    consent = models.BooleanField(
        widget=widgets.CheckboxInput,
        label='I have read this information, I am 18 or older, and I agree to take part.',
        blank=True,
    )


class Consent(Page):
    form_model = 'player'
    form_fields = ['consent']

    @staticmethod
    def error_message(player, values):
        if not values['consent']:
            return 'To take part, please tick the box. If you do not want to take part, close this window.'


class Intro(Page):
    @staticmethod
    def vars_for_template(player):
        return dict(coordinated=player.session.config.get('coordination', True),
                    feedback=player.session.config.get('feedback', False),
                    unanimous=player.session.config.get('payoff_rule', 'unanimous') == 'unanimous',
                    unanimity_points=player.session.config.get('unanimity_points', 3))


page_sequence = [Consent, Intro]
