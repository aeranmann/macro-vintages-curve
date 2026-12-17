import pandas as pd
from macro_vintages_curve.futures import load_futures
from macro_vintages_curve.rolls import build_curve_panel
from macro_vintages_curve.signals import extract_releases
from macro_vintages_curve.vintages import load_vintages
import statsmodels.api as sm

def build_event_dataset(series_name: str) -> pd.DataFrame:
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
    df["rev_vol_z"] = (df["rev_vol_t"] - df["rev_vol_t"].expanding(12).mean().shift(1)) / df["rev_vol_t"].expanding(12).std().shift(1)
    df["print_x_revvol"] = df["print_z"] * df["rev_vol_z"]
    df = df.dropna().reset_index(drop=True)
    X = sm.add_constant(df[["print_z", "rev_z", "print_x_revvol"]])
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




if __name__ == "__main__":
    df_events = build_event_dataset("PAYEMS")
    print(len(df_events))
    print(df_events[["release_date", "print_z", "rev_z", "rev_vol_t", "ZN_t1_t1", "2s10s_t1_t5"]].head(5))
    for series in ["PAYEMS", "CPIAUCSL", "RSAFS"]:
        print(f"\n=== {series} ===")
        print(run_event_regressions(build_event_dataset(series)).to_string(index=False, float_format=lambda x: f"{x:.4f}"))
