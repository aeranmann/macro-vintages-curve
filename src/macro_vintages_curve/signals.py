import pandas as pd
from macro_vintages_curve.vintages import get_snapshot, load_vintages

def extract_releases(df: pd.DataFrame, series: str) -> pd.DataFrame:
    release_dates = sorted(df[df["realtime_start"] > pd.Timestamp("2010-01-01")]
                           ["realtime_start"].unique())
    rows = []
    for t in release_dates:
        snap_today = get_snapshot(df, t)
        snap_yday = get_snapshot(df, t - pd.Timedelta(days=1))
        s_today = snap_today.set_index("date")["value"].sort_index()
        s_yday = snap_yday.set_index("date")["value"].sort_index()
        m = s_today.index[-1]
        m_prev = s_today.index[-2]
        if m in s_yday.index or m_prev not in s_yday.index:
            continue
        if series == "PAYEMS":
            print_t = s_today.loc[m] - s_yday.loc[m_prev]
            rev_t = s_today.loc[m_prev] - s_yday.loc[m_prev]    # use raw differences for PAYEMS
        else:
            print_t = (s_today.loc[m] - s_yday.loc[m_prev]) / s_yday.loc[m_prev]    # use % differences
            rev_t = (s_today.loc[m_prev] - s_yday.loc[m_prev]) / s_yday.loc[m_prev] # for CPIAUCSL & RSAFS
        rows.append({"release_date": t, "series": series, "obs_month": m, "print_t": print_t,
                     "rev_t": rev_t})
    out = pd.DataFrame(rows).sort_values("release_date").reset_index(drop=True)
    out["rev_vol_t"] = out["rev_t"].rolling(window=12, min_periods=12).std()
    return out

if __name__ == "__main__":
    print(extract_releases(load_vintages("RSAFS"), "RSAFS").tail(10))
    
