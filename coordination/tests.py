from otree.api import *
from . import *


class PlayerBot(Bot):
    """Coordination: everybody answers 1 except bot 4, who answers 0 in round 3 and times out in round 5.
    Control: everybody answers 1 and bot 2 times out in round 5."""

    def play_round(self):
        r = self.round_number
        if r > 1 and (r - 1) % 6 == 0:       # first case of the 2nd and 3rd rule
            yield RuleBreak
        coordinated = self.session.config.get('coordination', True)
        quiet = self.player.id_in_group == (4 if coordinated else 2)
        if r == 5 and quiet:
            yield Submission(Decision, timeout_happened=True)
        else:
            ans = 0 if (coordinated and r == 3 and self.player.id_in_group == 4) else 1
            yield Decision, dict(response=ans, rt_ms=1000 + 10 * r)
        if self.session.config.get('feedback', False):
            yield Feedback
        if r == C.NUM_ROUNDS:
            yield Submission(Final, check_html=False)

    def validate_play(self):
        p = self.player
        cfg = self.session.config
        pts = {rr.round_number: rr.points for rr in p.in_all_rounds()}
        if cfg.get('coordination', True):
            u = cfg['unanimity_points']
            # round 3: bot 4 disagrees, so nobody earns; round 5: bot 4 is silent, the other three agree
            if p.id_in_group == 4:
                assert pts[1] == u and pts[3] == 0 and pts[5] == 0, pts
            else:
                assert pts[1] == u and pts[3] == 0 and pts[5] == u, pts
        else:
            flat = cfg['flat_points']
            quiet = p.id_in_group == 2
            assert pts[1] == flat and pts[5] == (0 if quiet else flat), pts
            assert len({rr.case_id for rr in p.in_all_rounds()}) == C.NUM_ROUNDS
        assert sum(pts.values()) == self.participant.payoff, (sum(pts.values()), self.participant.payoff)
