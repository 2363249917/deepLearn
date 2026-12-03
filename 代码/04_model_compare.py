# -*- coding: utf-8 -*-
"""
04 模型对比实验：
  - 主对比：LSTM（基础）、S-LSTM（加入原始情绪指数 S）、ES-LSTM（加入有效情绪指数 ES）；
  - 衍生网络对比：GRU、BiLSTM 分别在基础特征与有效情绪特征下的表现；
  - 按上市板块与行业分组，考察情绪特征在不同组别中的改进差异。

输出：
  结果/model_results.csv      个股 × 模型 × 特征集的测试集指标
  结果/model_summary.csv      整体模型性能汇总
  结果/group_summary.csv       板块 / 行业分组性能汇总
"""
import os
import numpy as np
import pandas as pd

import config
import common

FEATURE_SETS = {
    "base": common.BASE_FEATS,
    "S": common.BASE_FEATS + ["S"],
    "ES": common.BASE_FEATS + ["ES"],
}
# 主对比使用 LSTM；衍生网络补充对比 base 与 ES
ARCH_CONFIGS = [
    ("lstm", "base"), ("lstm", "S"), ("lstm", "ES"),
    ("gru", "base"), ("gru", "ES"),
    ("bilstm", "base"), ("bilstm", "ES"),
]


def eval_config(g: pd.DataFrame, arch: str, feat_set: str):
    feats = FEATURE_SETS[feat_set]
    A = g[feats].values.astype(float)
    close = g["close"].values.astype(float)
    ret = g["chg"].values.astype(float)
    # 以日收益率为预测目标（平稳序列，便于跨区间泛化），再还原收盘价评估
    X, Y, idx = common.make_sequences(A, ret, config.WINDOW)
    test_start = len(g) - config.TEST_DAYS
    tr_mask = idx < test_start
    Xtr, Ytr = X[tr_mask], Y[tr_mask]
    Xte_idx = idx[~tr_mask]

    fmean, fstd = common.standardize_fit(Xtr.reshape(-1, Xtr.shape[-1]))
    Xtr_s = (Xtr - fmean) / fstd
    Xte_s = (X[~tr_mask] - fmean) / fstd
    rmean, rstd = Ytr.mean(), Ytr.std() if Ytr.std() > 1e-8 else 1.0
    Ytr_s = (Ytr - rmean) / rstd

    model = common.train_model(Xtr_s, Ytr_s, input_size=Xtr.shape[-1],
                               backbone=arch, epochs=config.EPOCHS)
    pred_ret = common.predict_model(model, Xte_s) * rstd + rmean
    # 还原收盘价：close_pred[t] = close[t-1] * (1 + pred_ret[t])
    prev_close = close[Xte_idx - 1]
    pred_close = prev_close * (1 + pred_ret)
    true_close = close[Xte_idx]
    return common.metrics(true_close, pred_close), len(Xte_idx)


def main():
    panel = common.load_panel()
    meta = common.load_stock_meta().set_index("Scode")
    sent = pd.read_csv(os.path.join(config.CACHE_DIR, "daily_sentiment.csv"),
                       dtype={"scode": str})
    sent["date"] = pd.to_datetime(sent["date"])
    sent = sent.rename(columns={"scode": "Scode"})[["Scode", "date", "ES", "E"]]

    rows = []
    for scode, g0 in panel.groupby("Scode"):
        g = common.build_features(g0)
        g = g.merge(sent, left_on=["Scode", "Trddt"], right_on=["Scode", "date"],
                    how="left")
        g["ES"] = g["ES"].fillna(0.0)
        info = meta.loc[scode] if scode in meta.index else None
        coname = info["Coname"] if info is not None else ""
        board = info["Board"] if info is not None else "其他"
        industry = info["Industry"] if info is not None else "未知"

        for arch, feat_set in ARCH_CONFIGS:
            try:
                m, n_test = eval_config(g, arch, feat_set)
            except Exception as e:
                print(f"  {scode} {arch}-{feat_set} 失败: {e}")
                continue
            rows.append({
                "Scode": scode, "Coname": coname, "Board": board,
                "Industry": industry, "arch": arch, "feature_set": feat_set,
                "MSE": m["MSE"], "MAE": m["MAE"], "MAPE": m["MAPE"],
                "n_test": n_test,
            })

    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(config.RESULT_DIR, "model_results.csv"),
               index=False, encoding="utf-8-sig")

    # ---------- 整体汇总（LSTM 主对比） ----------
    lstm = res[res["arch"] == "lstm"]
    summary_rows = []
    base = lstm[lstm["feature_set"] == "base"].set_index("Scode")
    for fs in ["base", "S", "ES"]:
        sub = lstm[lstm["feature_set"] == fs]
        summary_rows.append({
            "feature_set": fs,
            "MSE_mean": sub["MSE"].mean(),
            "MAE_mean": sub["MAE"].mean(),
            "MAPE_mean": sub["MAPE"].mean(),
            "MAPE_median": sub["MAPE"].median(),
        })
    summary = pd.DataFrame(summary_rows)

    def improvement(col):
        b = base[col]
        out = {}
        for fs in ["S", "ES"]:
            s = lstm[lstm["feature_set"] == fs].set_index("Scode")[col]
            out[fs] = ((b - s) / b).mean() * 100
        return out

    imp = {c: improvement(c) for c in ["MSE", "MAE", "MAPE"]}
    summary.to_csv(os.path.join(config.RESULT_DIR, "model_summary.csv"),
                   index=False, encoding="utf-8-sig")

    # ---------- 衍生网络汇总 ----------
    arch_rows = []
    for arch in ["lstm", "gru", "bilstm"]:
        for fs in ["base", "ES"]:
            sub = res[(res["arch"] == arch) & (res["feature_set"] == fs)]
            arch_rows.append({"arch": arch, "feature_set": fs,
                              "MAPE_mean": sub["MAPE"].mean(),
                              "MAE_mean": sub["MAE"].mean(),
                              "MSE_mean": sub["MSE"].mean()})
    pd.DataFrame(arch_rows).to_csv(
        os.path.join(config.RESULT_DIR, "arch_summary.csv"),
        index=False, encoding="utf-8-sig")

    # ---------- 分组汇总 ----------
    grp_rows = []
    for group_col, label in [("Board", "板块"), ("Industry", "行业")]:
        for key, sub in lstm.groupby(group_col):
            row = {"分组类型": label, "分组": key}
            for fs in ["base", "S", "ES"]:
                s = sub[sub["feature_set"] == fs]
                row[f"MAPE_{fs}"] = s["MAPE"].mean()
            row["MAPE_ES_提升%"] = (row["MAPE_base"] - row["MAPE_ES"]) / row["MAPE_base"] * 100
            grp_rows.append(row)
    grp = pd.DataFrame(grp_rows)
    grp.to_csv(os.path.join(config.RESULT_DIR, "group_summary.csv"),
               index=False, encoding="utf-8-sig")

    print("LSTM 主对比平均指标：")
    print(summary.to_string(index=False))
    print("\n相对基础 LSTM 的平均改进幅度（%）：")
    for c, v in imp.items():
        print(f"  {c}: S-LSTM {v['S']:.2f}% | ES-LSTM {v['ES']:.2f}%")
    print("\n衍生网络 MAPE 均值：")
    print(pd.DataFrame(arch_rows).to_string(index=False))


if __name__ == "__main__":
    main()
