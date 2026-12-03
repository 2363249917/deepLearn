# -*- coding: utf-8 -*-
"""
05 绘制实证图表：
  fig1_sample_fit.png      代表性个股测试集真实值与三类 LSTM 预测对比
  fig2_mape_stocks.png     200 只个股测试集 MAPE 对比
  fig3_corr_heatmap.png    全时点/异常/非异常时点相关性热力图
  fig4_granger.png         全样本与异常样本当日情绪 Granger 系数对比
  fig5_board_mape.png      分板块 MAPE 分组柱状图
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config
import common

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def predictions_for(g: pd.DataFrame, feat_set: str, backbone: str = "lstm"):
    feats = common.BASE_FEATS + (["S"] if feat_set == "S" else ["ES"] if feat_set == "ES" else [])
    A = g[feats].values.astype(float)
    close = g["close"].values.astype(float)
    ret = g["chg"].values.astype(float)
    X, Y, idx = common.make_sequences(A, ret, config.WINDOW)
    test_start = len(g) - config.TEST_DAYS
    tr = idx < test_start
    Xtr, Ytr = X[tr], Y[tr]
    fmean, fstd = common.standardize_fit(Xtr.reshape(-1, Xtr.shape[-1]))
    Xtr_s = (Xtr - fmean) / fstd
    Xte_s = (X[~tr] - fmean) / fstd
    rmean, rstd = Ytr.mean(), Ytr.std() if Ytr.std() > 1e-8 else 1.0
    Ytr_s = (Ytr - rmean) / rstd
    model = common.train_model(Xtr_s, Ytr_s, input_size=Xtr.shape[-1],
                               backbone=backbone, epochs=config.EPOCHS)
    pred_ret = common.predict_model(model, Xte_s) * rstd + rmean
    idx_te = idx[~tr]
    pred_close = close[idx_te - 1] * (1 + pred_ret)
    return close[idx_te], pred_close


def fig_sample_fit(panel):
    scode = "300750"
    g0 = panel[panel["Scode"] == scode]
    g = common.build_features(g0)
    sent = pd.read_csv(os.path.join(config.CACHE_DIR, "daily_sentiment.csv"),
                       dtype={"scode": str})
    sent["date"] = pd.to_datetime(sent["date"])
    g = g.merge(sent.rename(columns={"scode": "Scode"})[["Scode", "date", "ES"]],
                left_on=["Scode", "Trddt"], right_on=["Scode", "date"], how="left")
    g["ES"] = g["ES"].fillna(0.0)

    true, pred_base = predictions_for(g, "base")
    _, pred_s = predictions_for(g, "S")
    _, pred_es = predictions_for(g, "ES")

    plt.figure(figsize=(10, 5))
    plt.plot(true, label="真实收盘价", color="black", linewidth=1.6)
    plt.plot(pred_base, "--", label="LSTM", alpha=0.8)
    plt.plot(pred_s, "--", label="S-LSTM", alpha=0.8)
    plt.plot(pred_es, "--", label="ES-LSTM", alpha=0.8)
    plt.title("宁德时代(300750)测试集收盘价预测对比")
    plt.xlabel("交易日")
    plt.ylabel("收盘价(元)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(config.FIG_DIR, "fig1_sample_fit.png"), dpi=150)
    plt.close()


def fig_mape_stocks():
    res = pd.read_csv(os.path.join(config.RESULT_DIR, "model_results.csv"))
    lstm = res[res["arch"] == "lstm"]
    piv = lstm.pivot_table(index="Scode", columns="feature_set", values="MAPE")
    piv = piv.sort_values("base", ascending=False)
    x = np.arange(len(piv))
    plt.figure(figsize=(11, 5))
    plt.plot(x, piv["base"].values, label="LSTM", linewidth=1.2)
    plt.plot(x, piv["S"].values, label="S-LSTM", linewidth=1.2)
    plt.plot(x, piv["ES"].values, label="ES-LSTM", linewidth=1.2)
    plt.title("200 只个股测试集 MAPE 对比（按基础 LSTM 排序）")
    plt.xlabel("个股序号")
    plt.ylabel("MAPE(%)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(config.FIG_DIR, "fig2_mape_stocks.png"), dpi=150)
    plt.close()


def fig_corr_heatmap():
    corr = pd.read_csv(os.path.join(config.RESULT_DIR, "correlation_table.csv"))
    mat = corr[["corr_S_ret", "corr_S_delta", "corr_delta_ret"]].values
    labels = ["情绪指数-收益率", "情绪指数-相对误差", "相对误差-收益率"]
    plt.figure(figsize=(7, 4.5))
    im = plt.imshow(mat, cmap="YlOrRd", aspect="auto")
    plt.xticks(range(len(labels)), labels, rotation=20, ha="right")
    plt.yticks(range(len(corr)), corr["样本"].tolist())
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            plt.text(j, i, f"{mat[i, j]:.3f}", ha="center", va="center")
    plt.colorbar(im)
    plt.title("分组样本相关性系数热力图")
    plt.tight_layout()
    plt.savefig(os.path.join(config.FIG_DIR, "fig3_corr_heatmap.png"), dpi=150)
    plt.close()


def fig_granger():
    gr = pd.read_csv(os.path.join(config.RESULT_DIR, "granger_coef.csv"))
    gr = gr.dropna(subset=["beta0_full", "beta0_abn"]).sort_values("beta0_abn")
    x = np.arange(len(gr))
    plt.figure(figsize=(11, 5))
    plt.plot(x, gr["beta0_full"].values, label="全样本", linewidth=1.2)
    plt.plot(x, gr["beta0_abn"].values, label="模型异常样本", linewidth=1.2)
    plt.title("各股当日情绪指数 Granger 系数对比")
    plt.xlabel("个股（按异常样本系数排序）")
    plt.ylabel("当日情绪系数 β0")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(config.FIG_DIR, "fig4_granger.png"), dpi=150)
    plt.close()


def fig_board_mape():
    res = pd.read_csv(os.path.join(config.RESULT_DIR, "model_results.csv"))
    lstm = res[res["arch"] == "lstm"]
    grp = lstm.groupby(["Board", "feature_set"])["MAPE"].mean().unstack()
    grp = grp[["base", "S", "ES"]]
    x = np.arange(len(grp))
    w = 0.25
    plt.figure(figsize=(9, 5))
    plt.bar(x - w, grp["base"], w, label="LSTM")
    plt.bar(x, grp["S"], w, label="S-LSTM")
    plt.bar(x + w, grp["ES"], w, label="ES-LSTM")
    plt.xticks(x, grp.index, rotation=15)
    plt.ylabel("平均 MAPE(%)")
    plt.title("分板块三类模型平均 MAPE")
    plt.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(config.FIG_DIR, "fig5_board_mape.png"), dpi=150)
    plt.close()


def main():
    panel = common.load_panel()
    fig_sample_fit(panel)
    fig_mape_stocks()
    fig_corr_heatmap()
    fig_granger()
    fig_board_mape()
    print("图表已保存至", config.FIG_DIR)


if __name__ == "__main__":
    main()
