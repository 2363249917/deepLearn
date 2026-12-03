# 基于 LSTM 衍生网络的个股投资者有效情绪挖掘与股价预测研究

本项目为课程论文实证代码与结果复现包，复刻并拓展了参考文献《基于 LSTM 神经网络的股票市场投资者有效情绪挖掘》的技术路线：基于股吧帖文统计构建投资者情绪指数，通过基础 LSTM 提取模型异常时点，使用 RBF 核 SVM 识别有效情绪时点并构造有效情绪指数，进而对比基础模型、加入原始情绪的 S-LSTM 与加入有效情绪的 ES-LSTM 的股价预测性能，并引入 GRU、BiLSTM 作为衍生网络对照。

## 一、项目内容

- **数据**：CNSP 上市公司股吧帖子统计（自然日，已完成正面/中性/负面预分类）与 CNSP 个股日回报率（2018—2020）。
- **方法**：情绪指数构建 → 基础 LSTM 拟合与异常时点提取 → SVM 有效情绪识别与有效情绪指数构造 → LSTM/GRU/BiLSTM 模型对比 → 板块与行业分组异质性分析。
- **产出**：论文初稿（`论文初稿.docx`、`论文初稿.md`）、模型结果表、实证图表与可复现代码。

## 二、目录结构

```
课程论文/
├── 数据/
│   ├── 上市公司股吧帖子统计（自然日）/   # 股吧日度帖子量、正/中/负帖文量、阅读、评论
│   ├── CNSP_个股日回报率_2018/          # 2018 年行情
│   ├── CNSP_个股日回报率_2019/          # 2019 年行情
│   └── CNSP_个股日回报率_2020/          # 2020 年行情
├── 参考文献/
│   └── 基于LSTM神经网络的股票市场投资者有效情绪挖掘.pdf
├── 代码/
│   ├── config.py                # 全局路径与实验超参数
│   ├── common.py                # 数据读取、特征构造、序列生成、模型与评估公共模块
│   ├── 01_prepare_data.py       # 读取清洗数据、筛选 200 只表现较好个股并导出建模面板
│   ├── 02_fetch_industry.py    # （可选）通过公开行情接口补充个股所属行业
│   ├── 03_effective_sentiment.py# 异常时点提取、SVM 有效情绪识别、相关性与 Granger 检验
│   ├── 04_model_compare.py       # LSTM/GRU/BiLSTM × 特征集对比实验与分组汇总
│   ├── 05_plots.py              # 绘制实证图表
│   └── build_docx.py            # 生成论文初稿 Word 文档
├── 结果/
│   ├── stock_list.csv            # 入选 200 只个股清单与绩效、活跃度统计
│   ├── processed_panel.csv       # 建模日度面板
│   ├── model_results.csv         # 个股 × 模型 × 特征集测试集指标
│   ├── model_summary.csv        # LSTM 主对比平均指标
│   ├── arch_summary.csv          # 衍生网络结构对比
│   ├── group_summary.csv         # 板块/行业分组汇总
│   ├── correlation_table.csv      # 分组相关性系数
│   ├── granger_coef.csv          # 各股 Granger 当日情绪系数
│   ├── sentiment_summary.txt     # 情绪与有效情绪汇总统计
│   ├── cache/                   # 中间缓存数据
│   └── figures/                  # 实证图表（PNG）
├── 论文初稿.docx
├── 论文初稿.md
└── README.md
```

## 三、运行环境与依赖

- 操作系统：Windows（Linux/macOS 亦可，路径分隔符需相应调整）
- Python：3.13（3.10+ 均可）
- 主要依赖：

| 包 | 用途 |
|---|---|
| pandas | 数据读取与面板处理 |
| numpy | 数值计算 |
| scikit-learn | RBF-SVM 有效情绪识别、标准化 |
| torch (CPU) | LSTM / GRU / BiLSTM 时序网络训练与预测 |
| matplotlib | 图表绘制 |
| statsmodels | 瞬时 Granger 因果检验（OLS） |
| scipy | 统计计算 |
| openpyxl | 读取 .xlsx 数据 |

安装依赖（CPU 版 PyTorch）：

```powershell
pip install pandas numpy scikit-learn torch matplotlib statsmodels scipy openpyxl
# 如默认源安装 torch 较慢，可指定 CPU 索引：
# pip install torch --index-url https://download.pytorch.org/whl/cpu
```

## 四、数据获取与准备

1. 将股吧帖子统计文件放入 `数据/上市公司股吧帖子统计（自然日）/`，将 2018—2020 年个股日回报率文件分别放入对应年份目录。
2. 数据字段说明见各数据目录下的 `*_字段说明.txt`；股吧数据已由提供方完成情感预分类（正面/中性/负面帖子量），本项目不再进行词典匹配或否定词判断。
3. 无需手工清洗：`01_prepare_data.py` 会自动剔除中文表头说明行、 coerce 数值类型、按股票代码与交易日匹配，并完成样本筛选。

**样本筛选规则**：交易日不少于 480 个、日均发帖量不低于 5 篇、样本期累计收益率非空；在候选个股中按累计收益率与日均收益率的标准化综合评分排序，选取前 200 只表现较好的个股。

## 五、运行步骤

请在 `代码/` 目录下按顺序执行：

```powershell
# 1. 数据准备：导出建模面板与个股清单
python 01_prepare_data.py

# 2. （可选）补充行业分类；接口受访问频率限制时可跳过，分组分析以板块为准
python 02_fetch_industry.py

# 3. 有效情绪挖掘：异常时点、SVM 有效情绪、相关性与 Granger 检验
python 03_effective_sentiment.py

# 4. 模型对比：训练三类网络并输出指标与分组汇总
python 04_model_compare.py

# 5. 绘制图表
python 05_plots.py

# 6. （可选）重新生成论文初稿 Word 文档
python build_docx.py
```

超参数集中在 `代码/config.py`：序列窗口 `WINDOW=7`、测试集 `TEST_DAYS=150`、异常阈值 `ANOMALY_K=0.03`、隐藏单元 `HIDDEN_SIZE=24`、训练轮数 `EPOCHS=150`、学习率 `LEARNING_RATE=2e-3` 等，可按需调整后重跑第 3—5 步。

## 六、主要实验结果

样本：200 只 A 股个股，建模面板 14.27 万条记录，区间 2018-01-02 至 2020-12-31。

1. **异常时点情绪更有效**：异常时点情绪指数与收益率相关系数 0.479，高于全样本 0.295 与非异常时点 0.221；异常样本当日情绪 Granger 系数均值由全样本 0.018 升至 0.043，98.50% 的个股情绪影响被放大。
2. **原始情绪引入噪音，有效情绪具备降噪作用**：S-LSTM 在 68.50% 的个股上劣于基础 LSTM；ES-LSTM 在 54.00% 的个股上优于 S-LSTM，其平均 MAPE（4.222%）低于 S-LSTM（4.370%），但平均尚未超过纯量价基础 LSTM（3.830%）。
3. **模型结构对比**：基础特征下 GRU 的平均 MAPE 最低（3.694%），LSTM 为 3.830%，BiLSTM 为 4.275%。
4. **分组异质性**：各板块 ES-LSTM 均优于 S-LSTM；情绪改进效果在不同行业间差异明显，样本内化学制品、白酒Ⅱ、电子化学品Ⅱ等组别加入有效情绪后误差下降，电池、物流、食品加工等组别改进不明显。

### 图表索引

| 图号 | 文件 | 内容 |
|---|---|---|
| 图 1 | `结果/figures/fig1_sample_fit.png` | 宁德时代测试集收盘价真实值与三类模型预测对比 |
| 图 2 | `结果/figures/fig2_mape_stocks.png` | 200 只个股测试集 MAPE 对比 |
| 图 3 | `结果/figures/fig3_corr_heatmap.png` | 分组样本相关性系数热力图 |
| 图 4 | `结果/figures/fig4_granger.png` | 全样本与异常样本当日情绪 Granger 系数对比 |
| 图 5 | `结果/figures/fig5_board_mape.png` | 分板块三类模型平均 MAPE |

### 结果表索引

| 文件 | 内容 |
|---|---|
| `结果/model_summary.csv` | LSTM 主对比 MSE / MAE / MAPE 均值 |
| `结果/arch_summary.csv` | LSTM / GRU / BiLSTM 结构对比 |
| `结果/group_summary.csv` | 板块与行业分组 MAPE 及 ES 提升幅度 |
| `结果/correlation_table.csv` | 全时点 / 异常 / 非异常时点相关性 |
| `结果/granger_coef.csv` | 各股 Granger 当日情绪系数与显著性 |

## 七、复现备注

- 实验固定随机种子（`config.py` 中 `RANDOM_SEED=42`），在 CPU 环境下结果可复现；不同 PyTorch 版本或线程数可能带来微小数值差异。
- `02_fetch_industry.py` 依赖外部公开行情接口，若接口限流导致行业字段缺失，不影响主流程；此时分组分析以上市板块为准。
- 模型以日收益率为预测目标，再依据前一交易日收盘价还原预测收盘价并计算价格口径的 MSE / MAE / MAPE，以缓解价格水平序列在跨区间外推时的发散问题。
