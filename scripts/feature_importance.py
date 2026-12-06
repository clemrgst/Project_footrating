"""T11 (M4): permutation importance of the best T10 model, overall and per role.

    uv run python scripts/feature_importance.py configs/experiments/t10_hgb.yaml

Refits on train with the best_params of the last T10 line of results/experiments.csv,
measures importance on validation, writes results/feature_importance.csv and
results/feature_importance.png (top 10 overall and per role).
"""

import argparse
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from footrating.config import PROJECT_ROOT, get_seed, load_config  # noqa: E402
from footrating.evaluation.importance import TARGET, importance_table  # noqa: E402
from footrating.experiments import EXPERIMENTS  # noqa: E402
from footrating.models.tuning import make_pipeline  # noqa: E402
from footrating.split import load_frozen_split  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    args = parser.parse_args()
    config, seed = load_config(args.config), get_seed()
    features = config["numeric"] + config["categorical"]

    runs = pd.read_csv(EXPERIMENTS)
    best = json.loads(runs[runs["task"] == config["task"]].iloc[-1]["best_params"])
    data = pd.read_parquet(PROJECT_ROOT / config["data"])
    data = data.merge(load_frozen_split()[["matchId", "split"]], on="matchId", how="inner")
    train, valid = data[data["split"] == "train"], data[data["split"] == "validation"]

    model = make_pipeline(config["model"], config["numeric"], config["categorical"], seed)
    model.set_params(**best).fit(train[features], train[TARGET])
    table = importance_table(model, valid, features, config["categorical"][0], seed)

    results = PROJECT_ROOT / load_config()["paths"]["results"]
    table.to_csv(results / "feature_importance.csv", index=False)
    top = table[table["rank"] <= 10]
    scopes = list(top["scope"].unique())
    fig, axes = plt.subplots(1, len(scopes), figsize=(4 * len(scopes), 4), sharex=False)
    for ax, scope in zip(axes, scopes, strict=True):
        t = top[top["scope"] == scope].iloc[::-1]
        ax.barh(t["feature"], t["mae_increase"], xerr=t["std"], color="#4c72b0")
        ax.set_title(f"{scope} (n = {t['n_rows'].iloc[0]:,})")
        ax.set_xlabel("MAE increase when shuffled")
    fig.tight_layout()
    fig.savefig(results / "feature_importance.png", dpi=120)
    print(
        top.pivot_table(
            index="rank", columns="scope", values="feature", aggfunc="first"
        ).to_string()
    )


if __name__ == "__main__":
    main()
