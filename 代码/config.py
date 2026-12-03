# -*- coding: utf-8 -*-
"""全局路径与实验参数配置。"""
import os

# 项目根目录（代码目录的上一级）
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "数据")
FORUM_DIR = os.path.join(DATA_DIR, "上市公司股吧帖子统计（自然日）")
RET_DIR = os.path.join(DATA_DIR, "CNSP_个股日回报率_2018")  # 占位，实际按年份遍历
RET_YEARS = ["2018", "2019", "2020"]
RESULT_DIR = os.path.join(ROOT, "结果")
FIG_DIR = os.path.join(RESULT_DIR, "figures")
CACHE_DIR = os.path.join(RESULT_DIR, "cache")

for d in (RESULT_DIR, FIG_DIR, CACHE_DIR):
    os.makedirs(d, exist_ok=True)

# ---------------- 实验参数 ----------------
WINDOW = 7                # 输入时间窗口（交易日），与参考文献一致
TEST_DAYS = 150           # 测试集交易日数量（末尾）
ANOMALY_K = 0.03          # 异常时点相对误差阈值 k=3%
MIN_TRADE_DAYS = 480      # 入选个股最少交易日数
MIN_MEAN_POSTS = 5.0      # 入选个股日均发帖量下限
N_SELECT = 200            # 最终选取个股数量
RANDOM_SEED = 42

# 模型超参数
HIDDEN_SIZE = 24
NUM_LAYERS = 1
EPOCHS = 150
BATCH_SIZE = 32
LEARNING_RATE = 2e-3
DROPOUT = 0.1
