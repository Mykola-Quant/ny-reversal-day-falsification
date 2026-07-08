"""
NY Reversal Day (Range/Manipulation/Expansion) — classification and
statistical testing.

Reuses 1h OHLCV already collected in seven-hour-profile-falsification
(no new data collection). Resamples into 4-hour blocks anchored per
PREREGISTRATION.md section 3, classifies Range/Manipulation candles per
section 4, and tests the predicted Expansion direction per section 5 —
block-level, non-circular (Manipulation candle is fully closed before
Expansion begins, so there is no lookahead).

Requires PARENT_DATA_DIR below to point at your local
seven-hour-profile-falsification/data directory.

Run:
    python scripts/run_reversal_day_analysis.py
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytz

PARENT_DATA_DIR = Path.home() / "dev" / "seven-hour-profile-falsification" / "data"
RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(exist_ok=True)

NY_TZ = pytz.timezone("America/New_York")

INSTRUMENTS = ["BTC", "SOL", "XAU", "XAG"]

SCENARIOS = {
    1: {"range_hour": 5, "manip_hour": 9, "expansion_hour": 13},
    2: {"range_hour": 1, "manip_hour": 5, "expansion_hour": 9},
}

THRESHOLD_BUNDLES = {
    "Strict": {"T_consolidation": 0.4, "T_sweep": 0.3},
    "Medium": {"T_consolidation": 0.5, "T_sweep": 0.2},
    "Loose":  {"T_consolidation": 0.6, "T_sweep": 0.1},
}

ATR_LOOKBACK_BLOCKS = 14
STOP_LOSS_ATR_MULT = 1.5
N_BOOTSTRAP = 10_000
N_PERMUTATIONS = 2_000

COST_MODEL = {
    "BTC": {"fee_pct": 0.0004, "slippage_pct": 0.00025},
    "SOL": {"fee_pct": 0.0004, "slippage_pct": 0.00025},
    "XAU": {"spread_pips": 3.0, "slippage_pips": 1.0, "pip_size": 0.01},
    "XAG": {"spread_pips": 3.0, "slippage_pips": 1.0, "pip_size": 0.01},
}


def round_trip_cost_pct(instrument, price):
    cm = COST_MODEL[instrument]
    if "fee_pct" in cm:
        return 2 * (cm["fee_pct"] + cm["slippage_pct"])
    cost_price = 2 * (cm["spread_pips"] + cm["slippage_pips"]) * cm["pip_size"]
    return cost_price / price


def load_1h(instrument):
    df = pd.read_parquet(PARENT_DATA_DIR / f"{instrument}_1h.parquet")
    df = df.sort_values("datetime").reset_index(drop=True)
    keep = ["datetime", "open", "high", "low", "close"]
    return df[[c for c in keep if c in df.columns]].dropna()


def assign_4h_slot(dt_utc, target_hour):
    local = dt_utc.tz_convert(NY_TZ)
    h = local.hour + local.minute / 60.0
    if target_hour <= h < target_hour + 4:
        start_local = local.replace(hour=target_hour, minute=0, second=0, microsecond=0)
        return start_local.tz_convert("UTC")
    return None


def build_4h_blocks(df_1h, target_hour):
    tagged = df_1h.copy()
    tagged["block_start"] = tagged["datetime"].apply(lambda x: assign_4h_slot(x, target_hour))
    tagged = tagged.dropna(subset=["block_start"])

    blocks = (
        tagged.groupby("block_start")
        .agg(open=("open", "first"), high=("high", "max"),
             low=("low", "min"), close=("close", "last"),
             n_bars=("close", "count"))
        .reset_index()
    )
    blocks = blocks[blocks["n_bars"] >= 3].copy()
    blocks["range_pct"] = (blocks["high"] - blocks["low"]) / blocks["open"]
    blocks = blocks.sort_values("block_start").reset_index(drop=True)
    blocks["atr_pct_trailing"] = (
        blocks["range_pct"].shift(1).rolling(ATR_LOOKBACK_BLOCKS, min_periods=ATR_LOOKBACK_BLOCKS).mean()
    )
    return blocks


def pivot_scenario_days(df_1h, scenario):
    range_blocks = build_4h_blocks(df_1h, scenario["range_hour"]).set_index("block_start")
    manip_blocks = build_4h_blocks(df_1h, scenario["manip_hour"]).set_index("block_start")
    expansion_blocks = build_4h_blocks(df_1h, scenario["expansion_hour"]).set_index("block_start")

    manip_offset = pd.Timedelta(hours=(scenario["manip_hour"] - scenario["range_hour"]) % 24)
    expansion_offset = pd.Timedelta(hours=(scenario["expansion_hour"] - scenario["range_hour"]) % 24)

    rows = []
    for r_start, r in range_blocks.iterrows():
        m_start = r_start + manip_offset
        e_start = r_start + expansion_offset
        if m_start not in manip_blocks.index or e_start not in expansion_blocks.index:
            continue
        m = manip_blocks.loc[m_start]
        e = expansion_blocks.loc[e_start]
        rows.append({
            "day_anchor": r_start,
            "range_high": r["high"], "range_low": r["low"], "range_open": r["open"],
            "range_atr": r["atr_pct_trailing"],
            "manip_high": m["high"], "manip_low": m["low"], "manip_close": m["close"],
            "manip_atr": m["atr_pct_trailing"],
            "expansion_open": e["open"], "expansion_close": e["close"], "expansion_atr": e["atr_pct_trailing"],
        })
    return pd.DataFrame(rows)


def classify_and_collect(days, thr):
    T_cons, T_sweep = thr["T_consolidation"], thr["T_sweep"]
    instances = []

    for _, d in days.iterrows():
        if pd.isna(d["range_atr"]) or pd.isna(d["manip_atr"]) or d["range_atr"] == 0:
            continue

        range_range_pct = (d["range_high"] - d["range_low"]) / d["range_open"]
        is_range = range_range_pct < T_cons * d["range_atr"]
        if not is_range:
            continue

        up_sweep = d["manip_high"] > d["range_high"] * (1 + T_sweep * d["manip_atr"])
        down_sweep = d["manip_low"] < d["range_low"] * (1 - T_sweep * d["manip_atr"])

        if up_sweep and d["manip_close"] < d["range_high"]:
            sweep_dir = 1
        elif down_sweep and d["manip_close"] > d["range_low"]:
            sweep_dir = -1
        else:
            continue

        predicted_dir = -sweep_dir
        instances.append({
            "day_anchor": d["day_anchor"],
            "predicted_dir": predicted_dir,
            "expansion_open": d["expansion_open"],
            "expansion_close": d["expansion_close"],
        })

    return instances


def test_scenario(instances, instrument):
    if len(instances) == 0:
        return None

    df = pd.DataFrame(instances)
    cost = df.apply(lambda r: round_trip_cost_pct(instrument, r["expansion_open"]), axis=1)
    df["raw_return"] = df["predicted_dir"] * (df["expansion_close"] - df["expansion_open"]) / df["expansion_open"]
    df["net_return"] = df["raw_return"] - cost

    observed_mean = df["net_return"].mean()

    rng = np.random.default_rng(42)
    raw_moves = (df["expansion_close"] - df["expansion_open"]) / df["expansion_open"]
    null_means = []
    for _ in range(N_PERMUTATIONS):
        random_dirs = rng.choice([-1, 1], size=len(df))
        null_ret = random_dirs * raw_moves - cost.values
        null_means.append(null_ret.mean())
    null_means = np.array(null_means)
    p_value = float((null_means >= observed_mean).mean())

    boot_rng = np.random.default_rng(123)
    arr = df["net_return"].values
    boot_means = np.array([boot_rng.choice(arr, size=len(arr), replace=True).mean() for _ in range(N_BOOTSTRAP)])

    return {
        "n": len(df),
        "mean_return": float(observed_mean),
        "ci_low": float(np.percentile(boot_means, 2.5)),
        "ci_high": float(np.percentile(boot_means, 97.5)),
        "p_value": p_value,
    }


def main():
    if not PARENT_DATA_DIR.exists():
        raise SystemExit(
            f"Could not find {PARENT_DATA_DIR}. Edit PARENT_DATA_DIR at the "
            f"top of this script to point at your local "
            f"seven-hour-profile-falsification/data directory."
        )

    all_results = []
    no_match_counts = []

    for instrument in INSTRUMENTS:
        print(f"\n=== {instrument} ===")
        df_1h = load_1h(instrument)

        for scenario_id, scenario in SCENARIOS.items():
            days = pivot_scenario_days(df_1h, scenario)
            print(f"  Scenario {scenario_id}: {len(days)} matched range/manip/expansion triples")

            for bundle_name, thr in THRESHOLD_BUNDLES.items():
                instances = classify_and_collect(days, thr)
                no_match = len(days) - len(instances)
                no_match_counts.append({
                    "instrument": instrument, "scenario": scenario_id, "bundle": bundle_name,
                    "total_days": len(days), "no_match_days": no_match,
                })

                res = test_scenario(instances, instrument)
                if res:
                    res.update({"instrument": instrument, "scenario": scenario_id, "bundle": bundle_name})
                    all_results.append(res)
                    print(f"    Scenario {scenario_id} ({bundle_name}): n={res['n']} "
                          f"mean={res['mean_return']:.5f} p={res['p_value']}")
                else:
                    print(f"    Scenario {scenario_id} ({bundle_name}): no instances classified")

    results_df = pd.DataFrame(all_results)
    results_df.to_csv(RESULTS_DIR / "reversal_day_results.csv", index=False)
    print(f"\nResults written to {RESULTS_DIR / 'reversal_day_results.csv'}")

    nomatch_df = pd.DataFrame(no_match_counts)
    nomatch_df.to_csv(RESULTS_DIR / "no_match_counts.csv", index=False)

    n_cells = len(INSTRUMENTS) * len(SCENARIOS) * len(THRESHOLD_BUNDLES)
    with open(RESULTS_DIR / "run_metadata.json", "w") as f:
        json.dump({
            "n_cells_designed": n_cells,
            "n_cells_with_data": len(results_df),
            "bonferroni_alpha": 0.10 / n_cells,
            "note": "Decision rule per PREREGISTRATION.md section 8 -- a scenario "
                    "survives only if p < bonferroni_alpha on >=2/3 bundles AND "
                    ">=2/4 instruments with consistent effect sign.",
        }, f, indent=2)


if __name__ == "__main__":
    main()
