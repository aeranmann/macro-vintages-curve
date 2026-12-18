from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from macro_vintages_curve.vintages import load_vintages
from macro_vintages_curve.signals import extract_releases
from macro_vintages_curve.futures import load_futures
from macro_vintages_curve.rolls import build_curve_panel
from macro_vintages_curve.study import build_event_dataset, run_event_regressions, compare_cheated_vs_point_in_time, run_cost_audit

def export_all() -> None:
    out_dir = Path("results")
    out_dir.mkdir(exist_ok=True)

    # 1. Macro signals & trailing revision volatility (signals.py)
    for series in ["PAYEMS", "CPIAUCSL", "RSAFS"]:
        sig_df = extract_releases(load_vintages(series), series=series)
        sig_df.to_csv(out_dir / f"{series.lower()}_signals.csv", index=False, float_format="%.6f")

    # 2. Continuous futures returns & DV01-weighted 2s10s curve panel (rolls.py)
    panel = build_curve_panel(load_futures()).dropna()
    panel.to_csv(out_dir / "curve_panel.csv", float_format="%.6f")

    # 3. Event study datasets & Newey-West regressions (study.py)
    for series in ["PAYEMS", "CPIAUCSL", "RSAFS"]:
        events = build_event_dataset(series)
        events.to_csv(out_dir / f"{series.lower()}_events.csv", index=False, float_format="%.6f")
        
        regs = run_event_regressions(events)
        regs.to_csv(out_dir / f"{series.lower()}_regressions.csv", index=False, float_format="%.4f")

    print("Saved all signals, curve panel, events, and regressions to results/")


    Path("results").mkdir(exist_ok=True)
    panel = build_curve_panel(load_futures()).dropna()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)

    # Top: Cumulative 2s10s curve return (steepener vs flattener)
    cum_2s10s = (1 + panel["2s10s"]).cumprod() - 1
    ax1.plot(panel.index, cum_2s10s * 100, color="#1f77b4", linewidth=1.3)
    ax1.axhline(0, color="black", linestyle="--", linewidth=0.8)
    ax1.set_ylabel("Cumulative Return (%)")
    ax1.set_title("DV01-Weighted 2s10s Treasury Curve Futures (Jump-Free Continuous)")
    ax1.grid(alpha=0.3)

    # Bottom: Rolling 60-day volatility hedge ratio (vol_zn / vol_zt)
    ax2.plot(panel.index, panel["hedge_ratio"], color="#d62728", linewidth=1.2)
    ax2.set_ylabel("Hedge Ratio (vol_ZN / vol_ZT)")
    ax2.set_xlabel("Date")
    ax2.set_title("Trailing 60-Day Volatility Hedge Ratio (t-1 Shifted)")
    ax2.grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig("results/treasury_2s10s_curve.png", dpi=150)
    plt.show()

    cheated_tables = [compare_cheated_vs_point_in_time(s) for s in ["PAYEMS", "CPIAUCSL", "RSAFS"]]
    pd.concat(cheated_tables, ignore_index=True).to_csv(out_dir / "cheated_vs_pit.csv", index=False, float_format="%.4f")


    costs_df = run_cost_audit(cost_1x_bps=1.5)
    costs_df.to_csv(out_dir / "trading_costs.csv", index=False, float_format="%.4f")

    fig, ax = plt.subplots(figsize=(10, 5))
    dates = costs_df.attrs["dates"]
    ax.plot(dates, costs_df.attrs["cum_gross"] * 100, label="Gross (0x Cost)", linewidth=1.6)
    ax.plot(dates, costs_df.attrs["cum_1x"] * 100, label="Net (1x Cost: 1.5 bps)", linewidth=1.6)
    ax.plot(dates, costs_df.attrs["cum_2x"] * 100, label="Net (2x Cost: 3.0 bps)", linewidth=1.6)
    ax.axhline(0, color="black", linestyle="--", linewidth=0.8)
    ax.set_title("PAYEMS Revision Drift Strategy (ZN t+1..t+5): Gross vs. 1x & 2x Trading Costs")
    ax.set_ylabel("Cumulative Return (%)")
    ax.set_xlabel("Release Date")
    ax.legend()
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_dir / "trading_costs_pnl.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    export_all()
