import pandas as pd
import os
from pathlib import Path
import databento as db
from dotenv import load_dotenv

load_dotenv()

def load_futures() -> pd.DataFrame:
    df = pd.read_csv("data/treasury_futures_ohlcv1d.csv")
    df = df[df["root"].isin(["ZT", "ZF", "ZN", "ZB"])].copy()
    df["date"] = pd.to_datetime(df["ts_event"]).dt.tz_localize(None).dt.normalize()
    df = df.sort_values(["root", "date", "symbol"]).reset_index(drop=True)
    return df

print(load_futures().head())
#if __name__ == "__main__":
#    client = db.Historical()
#    c = client.metadata.get_cost(dataset="GLBX.MDP3", symbols=["ZT.FUT", "ZF.FUT", "ZN.FUT", "ZB.FUT"],
#                         stype_in="parent", schema="ohlcv-1d", start="2010-06-06", 
#                         end="2026-12-10")
#    print(c)
#    data = client.timeseries.get_range(dataset="GLBX.MDP3", symbols=["ZT.FUT", "ZF.FUT", "ZN.FUT", "ZB.FUT"],
#                         stype_in="parent", schema="ohlcv-1d", start="2010-06-06", 
#                         end="2026-12-10")
#    df = data.to_df().reset_index()
#    df = df[~df["symbol"].str.contains("-")].copy()
#    df["root"] = df["symbol"].str[:2]
#    df.to_csv("data/treasury_futures_ohlcv1d.csv", index=False)
#    print(df["root"].value_counts())
#    print(df["ts_event"].min(), df["ts_event"].max())
