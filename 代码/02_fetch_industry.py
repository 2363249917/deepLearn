# -*- coding: utf-8 -*-
"""
02 通过东方财富公开行情接口获取入选个股所属行业（东财行业分类），
回填到 stock_list.csv；接口不可用时保留板块分组作为兜底。
"""
import os
import json
import time
import urllib.request
import pandas as pd

import config


def fetch_industry(code: str):
    market = "1" if code.startswith(("6", "688")) else "0"
    url = (f"https://push2.eastmoney.com/api/qt/stock/get?secid={market}.{code}"
           f"&fields=f57,f58,f127")
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            d = data.get("data") or {}
            ind = d.get("f127") or "未知"
            if ind != "未知":
                return ind
        except Exception as e:
            time.sleep(1.0 + attempt)
    return "未知"


def main():
    path = os.path.join(config.RESULT_DIR, "stock_list.csv")
    sl = pd.read_csv(path, dtype={"Scode": str})
    sl["Scode"] = sl["Scode"].str.zfill(6)
    if "Industry" not in sl.columns:
        sl["Industry"] = "未知"
    todo = sl[sl["Industry"] == "未知"]
    print(f"待获取行业个股 {len(todo)} 只")
    for i, row in todo.iterrows():
        sl.at[i, "Industry"] = fetch_industry(row["Scode"])
        time.sleep(0.4)
    sl.to_csv(path, index=False, encoding="utf-8-sig")
    print("行业分布（前 15）：")
    print(sl["Industry"].value_counts().head(15).to_string())


if __name__ == "__main__":
    main()
