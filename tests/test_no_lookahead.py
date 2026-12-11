import pandas as pd
from macro_vintages_curve.vintages import load_vintages, get_snapshot
from macro_vintages_curve.signals import extract_releases

def test_blocks_future_revision():
    df = pd.DataFrame({
                       "date" : pd.to_datetime(["2024-03-01", "2024-03-01"]),
                       "realtime_start" : pd.to_datetime(["2024-04-05", "2024-05-03"]),
                       "realtime_end" : pd.to_datetime(["2024-05-02", "2026-12-10"]),
                       "value" : [303.0, 315.0]
                       })
    snap1 = get_snapshot(df, "2024-04-05")
    assert snap1["value"].iloc[0] == 303.0
    snap2 = get_snapshot(df, "2024-05-03")
    assert snap2["value"].iloc[0] == 315.0

def test_real_data_has_no_future_leaks():
    df = load_vintages("PAYEMS")
    snap = get_snapshot(df, "2015-06-05")
    assert len(snap) > 0
    assert (snap["realtime_start"] <= pd.Timestamp("2015-06-05")).all()

def test_rolling_std_has_no_lookahead_bias():
    df_orig = load_vintages("PAYEMS")
    events_orig = extract_releases(df_orig, "PAYEMS")
    df_tampered = df_orig.copy()
    df_tampered.loc[df_tampered["realtime_start"] >= pd.Timestamp("2024-01-01"), "value"] = 99999.0
    events_tampered = extract_releases(df_tampered, "PAYEMS")
    past_orig = events_orig[events_orig["release_date"] < pd.Timestamp("2024-01-01")]
    past_tampered = events_tampered[events_tampered["release_date"] < pd.Timestamp("2024-01-01")]
    pd.testing.assert_series_equal(past_orig["rev_vol_t"], past_tampered["rev_vol_t"])
    