import os
from pathlib import Path
import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
f_key = os.getenv("FRED_API_KEY")
series_list = ["PAYEMS", "CPIAUCSL", "RSAFS"]
url = "https://api.stlouisfed.org/fred/series/observations"

def load_vintages(series : str) -> pd.DataFrame:
    df = pd.read_csv(f"data/{series}_vintages.csv")
    df["date"] = pd.to_datetime(df["date"])
    df["realtime_start"] = pd.to_datetime(df["realtime_start"])
    df["realtime_end"] = pd.to_datetime(df["realtime_end"])
    return df

def get_snapshot(df : pd.DataFrame, as_of_date : str) -> pd.DataFrame:
    t = pd.Timestamp(as_of_date)
    mask = (df["realtime_start"] <= t) & (t <= df["realtime_end"])
    snap = df[mask].copy()
    assert not snap["date"].duplicated().any()
    return snap


if __name__ == "__main__":  
    Path("data").mkdir(exist_ok=True)
    for s in series_list:
        params = {"series_id" : s, "api_key" : f_key, "file_type" : "json",
               "observation_start" : "2009-01-01", "realtime_start" : "2010-01-01",
               "realtime_end" : "2026-12-10"}

        r = requests.get(url=url, params=params)
        r.raise_for_status()
        df = pd.DataFrame(r.json()["observations"])
        df = df[["date", "realtime_start", "realtime_end", "value"]]
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df.to_csv(f"data/{s}_vintages.csv", index=False)
        print(s, len(df))
