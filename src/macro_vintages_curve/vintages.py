import os
from pathlib import Path
import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
f_key = os.getenv("FRED_API_KEY")

Path("data").mkdir(exist_ok=True)
series_list = ["PAYEMS", "CPIAUCSL", "RSAFS"]

url = "https://api.stlouisfed.org/fred/series/observations"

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
    
