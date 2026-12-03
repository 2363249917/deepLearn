# -*- coding: utf-8 -*-
"""公共工具：数据读取、特征构造、序列生成、评估指标与深度模型定义。"""
import os
import numpy as np
import pandas as pd
import torch
import torch.nn as nn

import config

BASE_FEATS = ["open", "close", "volume", "chg"]
SENT_FEATS = ["pos", "neu", "neg", "S"]


def load_panel() -> pd.DataFrame:
    path = os.path.join(config.RESULT_DIR, "processed_panel.csv")
    df = pd.read_csv(path, dtype={"Scode": str})
    df["Scode"] = df["Scode"].str.zfill(6)
    df["Trddt"] = pd.to_datetime(df["Trddt"])
    df = df.sort_values(["Scode", "Trddt"]).reset_index(drop=True)
    return df


def load_stock_meta() -> pd.DataFrame:
    path = os.path.join(config.RESULT_DIR, "stock_list.csv")
    meta = pd.read_csv(path, dtype={"Scode": str})
    meta["Scode"] = meta["Scode"].str.zfill(6)
    return meta


def build_features(g: pd.DataFrame) -> pd.DataFrame:
    """由日度行情与股吧统计构造建模特征。"""
    g = g.sort_values("Trddt").reset_index(drop=True).copy()
    g["open"] = pd.to_numeric(g["Dopnprc"], errors="coerce")
    g["close"] = pd.to_numeric(g["Dclsprc"], errors="coerce")
    g["volume"] = pd.to_numeric(g["Dtrdvol"], errors="coerce")
    g["chg"] = (pd.to_numeric(g["Dret"], errors="coerce") / 100.0).clip(-0.2, 0.2)
    g["pos"] = g["Pospostnum"].fillna(0)
    g["neu"] = g["Neupostnum"].fillna(0)
    g["neg"] = g["Negpostnum"].fillna(0)
    # 情绪指数 S = ln((1+M_pos)/(1+M_neg))，同参考文献式(2)
    g["S"] = np.log((1 + g["pos"]) / (1 + g["neg"]))
    g = g.dropna(subset=["open", "close", "volume", "chg"])
    g = g.reset_index(drop=True)
    return g


def make_sequences(arr: np.ndarray, target: np.ndarray, window: int):
    """用过去 window 天特征预测下一天目标。返回 X, Y, 目标对应行索引。"""
    X, Y, idx = [], [], []
    for t in range(window, len(arr)):
        X.append(arr[t - window:t])
        Y.append(target[t])
        idx.append(t)
    return np.array(X), np.array(Y), np.array(idx)


def metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    err = y_true - y_pred
    mse = np.mean(err ** 2)
    mae = np.mean(np.abs(err))
    mape = np.mean(np.abs(err / np.where(np.abs(y_true) < 1e-8, 1e-8, y_true))) * 100
    return {"MSE": mse, "MAE": mae, "MAPE": mape}


class SeqRegressor(nn.Module):
    """时序回归网络，backbone 支持 LSTM / GRU / BiLSTM。"""

    def __init__(self, input_size: int, hidden: int = config.HIDDEN_SIZE,
                 num_layers: int = config.NUM_LAYERS, backbone: str = "lstm",
                 dropout: float = config.DROPOUT):
        super().__init__()
        self.backbone = backbone.lower()
        if self.backbone == "gru":
            self.rnn = nn.GRU(input_size, hidden, num_layers,
                              batch_first=True, dropout=dropout if num_layers > 1 else 0)
        elif self.backbone == "bilstm":
            self.rnn = nn.LSTM(input_size, hidden, num_layers, batch_first=True,
                               bidirectional=True,
                               dropout=dropout if num_layers > 1 else 0)
            hidden = hidden * 2
        else:
            self.rnn = nn.LSTM(input_size, hidden, num_layers, batch_first=True,
                               dropout=dropout if num_layers > 1 else 0)
        self.fc = nn.Linear(hidden, 1)

    def forward(self, x):
        out, _ = self.rnn(x)
        last = out[:, -1, :]
        return self.fc(last).squeeze(-1)


def set_seed(seed: int = config.RANDOM_SEED):
    np.random.seed(seed)
    torch.manual_seed(seed)


def standardize_fit(x: np.ndarray):
    mean = x.mean(axis=0)
    std = x.std(axis=0)
    std[std < 1e-8] = 1.0
    return mean, std


def train_model(Xtr: np.ndarray, Ytr: np.ndarray, input_size: int,
                backbone: str = "lstm", epochs: int = config.EPOCHS,
                batch_size: int = config.BATCH_SIZE, lr: float = config.LEARNING_RATE,
                hidden: int = config.HIDDEN_SIZE, weight_decay: float = 1e-4,
                verbose: bool = False):
    """全批量训练时序回归模型（样本量适中，避免小批量循环的 Python 开销）。"""
    set_seed()
    model = SeqRegressor(input_size=input_size, hidden=hidden, backbone=backbone)
    opt = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)
    loss_fn = nn.MSELoss()
    Xt = torch.tensor(Xtr, dtype=torch.float32)
    Yt = torch.tensor(Ytr, dtype=torch.float32)
    for ep in range(epochs):
        model.train()
        opt.zero_grad()
        pred = model(Xt)
        loss = loss_fn(pred, Yt)
        loss.backward()
        opt.step()
        if verbose and (ep + 1) % 5 == 0:
            print(f"    epoch {ep+1}/{epochs} loss={loss.item():.5f}")
    return model


def predict_model(model: SeqRegressor, X: np.ndarray) -> np.ndarray:
    model.eval()
    with torch.no_grad():
        Xt = torch.tensor(X, dtype=torch.float32)
        return model(Xt).numpy()
