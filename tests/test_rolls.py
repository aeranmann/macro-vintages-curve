import pandas as pd
from macro_vintages_curve.rolls import build_continuous_returns, build_curve_panel
from macro_vintages_curve.futures import load_futures

def test_roll_switch_has_no_gap_return():
    df = pd.DataFrame({"date" : pd.to_datetime(["2024-05-28", "2024-05-29", "2024-05-30"] * 2),
                        "symbol": ["ZNM4", "ZNM4", "ZNM4", "ZNU4", "ZNU4", "ZNU4"],
                        "root": ["ZN"] * 6,
                        "close": [110.0, 110.0, 110.0, 105.0, 105.0, 105.0],
                        "volume": [500000, 200000, 50000, 100000, 600000, 700000]
                        })
    ret = build_continuous_returns(df, "ZN")
    assert (ret.dropna() == 0).all()

def test_hedge_ratio_has_no_lookahead():
    df_orig = load_futures()
    panel_orig = build_curve_panel(df_orig)
    df_tampered = df_orig.copy()
    df_tampered.loc[df_tampered["date"] >= pd.Timestamp("2024-01-01"), "close"] *= 10
    panel_tampered = build_curve_panel(df_tampered)
    panel_tampered = panel_tampered.loc[panel_tampered.index < pd.Timestamp("2024-01-01"), :]
    panel_orig = panel_orig.loc[panel_orig.index < pd.Timestamp("2024-01-01"), :]
    pd.testing.assert_series_equal(panel_tampered["hedge_ratio"], panel_orig["hedge_ratio"])
    pd.testing.assert_series_equal(panel_tampered["2s10s"], panel_orig["2s10s"])
