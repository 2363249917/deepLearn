# -*- coding: utf-8 -*-
"""
03 有效情绪挖掘：
  1) 以基础 LSTM（不含情绪特征）拟合训练集，按相对误差阈值 k 提取模型异常时点；
  2) 用 RBF-SVM 建立情绪特征与异常时点的联系，识别有效情绪时点 E，构造有效情绪指数 ES；
  3) 汇总全样本/异常/非异常时点的相关性分析；
  4) 瞬时 Granger 因果检验（滞后 2 阶），对比全样本与异常样本当日情绪系数。

输出：
  结果/cache/daily_sentiment.csv      个股日度 S、ES、异常标签与残差
  结果/correlation_table.csv          分组相关性矩阵
  结果/granger_coef.csv                个股 Granger 当日情绪系数
  结果/sentiment_summary.txt           情绪与有效情绪汇总统计
"""
import os
import warnings
import numpy as np
import pandas as pd
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler
import statsmodels.api as sm

import config
import common

warnings.filterwarnings("ignore")


def granger_beta0(ret: np.ndarray, S: np.ndarray):
    """ret_t = a + b0 S_t + b1 S_{t-1} + b2 S_{t-2} + g1 ret_{t-1} + g2 ret_{t-2}。"""
    n = len(ret)
    if n < 8:
        return np.nan, np.nan
    X, y = [], []
    for t in range(2, n):
        X.append([S[t], S[t - 1], S[t - 2], ret[t - 1], ret[t - 2]])
        y.append(ret[t])
    X = np.array(X)
    y = np.array(y)
    X = sm.add_constant(X)
    try:
        res = sm.OLS(y, X).fit()
        return res.params[1], res.pvalues[1]
    except Exception:
        return np.nan, np.nan


def main():
    panel = common.load_panel()
    meta = common.load_stock_meta()
    meta_map = meta.set_index("Scode")

    daily_rows = []
    granger_rows = []
    all_train = []

    for scode, g in panel.groupby("Scode"):
        g = common.build_features(g)
        n = len(g)
        if n < config.WINDOW + config.TEST_DAYS + 10:
            continue
        test_start = n - config.TEST_DAYS

        A = g[common.BASE_FEATS].values.astype(float)
        close = g["close"].values.astype(float)
        ret = g["chg"].values.astype(float)
        S = g["S"].values.astype(float)

        X, Y, idx = common.make_sequences(A, close, config.WINDOW)
        train_mask = idx < test_start
        Xtr, Ytr, idx_tr = X[train_mask], Y[train_mask], idx[train_mask]

        # 标准化（仅用训练集统计量）
        fmean, fstd = common.standardize_fit(Xtr.reshape(-1, Xtr.shape[-1]))
        Xtr_s = (Xtr - fmean) / fstd
        tmean, tstd = Ytr.mean(), Ytr.std() if Ytr.std() > 1e-8 else 1.0
        Ytr_s = (Ytr - tmean) / tstd

        # 基础 LSTM 拟合训练集
        model = common.train_model(Xtr_s, Ytr_s, input_size=Xtr.shape[-1],
                                   backbone="lstm", epochs=config.EPOCHS)
        fit_s = common.predict_model(model, Xtr_s)
        fit = fit_s * tstd + tmean
        real = Ytr
        delta = (real - fit) / np.where(np.abs(real) < 1e-8, 1e-8, real)
        abs_delta = np.abs(delta)
        # 固定阈值 k=3%（参考文献式(13)）；考虑个股价格水平差异，
        # 同时取训练集相对误差 80% 分位数作为自适应阈值，异常时点约占 20%。
        q80 = np.quantile(abs_delta, 0.80)
        thr = max(config.ANOMALY_K, q80)
        abn = (abs_delta > thr).astype(int)

        # SVM 识别有效情绪时点
        sent = g[common.SENT_FEATS].values.astype(float)
        scaler = StandardScaler()
        sent_s = scaler.fit_transform(sent)
        E = np.zeros(n, dtype=int)
        if abn.sum() >= 5 and (1 - abn).sum() >= 5:
            svm = SVC(kernel="rbf", C=1.0, gamma="scale", class_weight="balanced",
                      random_state=config.RANDOM_SEED)
            svm.fit(sent_s[idx_tr], abn)
            E = svm.predict(sent_s).astype(int)
        ES = E * S

        # 记录训练集残差与标签
        tr_df = pd.DataFrame({
            "scode": scode, "date": g["Trddt"].values,
            "close": close, "ret": ret, "S": S, "ES": ES,
            "pos": g["pos"].values, "neu": g["neu"].values, "neg": g["neg"].values,
        })
        tr_df["abn"] = 0
        tr_df["E"] = E
        tr_df["delta"] = np.nan
        tr_df.loc[idx_tr, "abn"] = abn
        tr_df.loc[idx_tr, "delta"] = delta
        daily_rows.append(tr_df)

        all_train.append(pd.DataFrame({
            "S": S[idx_tr], "ret": ret[idx_tr],
            "delta": delta, "abn": abn,
        }))

        # Granger 因果检验：全样本 vs 异常样本
        b0_full, p_full = granger_beta0(ret, S)
        abn_idx = np.where(abn == 1)[0]
        if len(abn_idx) >= 8:
            abn_days = np.sort(idx_tr[abn_idx])
            b0_abn, _ = granger_beta0(ret[abn_days], S[abn_days])
        else:
            b0_abn = np.nan
        granger_rows.append({"Scode": scode, "beta0_full": b0_full,
                             "p_full": p_full, "beta0_abn": b0_abn,
                             "n_abn": int(abn.sum())})

    daily = pd.concat(daily_rows, ignore_index=True)
    daily.to_csv(os.path.join(config.CACHE_DIR, "daily_sentiment.csv"),
                 index=False, encoding="utf-8-sig")

    # ---------- 相关性分析（训练集） ----------
    tr_all = pd.concat(all_train, ignore_index=True)
    tr_all["abs_delta"] = tr_all["delta"].abs()

    def corr_block(df):
        return {
            "obs": len(df),
            "corr_S_ret": df["S"].corr(df["ret"]),
            "corr_S_delta": df["S"].corr(df["abs_delta"]),
            "corr_delta_ret": df["delta"].corr(df["ret"]),
        }

    corr_rows = []
    for label, sub in [("全时点", tr_all),
                       ("异常时点", tr_all[tr_all["abn"] == 1]),
                       ("非异常时点", tr_all[tr_all["abn"] == 0])]:
        row = {"样本": label}
        row.update(corr_block(sub))
        corr_rows.append(row)
    corr_df = pd.DataFrame(corr_rows)
    corr_df.to_csv(os.path.join(config.RESULT_DIR, "correlation_table.csv"),
                   index=False, encoding="utf-8-sig")

    # ---------- Granger 汇总 ----------
    gr = pd.DataFrame(granger_rows)
    gr.to_csv(os.path.join(config.RESULT_DIR, "granger_coef.csv"),
              index=False, encoding="utf-8-sig")
    valid = gr.dropna(subset=["beta0_full", "beta0_abn"])
    enlarge = (valid["beta0_abn"] > valid["beta0_full"]).mean()

    # ---------- 汇总文本 ----------
    n_abn = int(tr_all["abn"].sum())
    summary = []
    summary.append(f"训练集时点总数: {len(tr_all)}")
    summary.append(f"模型异常时点数: {n_abn}，占比: {n_abn/len(tr_all)*100:.2f}%")
    eff_share = (daily["E"] == 1).mean()
    summary.append(f"有效情绪时点占全部时点比例: {eff_share*100:.2f}%")
    summary.append(f"情绪指数 S 均值: {tr_all['S'].mean():.3f}，标准差: {tr_all['S'].std():.3f}")
    summary.append(f"Granger 当日情绪系数（全样本）均值: {gr['beta0_full'].mean():.3f}")
    summary.append(f"Granger 当日情绪系数（异常样本）均值: {gr['beta0_abn'].mean():.3f}")
    summary.append(f"异常样本情绪系数放大的个股占比: {enlarge*100:.2f}%")
    with open(os.path.join(config.RESULT_DIR, "sentiment_summary.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(summary))
    print("\n".join(summary))
    print("\n相关性分析：")
    print(corr_df.to_string(index=False))


if __name__ == "__main__":
    main()
