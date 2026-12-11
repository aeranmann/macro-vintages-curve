import pandas as pd
from macro_vintages_curve.vintages import load_vintages, get_snapshot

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
