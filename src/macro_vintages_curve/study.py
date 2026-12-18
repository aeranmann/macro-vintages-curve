import pandas as pd
import numpy as np
from macro_vintages_curve.futures import load_futures
from macro_vintages_curve.rolls import build_curve_panel
from macro_vintages_curve.signals import extract_releases
from macro_vintages_curve.vintages import load_vintages
import statsmodels.api as sm

def build_event_dataset(series_name: str, cheated: bool=False) -> pd.DataFrame:
    vintages = load_vintages(series_name)
    if cheated:
        vintages = vintages.sort_values("realtime_start").drop_duplicates("date", keep="last").copy()
        vintages["realtime_start"] = vintages["date"] + pd.Timedelta(days=35)
        vintages["realtime_end"] = pd.Timestamp("2026-12-10")

    sig = extract_releases(load_vintages(series_name), series=series_name).sort_values("release_date").reset_index(drop=True)
    sig["print_z"] = (sig["print_t"] - sig["print_t"].expanding(12).mean().shift(1))/ sig["print_t"].expanding(12).std().shift(1)
    sig["rev_z"] = (sig["rev_t"] - sig["rev_t"].expanding(12).mean().shift(1)) / sig["rev_t"].expanding(12).std().shift(1)
    panel = build_curve_panel(load_futures()).dropna()
    panel = panel[panel.index.dayofweek < 5].sort_index()
    fwd = pd.DataFrame(index = panel.index)
    for col in ["ZT", "ZF", "ZN", "ZB", "2s10s"]:
        for h in [1, 2 ,3 ,4 ,5]:
            fwd[f"{col}_t1_t{h}"] = panel[col].rolling(h).sum().shift(-h)
    events = pd.merge(sig, fwd, left_on="release_date", right_index=True, how="inner")
    return events.dropna().reset_index(drop=True)

def run_event_regressions(events: pd.DataFrame) -> pd.DataFrame:
    df = events.copy()
    # df["rev_vol_z"] = (df["rev_vol_t"] - df["rev_vol_t"].expanding(12).mean().shift(1)) / df["rev_vol_t"].expanding(12).std().shift(1)
    df["rev_vol_rank"] = df["rev_vol_t"].shift(1).expanding(12).rank(pct=True)
    df["print_x_revvol"] = df["print_z"] * df["rev_vol_rank"]
    df = df.dropna().reset_index(drop=True)
    # X = sm.add_constant(df[["print_z", "rev_z", "print_x_revvol"]])
    X = sm.add_constant(df[["print_z", "rev_z", "rev_vol_rank", "print_x_revvol"]])
    rows = []
    for asset in ["ZT", "ZF", "ZN", "ZB", "2s10s"]:
        for h in [1, 2, 3, 4, 5]:
            y = df[f"{asset}_t1_t{h}"]
            res = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": 3})
            rows.append({"asset": asset, "horizon": f"t+1..t+{h}", "n_obs": int(res.nobs),
                         "b_print": res.params["print_z"], "t_print": res.tvalues["print_z"],
                         "b_rev": res.params["rev_z"], "t_rev": res.tvalues["rev_z"],
                         "b_inter": res.params["print_x_revvol"], "t_inter": res.tvalues["print_x_revvol"]})
    return pd.DataFrame(rows)

def compare_cheated_vs_point_in_time(series_name: str) -> pd.DataFrame:
    pit_df = build_event_dataset(series_name)

    vintages = load_vintages(series_name)
    latest = vintages.sort_values("realtime_start").drop_duplicates("date", keep="last").set_index("date")["value"].sort_index()
    if series_name == "PAYEMS":
        cheated_print = latest.diff()
    else:
        cheated_print = latest.pct_change()

    cheat_df = pit_df.copy()
    cheat_df["print_t_cheated"] = cheat_df["obs_month"].map(cheated_print)
    cheat_df["print_z_cheated"] = (
        (cheat_df["print_t_cheated"] - cheat_df["print_t_cheated"].expanding(12).mean().shift(1))
        / cheat_df["print_t_cheated"].expanding(12).std().shift(1)
    )
    cheat_df = cheat_df.dropna().reset_index(drop=True)

    rows = []
    for asset in ["ZT", "ZF", "ZN", "ZB", "2s10s"]:
        for h in [1, 2, 3, 4, 5]:
            col = f"{asset}_t1_t{h}"
            res_pit = sm.OLS(cheat_df[col], sm.add_constant(cheat_df[["print_z"]])).fit(
                cov_type="HAC", cov_kwds={"maxlags": 5}
            )
            res_cheat = sm.OLS(cheat_df[col], sm.add_constant(cheat_df[["print_z_cheated"]])).fit(
                cov_type="HAC", cov_kwds={"maxlags": 5}
            )
            rows.append({
                "series": series_name,
                "asset": asset,
                "horizon": f"t+1..t+{h}",
                "b_print_pit": res_pit.params["print_z"],
                "t_print_pit": res_pit.tvalues["print_z"],
                "b_print_cheated": res_cheat.params["print_z_cheated"],
                "t_print_cheated": res_cheat.tvalues["print_z_cheated"],
                "t_diff_cheat_minus_pit": res_cheat.tvalues["print_z_cheated"] - res_pit.tvalues["print_z"],
            })
    return pd.DataFrame(rows)


def run_cost_audit(cost_1x_bps: float = 1.5) -> pd.DataFrame:
    """
    Tests Prediction #3 on the strongest surviving point-in-time signal:
    trading ZN over t+1..t+5 using PAYEMS prior-month revision (-sign(rev_z)).
    Compares Gross PnL vs. 1x round-trip cost (1.5 bps) and 2x cost (3.0 bps).
    """
    df = build_event_dataset("PAYEMS")
    # Signal: upward prior-month job revision (rev_z > 0) -> yields rise -> short ZN (-1)
    pos = -np.sign(df["rev_z"])
    gross = pos * df["ZN_t1_t5"]
    c1 = cost_1x_bps / 10000.0
    c2 = (2.0 * cost_1x_bps) / 10000.0
    net_1x = gross - c1
    net_2x = gross - c2

    summary = []
    for name, r in [("Gross (0x cost)", gross), ("Net (1x cost: 1.5 bps)", net_1x), ("Net (2x cost: 3.0 bps)", net_2x)]:
        cum_ret = (1.0 + r).prod() - 1.0
        mean_bps = r.mean() * 10000.0
        # Annualised Sharpe (~12 monthly NFP events per year)
        sharpe = (r.mean() / r.std()) * np.sqrt(12) if r.std() > 0 else 0.0
        win_rate = (r > 0).mean()
        summary.append({
            "regime": name,
            "n_trades": len(r),
            "mean_bps_per_trade": mean_bps,
            "cumulative_return_pct": cum_ret * 100.0,
            "annualised_sharpe": sharpe,
            "win_rate_pct": win_rate * 100.0
        })

        res_df = pd.DataFrame(summary)
        res_df.attrs["dates"] = df["release_date"]
        res_df.attrs["cum_gross"] = (1.0 + gross).cumprod() - 1.0
        res_df.attrs["cum_1x"] = (1.0 + net_1x).cumprod() - 1.0
        res_df.attrs["cum_2x"] = (1.0 + net_2x).cumprod() - 1.0
        return res_df

    

if __name__ == "__main__":
    df_events = build_event_dataset("PAYEMS")
    print(len(df_events))
    print(df_events[["release_date", "print_z", "rev_z", "rev_vol_t", "ZN_t1_t1", "2s10s_t1_t5"]].head(5))
    for series in ["PAYEMS", "CPIAUCSL", "RSAFS"]:
        print(f"\n=== {series} ===")
        print(run_event_regressions(build_event_dataset(series)).to_string(index=False, float_format=lambda x: f"{x:.4f}"))
