"""Environment & agent factories — the single swap point between mock and DIAMBRA."""
from fightcore.engine import FightEnv, Action, N_ACTIONS
from agents.policies import RandomAgent, FrequencyAgent

# STRIKE(0) beats THROW(2); THROW(2) beats BLOCK(1); BLOCK(1) beats STRIKE(0)
BEST_RESPONSE = {int(Action.THROW): int(Action.STRIKE),
                 int(Action.BLOCK): int(Action.THROW),
                 int(Action.STRIKE): int(Action.BLOCK)}

def make_mock_env():
    return FightEnv(max_turns=60)

def make_selfplay_agents(n_actions, seed=None):
    # both players read & adapt -> genuine self-play yomi
    return (FrequencyAgent(n_actions, BEST_RESPONSE, eps=0.25, seed=seed),
            FrequencyAgent(n_actions, BEST_RESPONSE, eps=0.25,
                           seed=None if seed is None else seed + 777))
