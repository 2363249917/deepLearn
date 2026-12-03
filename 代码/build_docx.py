# -*- coding: utf-8 -*-
"""由实证结果生成论文初稿 Word 文档（论文初稿.docx）。"""
import os
from docx import Document
from docx.shared import Pt, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

import config

ROOT = os.path.dirname(config.ROOT)
FIG = config.FIG_DIR


def set_run(run, size=10.5, bold=False, cn="宋体", en="Times New Roman"):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = en
    run._element.rPr.rFonts.set(qn("w:eastAsia"), cn)


def add_body(doc, text, size=10.5, indent=True, align=None, space_after=6):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(space_after)
    if indent:
        pf.first_line_indent = Pt(21)
    r = p.add_run(text)
    set_run(r, size=size)
    return p


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12 if level == 1 else 6)
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text)
    if level == 1:
        set_run(r, size=12, bold=True, cn="黑体")
    else:
        set_run(r, size=10.5, bold=True, cn="黑体")
    return p


def add_formula(doc, formula, number):
    """公式行：公式居中，编号右对齐（右制表位），数学符号统一 Cambria Math 字体。"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(3)
    pf.space_after = Pt(6)
    pf.tab_stops.add_tab_stop(Cm(8.0), WD_TAB_ALIGNMENT.CENTER)
    pf.tab_stops.add_tab_stop(Cm(16.0), WD_TAB_ALIGNMENT.RIGHT)
    r1 = p.add_run("\t" + formula + "\t")
    set_run(r1, size=10.5, cn="Cambria Math", en="Cambria Math")
    r2 = p.add_run(f"({number})")
    set_run(r2, size=10.5, cn="Cambria Math", en="Cambria Math")


def add_table_caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    set_run(r, size=9, bold=True, cn="黑体")


def add_figure(doc, fname, caption, width=Inches(5.8)):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(os.path.join(FIG, fname), width=width)
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    c.paragraph_format.space_after = Pt(6)
    r = c.add_run(caption)
    set_run(r, size=9, cn="黑体")


def _set_cell_border(cell, **kwargs):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    for edge in ("top", "bottom", "left", "right"):
        if edge in kwargs:
            tag = qn(f"w:{edge}")
            el = borders.find(tag)
            if el is None:
                el = OxmlElement(f"w:{edge}")
                borders.append(el)
            el.set(qn("w:val"), kwargs[edge].get("val", "single"))
            el.set(qn("w:sz"), str(kwargs[edge].get("sz", 4)))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")


def add_table(doc, rows, header=True, widths=None):
    nrow, ncol = len(rows), len(rows[0])
    t = doc.add_table(rows=nrow, cols=ncol)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(val))
            set_run(r, size=9, cn="宋体")
            _set_cell_border(cell,
                             top={"val": "single", "sz": 8 if i == 0 else 2},
                             bottom={"val": "single", "sz": 8 if i == nrow - 1 else 2},
                             left={"val": "nil"}, right={"val": "nil"})
    return t


def main():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = sec.bottom_margin = Cm(2.5)
    sec.left_margin = sec.right_margin = Cm(2.5)

    # 题名
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("基于 LSTM 衍生网络的个股投资者有效情绪挖掘与股价预测研究")
    set_run(r, size=18, bold=True, cn="黑体")
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run("——来自 A 股股吧帖文与日度行情的经验证据")
    set_run(r2, size=14, bold=True, cn="黑体")
    p3 = doc.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r3 = p3.add_run("姓名：【待补】　学号：【待补】　课程：【待补】　指导教师：【待补】")
    set_run(r3, size=10.5, cn="楷体")

    # 摘要
    add_heading(doc, "摘要", 1)
    add_body(doc,
        "投资者情绪能够影响交易行为并进而作用于股票价格，但并非所有时点的情绪都能引发股价波动，"
        "未加筛选的情绪信息也可能成为预测模型中的噪音。本文采用已完成情感预分类的上市公司股吧日度帖子统计数据"
        "与 2018—2020 年个股日回报率数据，按照“情绪指数构建—异常时点提取—有效情绪识别—模型对比”的技术路线展开研究。"
        "首先，基于正、负向帖子数量构建日度投资者情绪指数；其次，以基础长短期记忆网络（LSTM）拟合训练集并提取模型预测异常时点，"
        "采用径向基核函数支持向量机（RBF-SVM）建立情绪特征与异常时点之间的联系，识别有效情绪时点并构造有效情绪指数；"
        "在此基础上，构建 LSTM、门控循环单元（GRU）与双向 LSTM（BiLSTM）三类时序网络，对比基础模型、加入原始情绪指数的 S-LSTM "
        "与加入有效情绪指数的 ES-LSTM 的预测性能，并按上市板块与行业分组检验情绪作用的异质性。研究选取了 200 只表现较好的个股作为样本。"
        "结果表明：模型异常时点下情绪指数与收益率的相关系数为 0.479，明显高于全样本的 0.295 与非异常时点的 0.221；"
        "异常样本中当日情绪对收益率的 Granger 因果系数均值由全样本的 0.018 升至 0.043，98.50% 的个股情绪影响被放大；"
        "原始情绪指数在 68.50% 的个股上降低了预测精度，而有效情绪指数相对原始情绪具有降噪作用，ES-LSTM 在 54.00% 的个股上优于 S-LSTM。"
        "总体来看，股吧情绪仅在少数时点有效，经过异常时点筛选的有效情绪能够抑制原始情绪中的噪音；但在本文样本中，"
        "加入情绪特征的模型平均而言尚未超越纯量价模型，情绪的预测作用具有明显的个股与行业异质性。")
    p = doc.add_paragraph()
    r = p.add_run("关键词：")
    set_run(r, size=10.5, bold=True, cn="黑体")
    r2 = p.add_run("LSTM；投资者情绪；有效情绪；股价预测；支持向量机；股吧")
    set_run(r2, size=10.5)

    # 1 问题背景
    add_heading(doc, "1 问题背景", 1)
    bg = [
        "股票市场受到上市公司财务状况、经营情况等内部条件以及政策环境、市场情绪等外部条件的共同影响，其价格形成本质上是众多交易者博弈的结果，交易群体行为的不确定性是股票价格难以预测的根本原因之一，而情绪正是影响投资者行为的关键因素。传统金融理论以有效市场假说（EMH）为代表，认为理性投资者能够基于全部信息进行套利，使价格围绕均衡价格波动；行为金融研究则指出，现实中的投资者既非完全理性，也非彼此独立，情绪的扩散与一致信念的形成会推动资产价格偏离其基础价值。国内多项实证研究表明，我国股票市场尚未达到弱式有效，投资者情绪的波动会对股票收益率及其波动产生显著冲击，社会互动还会加速情绪传染并放大非理性定价。",
        "随着互联网财经平台的发展，投资者可以实时在股吧、论坛等网络空间发表观点、宣泄情绪，同时也在阅读他人信息的过程中受到影响。这类由投资者主动生成的海量文本数据能够较为直接地反映市场参与者的关注与情绪，为度量投资者情绪提供了新的来源。已有研究从雅虎财经论坛、Twitter、东方财富股吧等平台提取文本信息构建情绪指数，发现情绪对股票收益与波动具有一定的预测能力；近年来，情感分析与深度学习相结合的预测方法不断出现，将情绪特征引入改进的递归神经网络、经验模态分解结合 LSTM 等模型，在指数预测上取得了优于传统模型的效果。",
        "梳理已有文献可以发现两方面不足：其一，现有研究多以股票指数为预测对象，针对个股层面的分析相对不足，而不同个股的投资者结构与情绪敏感度差异较大；其二，研究通常从整体层面论证情绪特征是否有用，较少区分情绪在不同时点的有效性差异。事实上，并非所有情绪都能引发群体一致行为，能够克服情绪影响或无法形成共同信念的普通情绪对股价的影响有限；反过来，若模型在某些时点预测失准，很可能正是因为遗漏了情绪等额外信息。因此，在使用情绪数据进行个股预测时，有必要先识别哪些时点的情绪真正有效，再将经过筛选的有效情绪引入预测模型。",
        "基于上述背景，本文关注三个问题：第一，股吧投资者情绪是否包含对个股收益率与价格的预测信息；第二，在模型预测异常的时点，情绪与股价的关联是否更强；第三，从异常时点中挖掘得到的有效情绪特征，能否改进预测模型，其改进效果在不同板块与行业间是否存在差异。与参考文献依赖金融情绪词典逐条识别帖文情感倾向的做法不同，本文使用的数据已经完成正面、中性、负面的预分类，省略了词典匹配与否定词判断步骤，直接在日度帖子统计层面构建情绪指标；在复刻参考文献 LSTM—SVM 有效情绪挖掘框架的基础上，本文进一步引入 GRU、BiLSTM 等 LSTM 衍生网络作为对比模型，并按上市板块与行业进行分组分析。",
    ]
    for t in bg:
        add_body(doc, t)

    # 2 方法与模型
    add_heading(doc, "2 方法与模型", 1)
    add_heading(doc, "2.1 投资者情绪指数构建", 2)
    add_body(doc, "设第 i 个交易日个股的正向帖子数量为 M_i^pos，负向帖子数量为 M_i^neg，中性帖子数量为 M_i^neu。参照 Antweiler 和 Frank 的情绪指数构建思路，定义当日投资者情绪指数：")
    add_formula(doc, "S_i = ln[(1 + M_i^pos) / (1 + M_i^neg)]", "1")
    add_body(doc, "S_i 取值为正表示当日股吧情绪偏乐观，取值为负表示偏悲观，绝对值越大表示情绪倾向越强。除情绪指数外，本文将正、中、负三类帖子数量以及情绪指数共同作为情绪类特征，用于后续有效情绪识别。")

    add_heading(doc, "2.2 时序预测模型", 2)
    add_body(doc, "循环神经网络（RNN）通过隐藏状态保存历史信息并与当前输入共同决定输出，但在长序列训练中存在梯度爆炸与梯度消失问题。LSTM 在 RNN 基础上引入记忆细胞与输入门、遗忘门、输出门三个门控单元，通过门控控制信息的保留、遗忘与输出，缓解了长程梯度衰减问题。给定时间步输入 X_t 与上一时刻隐藏状态 H_{t-1}，LSTM 的门控与细胞状态更新可表示为：")
    for f, num in [
        ("I_t = σ(X_t W_xi + H_{t-1} W_hi + b_i)", "2"),
        ("F_t = σ(X_t W_xf + H_{t-1} W_hf + b_f)", "3"),
        ("O_t = σ(X_t W_xo + H_{t-1} W_ho + b_o)", "4"),
        ("C~_t = tanh(X_t W_xc + H_{t-1} W_hc + b_c)", "5"),
        ("C_t = F_t ⊙ C_{t-1} + I_t ⊙ C~_t,  H_t = O_t ⊙ tanh(C_t)", "6"),
    ]:
        add_formula(doc, f, num)
    add_body(doc, "其中 σ 为 sigmoid 激活函数，⊙ 为按元素相乘。作为 LSTM 的衍生结构，GRU 将遗忘门与输入门合并为更新门，并引入重置门控制候选状态的计算，在参数更少的情况下保留了门控机制的优点；BiLSTM 则沿前向与后向两个方向编码序列，同时利用上文与下文信息。本文统一采用“输入层—循环层—全连接层—输出层”的网络结构，以过去 7 个交易日的特征序列预测下一交易日的收益率，再依据前一交易日收盘价还原预测收盘价，用于模型评估。")

    add_heading(doc, "2.3 模型异常时点提取", 2)
    add_body(doc, "基础预测模型仅使用量价类特征，不包含情绪信息。在训练集上拟合基础模型后，计算第 i 个交易日的拟合残差与相对误差：")
    add_formula(doc, "res_i = real_i - gen_i,  δ_i = (real_i - gen_i) / real_i", "7")
    add_body(doc, "参照参考文献的做法，设定相对误差阈值 k，当 |δ_i| > k 时判定该时点为模型异常时点，记 abn_i = 1，否则记 abn_i = 0。考虑到不同个股价格水平存在差异、固定 3% 阈值对低价股偏严，本文取固定阈值 k=3% 与训练集相对误差 80% 分位数两者中的较大者作为自适应判定标准，使异常时点约占训练样本的 20%。模型异常时点意味着现有量价信息不足以解释价格变动，可能遗漏了情绪等额外信息，从而为缩小有效情绪的考察范围提供依据。")

    add_heading(doc, "2.4 基于 SVM 的有效情绪识别", 2)
    add_body(doc, "支持向量机（SVM）通过在样本空间中寻找最大间隔超平面实现分类，借助核函数可以将低维特征映射到高维空间以处理非线性分类问题。RBF 核函数形式为：")
    add_formula(doc, "K(x, x') = exp[-||x - x'||^2 / (2σ^2)]", "8")
    add_body(doc, "本文以正、中、负帖子数量与情绪指数 [M_pos, M_neu, M_neg, S] 为特征，以模型是否异常 abn_i 为标签，训练 RBF 核 SVM 分类器 f(·)。对任意交易日，若分类器判定为异常时点，则有效情绪标记 E_i=1，否则 E_i=0。将有效情绪标记与原始情绪指数相乘，得到有效情绪指数：")
    add_formula(doc, "ES_i = E_i · S_i", "9")
    add_body(doc, "有效情绪指数在时间维度上剔除了情绪不起作用的时点，仅保留模型更可能受情绪驱动的交易日情绪信号，以期提高情绪特征的信息含量。")

    add_heading(doc, "2.5 瞬时 Granger 因果检验", 2)
    add_body(doc, "为比较全样本与异常样本中当日情绪对收益率的影响强度，本文构建滞后两阶的瞬时 Granger 因果检验模型：")
    add_formula(doc, "chg_i = α_0 + β_0 S_i + β_1 S_{i-1} + β_2 S_{i-2} + γ_1 chg_{i-1} + γ_2 chg_{i-2} + ε_i", "10")
    add_body(doc, "其中 chg_i 为第 i 个交易日收益率，S_i 为当日情绪指数。重点关注当日情绪系数 β_0：若异常样本中的 β_0 相对全样本明显放大，则说明异常时点情绪对收益率的驱动作用更强。")

    add_heading(doc, "2.6 模型评价指标", 2)
    add_body(doc, "选取测试集上的均方误差（MSE）、平均绝对误差（MAE）与平均绝对百分比误差（MAPE）作为预测性能评价指标：")
    add_formula(doc, "MSE = (1/n)Σ(y_i - y^_i)^2,  MAE = (1/n)Σ|y_i - y^_i|", "11")
    add_formula(doc, "MAPE = (100%/n)Σ|(y_i - y^_i)/y_i|", "12")
    add_body(doc, "三项指标越小，表示模型预测精度越高。")

    # 3 数据与实验设置
    add_heading(doc, "3 数据与实验设置", 1)
    add_heading(doc, "3.1 数据来源与样本选取", 2)
    add_body(doc, "本文行情数据来自 CNSP 个股日回报率数据库，覆盖 2018—2020 年 A 股个股的开盘价、最高价、最低价、收盘价、日收益率、成交量、成交金额、总市值、换手率等字段；股吧文本统计数据来自 CNSP 上市公司股吧帖子统计（自然日）数据库，字段包括帖子总量、正面帖子量、负面帖子量、中性帖子量、阅读数与评论数，帖文情感倾向已由数据提供方预先分类，本文不再进行词典匹配与否定词处理。")
    add_body(doc, "原始股吧记录共 379.45 万条，覆盖个股 4275 只；行情记录共 275.67 万条，覆盖个股 4269 只。两类数据按股票代码与交易日进行匹配，股吧自然日统计并入对应交易日。样本筛选规则为：个股交易日不少于 480 个、日均发帖量不低于 5 篇、样本期累计收益率非空；满足条件的候选个股共 3555 只。在此基础上，以累计收益率与日均收益率的标准化分值之和作为综合表现评分，按评分由高到低选取前 200 只个股作为最终研究对象。入选个股建模面板共 14.27 万条记录，样本区间为 2018-01-02 至 2020-12-31，每股交易日数介于 488—730 个之间，中位数为 730 个。入选个股的上市板块分布如表 1 所示。")

    add_table_caption(doc, "表 1　入选 200 只个股的板块分布")
    add_table(doc, [
        ["上市板块", "个股数量", "占比"],
        ["沪市主板", "84", "42.00%"],
        ["创业板", "58", "29.00%"],
        ["深市主板（原中小板）", "42", "21.00%"],
        ["深市主板", "16", "8.00%"],
        ["合计", "200", "100.00%"],
    ])

    add_heading(doc, "3.2 变量定义", 2)
    add_body(doc, "模型使用的变量及其含义如表 2 所示。基础量价特征包括开盘价、收盘价、成交量与收益率；情绪特征包括原始情绪指数 S 与有效情绪指数 ES。")
    add_table_caption(doc, "表 2　模型变量及含义")
    add_table(doc, [
        ["变量类别", "变量符号", "含义"],
        ["基础特征", "open_i", "第 i 个交易日开盘价"],
        ["基础特征", "close_i", "第 i 个交易日收盘价"],
        ["基础特征", "volume_i", "第 i 个交易日成交量"],
        ["基础特征", "chg_i", "第 i 个交易日收益率（复权日涨跌幅）"],
        ["情绪特征", "S_i", "第 i 个交易日原始情绪指数"],
        ["情绪特征", "ES_i", "第 i 个交易日有效情绪指数"],
    ])

    add_heading(doc, "3.3 实验设置", 2)
    add_body(doc, "输入序列窗口长度取 7 个交易日；将样本末尾 150 个交易日作为测试集，其余交易日作为训练集，训练集与测试集比例约为 8:2。模型输入特征按训练集均值与标准差进行标准化，目标变量同样按训练集统计量标准化后训练，预测时再反标准化还原为价格口径。循环层隐藏单元数为 24，层数为 1；优化器采用 Adam，学习率为 2×10^-3，权重衰减为 1×10^-4，训练轮数为 150，随机种子固定为 42。实验在 CPU 环境下完成，深度学习框架为 PyTorch，机器学习工具采用 scikit-learn，统计检验采用 statsmodels。")

    add_heading(doc, "3.4 描述性统计", 2)
    add_body(doc, "入选个股日度股吧变量与情绪指数的描述性统计如表 3 所示。样本期内个股日均发帖 59.20 篇，日均评论 67.05 条，日均阅读量约 3.86 万次；情绪指数均值为 0.307，标准差为 0.732，区间为 [-2.996, 3.989]，整体偏乐观，且情绪在时间维度上波动较大。")
    add_table_caption(doc, "表 3　股吧变量与情绪指数描述性统计")
    add_table(doc, [
        ["变量", "均值", "标准差", "最小值", "最大值"],
        ["正面帖子量", "15.810", "32.231", "0", "1551"],
        ["中性帖子量", "30.395", "65.511", "0", "3439"],
        ["负面帖子量", "12.992", "29.562", "0", "1614"],
        ["帖子总量", "59.197", "124.337", "0", "6604"],
        ["评论数", "67.051", "174.537", "0", "10408"],
        ["阅读数", "38576.296", "96802.106", "0", "5093846"],
        ["情绪指数 S", "0.307", "0.732", "-2.996", "3.989"],
    ])

    # 4 实证结果分析
    add_heading(doc, "4 实证结果分析", 1)
    add_heading(doc, "4.1 异常时点的情绪有效性分析", 2)
    add_body(doc, "对训练集全部时点、模型异常时点与非异常时点分别进行情绪指数、收益率与模型相对误差的相关性分析，结果如表 4 所示。")
    add_table_caption(doc, "表 4　分组样本相关性系数")
    add_table(doc, [
        ["样本", "观测数", "情绪指数—收益率", "情绪指数—相对误差", "相对误差—收益率"],
        ["全时点", "109282", "0.295", "-0.044", "0.689"],
        ["异常时点", "21675", "0.479", "-0.091", "0.737"],
        ["非异常时点", "87607", "0.221", "-0.027", "0.641"],
    ])
    add_body(doc, "可以看出，异常时点下情绪指数与收益率的相关系数为 0.479，明显高于全样本的 0.295 与非异常时点的 0.221；异常时点下情绪指数与模型相对误差的相关性也高于其他两组。这说明在模型量价信息解释不足的时点，情绪与股价波动的联系更为紧密，情绪能够为模型补充更多信息，与参考文献的判断一致。")
    add_body(doc, "进一步采用式（10）进行瞬时 Granger 因果检验。200 只个股的当日情绪系数 β_0 均为正值，表明乐观情绪总体上推动股价上行、悲观情绪则相反。全样本 β_0 均值为 0.018，异常样本 β_0 均值升至 0.043；98.50% 的个股在异常样本中的当日情绪系数相对全样本被放大。图 4 给出了各股全样本与异常样本当日情绪系数的对比，异常样本曲线整体位于全样本曲线上方。这说明在模型异常时点，投资者更倾向于依据情绪做出交易决策，情绪对价格的驱动幅度更大，此时情绪相较正常时点更为有效。")
    add_figure(doc, "fig3_corr_heatmap.png", "图 3　分组样本相关性系数热力图")
    add_figure(doc, "fig4_granger.png", "图 4　各股全样本与异常样本当日情绪 Granger 系数对比")

    add_heading(doc, "4.2 预测模型性能对比", 2)
    add_body(doc, "在 200 只个股上分别训练基础 LSTM、加入原始情绪指数的 S-LSTM 与加入有效情绪指数的 ES-LSTM，测试集平均性能如表 5 所示。")
    add_table_caption(doc, "表 5　三类 LSTM 模型测试集平均性能对比")
    add_table(doc, [
        ["模型", "MSE", "MAE", "MAPE(%)"],
        ["LSTM（基础）", "33.075", "2.784", "3.830"],
        ["S-LSTM（加入原始情绪 S）", "47.059", "3.211", "4.370"],
        ["ES-LSTM（加入有效情绪 ES）", "43.100", "3.138", "4.222"],
    ])
    add_body(doc, "从平均指标看，S-LSTM 的三项误差均高于基础 LSTM，MAPE 平均恶化约 17.21%；ES-LSTM 介于两者之间，其 MAPE 相对 S-LSTM 有所改善。以个股为单位统计胜率：ES-LSTM 优于基础 LSTM 的个股占 33.00%，ES-LSTM 优于 S-LSTM 的个股占 54.00%，而 S-LSTM 劣于基础 LSTM 的个股占 68.50%。这一结果表明，股吧原始情绪中包含较多噪音，不加筛选地引入情绪特征会在多数个股上干扰模型训练、降低预测精度；经过异常时点与 SVM 双重筛选的有效情绪指数相对原始情绪具有明显降噪作用，ES-LSTM 在半数以上个股中优于 S-LSTM。但就平均水平而言，ES-LSTM 尚未超越纯量价基础 LSTM，说明在本文样本中情绪特征的边际预测贡献总体有限。")
    add_body(doc, "为检验结论对网络结构的敏感性，本文还在基础特征与有效情绪特征下分别训练 GRU 与 BiLSTM，与 LSTM 进行对比，平均 MAPE 如表 6 所示。")
    add_table_caption(doc, "表 6　不同循环网络结构下的平均 MAPE（%）")
    add_table(doc, [
        ["网络结构", "基础特征", "加入有效情绪 ES"],
        ["LSTM", "3.830", "4.222"],
        ["GRU", "3.694", "3.766"],
        ["BiLSTM", "4.275", "4.514"],
    ])
    add_body(doc, "GRU 在基础特征下取得了最低的 MAPE，参数效率较好；各网络结构在加入有效情绪后误差均有不同程度上升，与 LSTM 主对比的结论一致。图 1 以宁德时代（300750）为例展示了测试集收盘价的真实值与三类模型预测值的拟合情况，基础 LSTM 对价格趋势的跟踪最为贴近，S-LSTM 预测偏滞后，ES-LSTM 介于两者之间。图 2 给出了 200 只个股测试集 MAPE 的分布对比。")
    add_figure(doc, "fig1_sample_fit.png", "图 1　宁德时代（300750）测试集收盘价预测对比")
    add_figure(doc, "fig2_mape_stocks.png", "图 2　200 只个股测试集 MAPE 对比")

    add_heading(doc, "4.3 分组异质性分析", 2)
    add_body(doc, "按上市板块分组统计三类模型的平均 MAPE，如图 5 所示。各板块中 ES-LSTM 的 MAPE 均低于 S-LSTM，再次说明有效情绪筛选能够缓解原始情绪的噪音干扰；相比之下，创业板个股加入情绪后误差上升幅度最大，沪市主板相对较小，这可能与不同板块个股的投资者结构、关注度与题材属性有关。")
    add_figure(doc, "fig5_board_mape.png", "图 5　分板块三类模型平均 MAPE")
    add_body(doc, "在行业分组方面，受公开行情接口访问频率限制，部分个股行业字段缺失，行业结论仅作补充参考。在已有行业归属的个股中，化学制品、白酒Ⅱ、电子化学品Ⅱ、饮料乳品、军工电子Ⅱ等组别加入有效情绪后 MAPE 出现不同程度下降；而电池、物流、食品加工、工程机械、休闲食品等组别改进不明显，甚至为负。由于多数行业在样本中仅包含一两只个股，组内估计噪音较大，行业层面的情绪有效性差异仍需更大样本进一步验证。")

    add_heading(doc, "4.4 结果讨论", 2)
    add_body(doc, "本文结果与参考文献既有一致之处，也存在差异。一致之处在于：模型异常时点的情绪与收益率关联更强，异常样本中情绪对收益率的驱动系数被放大；有效情绪筛选相对原始情绪具有降噪作用。差异之处在于：参考文献在低碳主题指数成分股样本中发现 ES-LSTM 全面优于基础 LSTM，而本文 2018—2020 年全市场 200 只个股样本中，加入情绪特征的模型平均尚未跑赢纯量价模型。可能的原因包括：样本行业构成不同，主题成分股投资者更容易围绕共同话题形成一致信念；个股投资者结构与股吧活跃度存在差异；股吧帖文本身的信息含量受水军、重复发帖与情绪宣泄类噪音影响；此外，本文基础模型已包含收益率、成交量等量价信息，情绪的边际信息空间被压缩。")
    add_body(doc, "本文仍存在以下不足：一是情绪指标基于帖子数量统计，未使用帖文文本层面的深度学习情感表征；二是 SVM 输出的有效情绪标记依赖黑箱分类器，缺乏可解释性，有效情绪发挥作用的微观机制有待进一步研究；三是行业分类字段受外部接口限制部分缺失，未能开展严格的行业对照；四是模型未引入市值、换手率、估值等控制变量，情绪与其他因子的交互作用有待考察。")

    # 5 结论
    add_heading(doc, "5 结论", 1)
    for t in [
        "本文基于 A 股 200 只个股 2018—2020 年的股吧帖文统计与日度行情数据，复刻并拓展了基于 LSTM 的投资者有效情绪挖掘框架，主要得到以下结论：",
        "第一，股吧投资者情绪与个股收益率总体正相关，但情绪的有效性在不同时点存在明显差异。模型异常时点下情绪与收益率的相关性高于全样本与非异常时点，异常样本中当日情绪对收益率的 Granger 系数均值由 0.018 升至 0.043，绝大多数个股的情绪影响在异常时点被放大。",
        "第二，原始股吧情绪包含较多噪音，不加筛选地将情绪指数引入预测模型会在多数个股上降低精度；基于异常时点与 RBF-SVM 识别得到的有效情绪指数能够剔除无效时点的情绪信号，相对原始情绪起到降噪作用，ES-LSTM 在半数以上个股中优于 S-LSTM。",
        "第三，情绪特征对股价预测的改进效果具有显著异质性，不同上市板块与行业之间存在差异；在本文样本中，加入情绪特征的模型平均而言尚未超越纯量价模型，情绪能否提升预测精度依赖于个股属性与所处行业。",
        "后续研究可从以下方向展开：引入预训练语言模型提取帖文深层情感表征；将有效情绪与规模、价值、动量等多因子信息融合建模；在更长样本与不同市场环境下检验有效情绪挖掘方法的稳健性；并进一步考察情绪从网络互动到群体一致行为再到价格偏离的传导机制。",
    ]:
        add_body(doc, t)

    # 参考文献
    add_heading(doc, "参考文献", 1)
    refs = [
        "[1] Malkiel B G, Fama E F. Efficient capital markets: A review of theory and empirical work[J]. The Journal of Finance, 1970, 25(2): 383-417.",
        "[2] 王美今, 孙建军. 中国股市收益、收益波动与投资者情绪[J]. 经济研究, 2004, 39(10): 75-83.",
        "[3] 文凤华, 肖金利, 黄创霞, 等. 投资者情绪特征对股票价格行为的影响研究[J]. 管理科学学报, 2014, 17(3): 60-69.",
        "[4] 罗衎, 王春峰, 房振明. 社会互动, 投资者情绪传染与资产泡沫——基于股票论坛发帖的实证研究[J]. 运筹与管理, 2018, 27(2): 124-132.",
        "[5] Antweiler W, Frank M Z. Is all that talk just noise? The information content of Internet stock message boards[J]. The Journal of Finance, 2004, 59(3): 1259-1294.",
        "[6] Bollen J, Mao H, Zeng X. Twitter mood predicts the stock market[J]. Journal of Computational Science, 2011, 2(1): 1-8.",
        "[7] 段江娇, 刘红忠, 曾剑平. 中国股票网络论坛的信息含量分析[J]. 金融研究, 2017(10): 178-192.",
        "[8] 尹海员, 寇文娟. 基于朴素贝叶斯法的投资者情绪度量及其对股票特质风险的影响[J]. 中国管理科学, 2024, 32(4): 38-47.",
        "[9] 王娜, 贺毅岳, 刘磊. 股市投资者情绪指数构建及其有效性研究——基于东方财富股吧帖文的情感分析[J]. 价格理论与实践, 2022(11): 146-151.",
        "[10] 于孝建, 刘国鹏, 刘建林, 等. 基于 LSTM 网络和文本情感分析的股票指数预测[J]. 中国管理科学, 2024, 32(8): 25-35.",
        "[11] Baker M, Wurgler J. Investor sentiment and the cross-section of stock returns[J]. The Journal of Finance, 2006, 61(4): 1645-1680.",
        "[12] 姚加权, 冯绪, 王赞钧, 等. 语调、情绪及市场影响: 基于金融情绪词典[J]. 管理科学学报, 2021, 24(5): 26-46.",
        "[13] 欧阳红兵, 黄亢, 闫洪举. 基于 LSTM 神经网络的金融时间序列预测[J]. 中国管理科学, 2020, 28(4): 27-35.",
        "[14] Ma Q. Comparison of ARIMA, ANN and LSTM for stock price prediction[J]. E3S Web of Conferences, 2020, 218: 01026.",
        "[15] 部慧, 解峥, 李佳鸿, 等. 基于股评的投资者情绪对股票市场的影响[J]. 管理科学学报, 2018, 21(4): 86-101.",
        "[16] Cho K, van Merriënboer B, Gulcehre C, et al. Learning phrase representations using RNN encoder-decoder for statistical machine translation[C]//Proceedings of the 2014 Conference on Empirical Methods in Natural Language Processing (EMNLP). Doha: ACL, 2014: 1724-1734.",
        "[17] Schuster M, Paliwal K K. Bidirectional recurrent neural networks[J]. IEEE Transactions on Signal Processing, 1997, 45(11): 2673-2681.",
        "[18] 陈晓红, 汪旭航. 基于 LSTM 神经网络的股票市场投资者有效情绪挖掘[J/OL]. 中国管理科学, 2026, 34(11): 23-32. DOI: 10.16381/j.cnki.issn1003-207x.2023.2004.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.left_indent = Pt(21)
        p.paragraph_format.first_line_indent = Pt(-21)
        r = p.add_run(ref)
        set_run(r, size=9, cn="宋体")

    out = os.path.join(config.ROOT, "论文初稿.docx")
    doc.save(out)
    print("已保存:", out)


if __name__ == "__main__":
    main()
