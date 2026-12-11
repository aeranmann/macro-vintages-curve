import pandas as pd
import os
from pathlib import Path
import databento as db
from dotenv import load_dotenv

load_dotenv()

if __name__ == "__main__":
    client = db.Historical()
    c = client.metadata.get_cost(dataset="GLBX.MDP3", symbols=["ZT.FUT", "ZF.FUT", "ZN.FUT", "ZB.FUT"],
                         stype_in="parent", schema="ohlcv-1d", start="2010-06-06", 
                         end="2026-12-10")
    print(c)
    data = client.timeseries.get_range(dataset="GLBX.MDP3", symbols=["ZT.FUT", "ZF.FUT", "ZN.FUT", "ZB.FUT"],
                         stype_in="parent", schema="ohlcv-1d", start="2010-06-06", 
                         end="2026-12-10")
    df = data.to_df().reset_index()
    df = df[~df["symbol"].str.contains("-")].copy()
    df["root"] = df["symbol"].str[:2]
    df.to_csv("data/treasury_futures_ohlcv1d.csv", index=False)
    print(df["root"].value_counts())
    print(df["ts_event"].min(), df["ts_event"].max())
