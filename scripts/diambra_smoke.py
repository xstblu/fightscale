"""Minimal DIAMBRA smoke test: open Street Fighter III (sfiii3n), play random
actions for a few steps, and confirm the engine + ROM + Gym interface all work.

Run (from the repo root, with Docker running and the ROM validated):

    diambra run -r "$HOME/diambra/roms" python scripts/diambra_smoke.py

The first run asks you to log in with your free diambra.ai account and then
pulls the engine image (slow on Apple Silicon — it is emulated). Later runs are
fast. "SMOKE OK" at the end means the real game is reachable from Python.
"""
import diambra.arena


def main():
    # render_mode=None -> headless, no window; good for a server/benchmark run.
    env = diambra.arena.make("sfiii3n", render_mode=None)

    obs, info = env.reset(seed=42)
    if isinstance(obs, dict):
        print("obs keys:", list(obs.keys()))
    print("action_space:", env.action_space)

    total_reward, steps, episodes = 0.0, 0, 0
    for _ in range(100):
        action = env.action_space.sample()
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += float(reward)
        steps += 1
        if terminated or truncated:
            episodes += 1
            obs, info = env.reset()

    env.close()
    print(f"ran {steps} steps across {episodes} reset(s), cumulative reward = {total_reward:.3f}")
    print("SMOKE OK")


if __name__ == "__main__":
    main()
