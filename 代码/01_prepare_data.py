# -*- coding: utf-8 -*-
"""
01 数据准备：读取股吧帖子统计与个股日回报率数据，清洗合并，筛选表现较好的 200 只个股。

输出：
  结果/cache/panel_raw.csv        全部可匹配个股的日度面板（未筛选）
  结果/cache/stock_universe.csv   候选个股及绩效、活跃度统计
  结果/processed_panel.csv        入选 200 只个股的建模面板
  结果/stock_list.csv             入选个股清单（代码、简称、板块、统计指标）
"""
import os
import glob
import numpy as np
import pandas as pd

import config

FORUM_COLS = ["Scode", "Coname", "Date", "Tpostnum", "Pospostnum",
              "Negpostnum", "Neupostnum", "Readnum", "Commentnum"]
RET_COLS = ["Scode", "Coname", "Trddt", "Dopnprc", "Dclsprc", "Dclsprcp",
            "Dret", "Adret", "Adclsprc", "Dtrdvol", "Dtrdamt",
            "Dmktcap", "Dtnor"]


def load_forum() -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(config.FORUM_DIR, "*.xlsx")))
    frames = []
    for f in files:
        df = pd.read_excel(f, dtype=str)
        # 首行为中文表头说明行，剔除
        df = df[df["Scode"] != "股票代码"].copy()
        frames.append(df[FORUM_COLS])
    raw = pd.concat(frames, ignore_index=True)
    num_cols = ["Tpostnum", "Pospostnum", "Negpostnum", "Neupostnum",
                "Readnum", "Commentnum"]
    for c in num_cols:
        raw[c] = pd.to_numeric(raw[c], errors="coerce").fillna(0)
    raw["Date"] = pd.to_datetime(raw["Date"], errors="coerce")
    raw = raw.dropna(subset=["Date"])
    raw["Scode"] = raw["Scode"].astype(str).str.zfill(6)
    # 同一股票同一自然日可能重复记录，聚合求和
    agg = (raw.groupby(["Scode", "Date"], as_index=False)
              .agg(Coname=("Coname", "first"),
                   Tpostnum=("Tpostnum", "sum"),
                   Pospostnum=("Pospostnum", "sum"),
                   Negpostnum=("Negpostnum", "sum"),
                   Neupostnum=("Neupostnum", "sum"),
                   Readnum=("Readnum", "sum"),
                   Commentnum=("Commentnum", "sum")))
    return agg


def load_returns() -> pd.DataFrame:
    frames = []
    for year in config.RET_YEARS:
        ydir = os.path.join(config.DATA_DIR, f"CNSP_个股日回报率_{year}")
        for f in sorted(glob.glob(os.path.join(ydir, "*.xlsx"))):
            df = pd.read_excel(f, dtype=str)
            df = df[df["Scode"] != "股票代码"].copy()
            frames.append(df[RET_COLS])
    raw = pd.concat(frames, ignore_index=True)
    num_cols = ["Dopnprc", "Dclsprc", "Dclsprcp", "Dret", "Adret",
                "Adclsprc", "Dtrdvol", "Dtrdamt", "Dmktcap", "Dtnor"]
    for c in num_cols:
        raw[c] = pd.to_numeric(raw[c], errors="coerce")
    raw["Trddt"] = pd.to_datetime(raw["Trddt"], errors="coerce")
    raw = raw.dropna(subset=["Trddt", "Dclsprc"])
    raw["Scode"] = raw["Scode"].astype(str).str.zfill(6)
    raw = raw.sort_values(["Scode", "Trddt"]).reset_index(drop=True)
    return raw


def board_of(code: str) -> str:
    if code.startswith("688"):
        return "科创板"
    if code.startswith(("300", "301")):
        return "创业板"
    if code.startswith("60"):
        return "沪市主板"
    if code.startswith(("002", "003")):
        return "深市主板(原中小板)"
    if code.startswith(("000", "001")):
        return "深市主板"
    if code.startswith(("8", "4", "920")):
        return "北交所"
    return "其他"


def stock_stats(g: pd.DataFrame) -> pd.Series:
    g = g.sort_values("Trddt")
    close = g["Dclsprc"].values
    ret = g["Dret"].values / 100.0
    cum_ret = close[-1] / close[0] - 1 if close[0] > 0 else np.nan
    mean_ret = np.nanmean(ret)
    std_ret = np.nanstd(ret, ddof=1) if len(ret) > 1 else np.nan
    sharpe = mean_ret / std_ret * np.sqrt(252) if std_ret and std_ret > 0 else np.nan
    # 最大回撤
    cummax = np.maximum.accumulate(close)
    mdd = np.min(close / cummax - 1)
    return pd.Series({
        "n_days": len(g),
        "first_date": g["Trddt"].iloc[0],
        "last_date": g["Trddt"].iloc[-1],
        "cum_return": cum_ret,
        "mean_daily_ret": mean_ret,
        "sharpe": sharpe,
        "max_drawdown": mdd,
        "mean_posts": g["Tpostnum"].mean(),
        "mean_reads": g["Readnum"].mean(),
        "mean_comments": g["Commentnum"].mean(),
    })


def main():
    print("[1/4] 读取股吧帖子数据 ...")
    forum = load_forum()
    print(f"      股吧记录 {len(forum)} 条，覆盖个股 {forum['Scode'].nunique()} 只")

    print("[2/4] 读取个股日回报率数据 ...")
    ret = load_returns()
    print(f"      行情记录 {len(ret)} 条，覆盖个股 {ret['Scode'].nunique()} 只")

    # 按交易日匹配（股吧自然日数据并入对应交易日）
    merged = ret.merge(
        forum, left_on=["Scode", "Trddt"], right_on=["Scode", "Date"], how="left"
    )
    sentiment_cols = ["Tpostnum", "Pospostnum", "Negpostnum", "Neupostnum",
                      "Readnum", "Commentnum"]
    merged[sentiment_cols] = merged[sentiment_cols].fillna(0)
    merged["Coname"] = merged["Coname_x"].fillna(merged["Coname_y"])
    merged = merged.drop(columns=["Coname_x", "Coname_y", "Date"])
    merged = merged.sort_values(["Scode", "Trddt"]).reset_index(drop=True)
    merged.to_csv(os.path.join(config.CACHE_DIR, "panel_raw.csv"),
                   index=False, encoding="utf-8-sig")

    print("[3/4] 统计候选个股绩效与活跃度 ...")
    stats = merged.groupby("Scode").apply(stock_stats, include_groups=False).reset_index()
    name_map = merged.groupby("Scode")["Coname"].first()
    stats["Coname"] = stats["Scode"].map(name_map)
    stats["Board"] = stats["Scode"].map(board_of)

    eligible = stats[(stats["n_days"] >= config.MIN_TRADE_DAYS) &
                     (stats["mean_posts"] >= config.MIN_MEAN_POSTS) &
                     (stats["cum_return"].notna())].copy()
    print(f"      满足交易日与活跃度门槛的候选个股 {len(eligible)} 只")

    # 表现综合评分：累计收益与日均收益标准化后求和（兼顾趋势与稳定性）
    for c in ["cum_return", "mean_daily_ret"]:
        eligible[f"z_{c}"] = (eligible[c] - eligible[c].mean()) / eligible[c].std(ddof=0)
    eligible["score"] = eligible["z_cum_return"] + eligible["z_mean_daily_ret"]
    eligible = eligible.sort_values("score", ascending=False).reset_index(drop=True)

    n = min(config.N_SELECT, len(eligible))
    selected = eligible.head(n).copy()
    selected.to_csv(os.path.join(config.RESULT_DIR, "stock_list.csv"),
                    index=False, encoding="utf-8-sig")
    eligible.to_csv(os.path.join(config.CACHE_DIR, "stock_universe.csv"),
                    index=False, encoding="utf-8-sig")

    print(f"[4/4] 最终入选 {n} 只个股，导出建模面板 ...")
    panel = merged[merged["Scode"].isin(selected["Scode"])].copy()
    panel.to_csv(os.path.join(config.RESULT_DIR, "processed_panel.csv"),
                 index=False, encoding="utf-8-sig")
    print(f"      建模面板 {len(panel)} 条；板块分布：")
    print(selected["Board"].value_counts().to_string())


if __name__ == "__main__":
    main()
