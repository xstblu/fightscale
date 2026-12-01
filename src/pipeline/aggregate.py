"""
Aggregate self-play logs into match statistics and an 'opening book'.
Pandas here = local placeholder for the Spark + Delta pipeline on Databricks.
The Spark version will read the same JSONL and produce the same tables.
"""
from __future__ import annotations
import glob, json
import pandas as pd

ACTION_NAMES = {0: "STRIKE", 1: "BLOCK", 2: "THROW"}


def load_logs(log_dir: str) -> pd.DataFrame:
    rows = []
    for fp in glob.glob(f"{log_dir}/*.jsonl"):
        with open(fp) as f:
            for line in f:
                rec = json.loads(line)
                for t, (a0, a1) in enumerate(rec["turns"]):
                    rows.append({"turn": t, "p0_action": a0, "p1_action": a1,
                                 "winner": rec["winner"], "n_turns": rec["n_turns"]})
    return pd.DataFrame(rows)


def action_frequencies(df: pd.DataFrame) -> pd.DataFrame:
    s = pd.concat([df["p0_action"], df["p1_action"]])
    freq = s.value_counts(normalize=True).sort_index()
    return pd.DataFrame({"action": [ACTION_NAMES[i] for i in freq.index],
                         "frequency": freq.values})


def opening_book(df: pd.DataFrame) -> pd.DataFrame:
    """First-turn action of p0 vs eventual win rate — a toy 'opening book'."""
    first = df[df["turn"] == 0].copy()
    first["p0_win"] = (first["winner"] == 0).astype(int)
    book = first.groupby("p0_action").agg(
        games=("p0_win", "size"), win_rate=("p0_win", "mean")).reset_index()
    book["action"] = book["p0_action"].map(ACTION_NAMES)
    return book[["action", "games", "win_rate"]]


def summarize(log_dir: str):
    df = load_logs(log_dir)
    return {"n_exchanges": len(df),
            "freq": action_frequencies(df),
            "book": opening_book(df)}
