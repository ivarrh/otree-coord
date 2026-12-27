from otree.api import *
from . import *


class PlayerBot(Bot):
    def play_round(self):
        yield Consent, dict(consent=True)
        yield Intro
