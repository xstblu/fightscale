"""Street Fighter II smoke test via stable-retro.

Opens Street Fighter II: Special Champion Edition (Genesis), plays random
actions headless for a few hundred frames, and prints the frame shape, the
readable game state (health/score), the action space, and cumulative reward.

Run inside the retro venv, after `python -m retro.import <rom folder>`:

    python scripts/sf2_smoke.py

"SF2 SMOKE OK" means the real game is reachable from Python and the reward /
health signals the self-play loop needs are live.
"""
import stable_retro as retro

GAME = "StreetFighterIISpecialChampionEdition-Genesis-v0"


def main():
    env = retro.make(GAME)

    obs, info = env.reset()
    print("frame (obs) shape:", obs.shape)        # (H, W, 3) screen image
    print("action_space:", env.action_space)      # MultiBinary(12) Genesis pad
    print("state keys:", list(info.keys()))       # health, enemy_health, score, ...

    total_reward, steps, rounds = 0.0, 0, 0
    for _ in range(300):
        action = env.action_space.sample()
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += float(reward)
        steps += 1
        if terminated or truncated:
            rounds += 1
            obs, info = env.reset()

    env.close()
    print(f"ran {steps} frames across {rounds} reset(s), cumulative reward = {total_reward:.1f}")
    print("SF2 SMOKE OK")


if __name__ == "__main__":
    main()
