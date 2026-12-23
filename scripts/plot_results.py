"""Two charts for the README: ranking quality by model, and forecast against actual sales."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
INK, SOFT, GRID, BLUE, PALE = "#1f1f1f", "#6b6b6b", "#e6e6e6", "#257de0", "#9bb7d6"
SHORT = {
    "Next 90 days like the last 90": "Like the last 90 days",
    "BG/NBD and Gamma-Gamma": "BG/NBD + Gamma-Gamma",
    "Trees": "Trees",
    "Trees with the window's season": "Trees + season*",
}


def main() -> None:
    r = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))
    models = r["test"]["models"]
    names = list(models)
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4), dpi=150)
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color(GRID)
        ax.tick_params(colors=SOFT, labelsize=9)
        ax.set_axisbelow(True)
    y = range(len(names))[::-1]
    auc = [models[n]["returning"]["auc"] for n in names]
    low = [a - models[n]["returning"]["auc_ci95"][0] for a, n in zip(auc, names, strict=True)]
    high = [models[n]["returning"]["auc_ci95"][1] - a for a, n in zip(auc, names, strict=True)]
    colors = [BLUE if n == r["chosen_on_validation"] else PALE for n in names]
    left.barh(list(y), auc, xerr=[low, high], color=colors, height=0.6, ecolor=SOFT)
    left.set_yticks(list(y), [SHORT[n] for n in names])
    left.set_xlim(0.5, 0.85)
    left.xaxis.grid(True, color=GRID)
    for yy, a in zip(y, auc, strict=True):
        left.text(0.505, yy, f"{a:.3f}", va="center", color="white", fontsize=9)
    left.set_title(
        "Who buys again in 90 days (AUC, 95% interval)", loc="left", color=INK, fontsize=10
    )
    actual = models[names[0]]["spend"]["actual_total"] / 1e6
    totals = [models[n]["spend"]["forecast_total"] / 1e6 for n in names]
    right.barh(list(y), totals, color=colors, height=0.6)
    right.axvline(actual, color=INK, lw=1.5, ls="--")
    right.text(
        actual, len(names) - 0.45, f"actual £{actual:.2f}m ", color=INK, fontsize=9, ha="right"
    )
    right.set_yticks(list(y), [SHORT[n] for n in names])
    right.xaxis.grid(True, color=GRID)
    right.set_xlabel("£ million, 10 September to 8 December 2011", color=SOFT, fontsize=9)
    right.set_title("Forecast sales against actual", loc="left", color=INK, fontsize=10)
    fig.text(
        0.01, 0.01, "* season added after a first look at the test window", color=SOFT, fontsize=8
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(ROOT / "docs" / "results.png")


if __name__ == "__main__":
    main()
