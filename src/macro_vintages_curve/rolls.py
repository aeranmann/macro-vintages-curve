import pandas as pd
from macro_vintages_curve.futures import load_futures

def build_continuous_returns(df: pd.DataFrame, root: str) -> pd.Series:
    sub = df[df["root"] == root].sort_values(["symbol", "date"]).copy()
    sub["ret"] = sub.groupby("symbol")["close"].pct_change()
    top_vol = sub.sort_values(["date", "volume"]).drop_duplicates(subset="date", keep="last").sort_values("date")
    top_vol["active_symbol"]=top_vol["symbol"].shift(1)
    merged = pd.merge(top_vol[["date", "active_symbol"]], sub[["date", "symbol", "ret"]], 
                      left_on=["date", "active_symbol"], right_on=["date", "symbol"],
                      how="inner")
    return merged.set_index("date")["ret"].sort_index().rename(root)

def build_curve_panel(df: pd.DataFrame) -> pd.DataFrame:
    z = ["ZT", "ZF", "ZN", "ZB"]
    build = []
    for i in z:
        build.append(build_continuous_returns(df, i))
    panel = pd.concat(build, axis=1).sort_index()
    vol_zt = panel["ZT"].rolling(window=60, min_periods=60).std().shift(1)
    vol_zn = panel["ZN"].rolling(window=60, min_periods=60).std().shift(1)
    panel["hedge_ratio"] = vol_zn / vol_zt
    panel["2s10s"] = panel["hedge_ratio"] * panel["ZT"] - panel["ZN"]
    return panel




if __name__ == "__main__":
    zn = build_continuous_returns(load_futures(), "ZN")
    print(zn.dropna().head(5))
    print(zn.abs().max())
    panel = build_curve_panel(load_futures())
    print(panel.dropna().tail(5))
