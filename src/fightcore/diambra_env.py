"""
DIAMBRA Street Fighter III: 3rd Strike adapter.

Wraps DIAMBRA Arena's 2-player (multi-agent) environment into the SAME
TwoPlayerEnv interface (reset / step(a0,a1) / n_actions) that the mock FightEnv
exposes — so the entire self-play / parallel / pipeline / scaling stack runs on
real Street Fighter III with ZERO changes downstream. You only swap the factory.

!!! RUN THIS ON YOUR MAC — not in a cloud container. It needs:
      - Docker Desktop running
      - `pip install diambra-arena diambra`
      - the sfiii3n ROM placed in your ROMs folder (see docs/diambra_setup.md)
    It CANNOT run where there is no Docker / ROM. Validate the few API lines
    marked [VERIFY] against your installed diambra-arena version — the exact
    settings class / step signature can differ slightly across versions.
"""
from __future__ import annotations


class DiambraEnv:
    """Adapter: DIAMBRA sfiii3n (2 players) -> our TwoPlayerEnv interface."""

    def __init__(self, game_id: str = "sfiii3n", characters=("Ryu", "Ken"),
                 step_ratio: int = 6, frame_shape=(128, 128, 1)):
        import diambra.arena
        from diambra.arena import EnvironmentSettingsMultiAgent  # [VERIFY]

        settings = EnvironmentSettingsMultiAgent()                # [VERIFY]
        settings.characters = characters                          # [VERIFY]
        settings.step_ratio = step_ratio
        settings.frame_shape = frame_shape
        self._env = diambra.arena.make(game_id, settings)         # [VERIFY]
        # DIAMBRA discrete action set size for this game:
        # take it from the agent_0 action space. [VERIFY exact attribute path]
        self.n_actions = self._env.action_space["agent_0"].n      # [VERIFY]
        self._last = None

    def reset(self):
        obs, info = self._env.reset()                             # [VERIFY: returns (obs, info)]
        self._last = obs
        return obs

    def step(self, a0: int, a1: int):
        actions = {"agent_0": int(a0), "agent_1": int(a1)}        # [VERIFY: dict keys]
        obs, reward, terminated, truncated, info = self._env.step(actions)  # [VERIFY]
        done = bool(terminated or truncated)
        # reward from player-0's perspective:
        r0 = reward["agent_0"] if isinstance(reward, dict) else float(reward)
        self._last = obs
        # expose a .state.winner-like shim so logging code stays identical
        self.state = type("S", (), {"winner": _winner_from(info)})()
        return obs, float(r0), done, info

    def close(self):
        self._env.close()


def _winner_from(info):
    """Best-effort winner extraction; adjust to your diambra info schema. [VERIFY]"""
    try:
        # many diambra versions expose per-side health / round results in info
        return info.get("winner", None)
    except Exception:
        return None
