import pandas as pd
from macro_vintages_curve.futures import load_futures
from macro_vintages_curve.rolls import build_curve_panel
from macro_vintages_curve.signals import extract_releases
from macro_vintages_curve.vintages import load_vintages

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

if __name__ == "__main__":
    df_events = build_event_dataset("PAYEMS")
    print(len(df_events))
    print(df_events[["release_date", "print_z", "rev_z", "rev_vol_t", "ZN_t1_t1", "2s10s_t1_t5"]].head(5))

