from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

OUT = Path(__file__).resolve().parent / "OCR_News_Classifier_项目汇报.pptx"
prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

BG = RGBColor(10, 15, 28)
PANEL = RGBColor(20, 28, 46)
PANEL2 = RGBColor(25, 36, 58)
WHITE = RGBColor(244, 247, 251)
MUTED = RGBColor(166, 178, 199)
BLUE = RGBColor(91, 140, 255)
TEAL = RGBColor(37, 194, 160)
AMBER = RGBColor(245, 185, 66)
PURPLE = RGBColor(171, 132, 255)
RED = RGBColor(255, 112, 112)
LINE = RGBColor(55, 70, 96)
FONT = "Microsoft YaHei"


def run(p, text, size=16, color=WHITE, bold=False):
    r = p.add_run(); r.text = text
    r.font.name = FONT; r.font.size = Pt(size); r.font.bold = bold
    r.font.color.rgb = color


def text(slide, s, x, y, w, h, size=16, color=WHITE, bold=False,
         align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, margin=0, spacing=1.05):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = valign
    for i, line in enumerate(str(s).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.line_spacing = spacing
        run(p, line, size=size, color=color, bold=bold)
    return box


def shape(slide, kind, x, y, w, h, fill=PANEL, line=None):
    sh = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None: sh.line.fill.background()
    else: sh.line.color.rgb = line; sh.line.width = Pt(1)
    return sh


def header(slide, tag, title, sub=None, num=None):
    slide.background.fill.solid(); slide.background.fill.fore_color.rgb = BG
    shape(slide, MSO_SHAPE.RECTANGLE, 0, 0, 13.333, 0.08, BLUE)
    text(slide, tag.upper(), .65, .42, 6, .25, 10, TEAL, True)
    text(slide, title, .65, .72, 12, .58, 29, WHITE, True)
    shape(slide, MSO_SHAPE.RECTANGLE, .65, 1.44, 1.05, .05, BLUE)
    if sub: text(slide, sub, .65, 1.62, 11.8, .42, 13, MUTED)
    if num: text(slide, f"{num:02d}", 12.15, 7.03, .55, .2, 9, MUTED, align=PP_ALIGN.RIGHT)
    text(slide, "OCR NEWS CLASSIFIER", .65, 7.08, 3, .16, 8, MUTED)


def bullets(slide, items, x, y, w, h, size=14, color=MUTED, gap=7):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap); p.line_spacing = 1.05
        run(p, "•  " + item, size=size, color=color)
    return box


def pill(slide, s, x, y, w, color=BLUE):
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, .34, color)
    text(slide, s, x, y + .05, w, .2, 10, WHITE, True, PP_ALIGN.CENTER)


def card(slide, title, body, x, y, w, h, accent=BLUE, size=14):
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, PANEL, LINE)
    shape(slide, MSO_SHAPE.RECTANGLE, x, y, .08, h, accent)
    text(slide, title, x + .25, y + .18, w - .4, .3, 16, WHITE, True)
    text(slide, body, x + .25, y + .67, w - .45, h - .8, size, MUTED, spacing=1.1)


def metric(slide, val, label, x, y, w=2.1, accent=TEAL):
    shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, 1.05, PANEL2, LINE)
    value_size = 16 if w < 1.2 else 23
    text(slide, val, x + .12, y + .1, w - .18, .42, value_size, accent, True)
    text(slide, label, x + .12, y + .65, w - .18, .22, 10, MUTED)


def arrow(slide, x, y, color=BLUE):
    shape(slide, MSO_SHAPE.RIGHT_ARROW, x, y, .3, .18, color)


# 1. Cover
s = prs.slides.add_slide(prs.slide_layouts[6])
s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
shape(s, MSO_SHAPE.RECTANGLE, 0, 0, .12, 7.5, BLUE)
shape(s, MSO_SHAPE.OVAL, 9.7, -.8, 4.8, 4.8, RGBColor(17, 25, 44))
shape(s, MSO_SHAPE.OVAL, 10.6, .5, 3.0, 3.0, RGBColor(20, 31, 53))
text(s, "COURSE PROJECT / 2026", .8, .75, 5, .3, 10, TEAL, True)
text(s, "拍照识别 +\n多语言新闻分类系统", .8, 1.55, 8, 1.55, 37, WHITE, True, spacing=1.05)
text(s, "OCR · 文本清洗 · 翻译 · TextCNN · Streamlit", .82, 3.28, 8.3, .4, 18, MUTED)
for i, (label, color) in enumerate([("图像输入", BLUE), ("多语言 OCR", TEAL), ("深度分类", AMBER)]):
    pill(s, label, .82 + i * 1.62, 4.0, 1.45, color)
text(s, "在线体验", .82, 5.02, 1.2, .25, 10, MUTED, True)
text(s, "https://ocr-news-classifier-krxnlyyhh6tfsvbhvoks8k.streamlit.app/", .82, 5.32, 8.4, .4, 12, BLUE, True)
text(s, "课程大作业 · 项目汇报", .82, 6.35, 4, .3, 12, MUTED)
for i, (val, lab, color) in enumerate([("4", "语言", BLUE), ("10", "类别", TEAL), ("80.4%", "准确率", AMBER)]):
    metric(s, val, lab, 9.35 + i * 1.12, 5.0, .98, color)

# 2. Motivation
s = prs.slides.add_slide(prs.slide_layouts[6])
header(s, "01 / PROJECT THINKING", "选题思路：从“看得见”到“分得清”", "新闻截图传播广、语言多、人工整理成本高，OCR 与文本分类需要形成完整闭环。", 2)
card(s, "信息以图片传播", "新闻、评论和社交内容常以截图出现，直接复制文本困难。", .7, 2.2, 3.8, 1.5, BLUE)
card(s, "多语言内容增多", "中、英、日、韩混合出现，单语 OCR 难以覆盖。", 4.75, 2.2, 3.8, 1.5, TEAL)
card(s, "OCR 不等于分类", "识别只是第一步，还需要清洗、标题提取和分类。", 8.8, 2.2, 3.8, 1.5, AMBER)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, .7, 4.35, 11.9, 1.35, PANEL2, LINE)
text(s, "项目目标", 1.0, 4.62, 1.2, .3, 17, WHITE, True)
text(s, "构建“上传图片 → 多语言识别 → 文本处理 → 自动分类 → 结果管理”的可运行系统。", 2.2, 4.58, 9.5, .45, 17, WHITE)
text(s, "端到端  /  可交互  /  可解释  /  可复现  /  可导出", 2.2, 5.2, 8.5, .3, 12, TEAL, True)

# 3. Architecture
s = prs.slides.add_slide(prs.slide_layouts[6])
header(s, "02 / SYSTEM DESIGN", "总体架构：多模型协同的端到端流水线", "检测、识别、处理、分类和管理分层实现，便于替换模型与扩展。", 3)
arch = [("Streamlit UI", "上传 / 编辑", BLUE), ("EasyOCR", "CRAFT + CRNN", TEAL), ("Text Pipeline", "清洗 / 翻译", AMBER), ("TextCNN", "10 类分类", PURPLE), ("History", "记录 / 导出", RED)]
for i, (title, body, color) in enumerate(arch):
    x = .55 + i * 2.57
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, 2.35, 2.18, 1.15, PANEL, color)
    text(s, title, x + .15, 2.58, 1.9, .28, 14, WHITE, True, PP_ALIGN.CENTER)
    text(s, body, x + .15, 3.0, 1.9, .23, 10, MUTED, align=PP_ALIGN.CENTER)
    if i < 4: arrow(s, x + 2.28, 2.83, color)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 1.3, 4.25, 10.7, 1.35, PANEL2, LINE)
text(s, "多语言编排", 1.6, 4.56, 1.6, .3, 15, WHITE, True)
text(s, "ch_sim + en   |   ko + en   |   ja + en   →   IoU 合并，保留高置信度结果", 3.25, 4.52, 8.2, .45, 14, TEAL, True)
text(s, "部署：Streamlit Community Cloud  ·  CPU PyTorch  ·  项目内模型目录", 1.6, 5.95, 9.8, .3, 12, MUTED)

# 4. Data
s = prs.slides.add_slide(prs.slide_layouts[6])
header(s, "03 / DATA PROCESSING", "数据处理：平衡数据 + 字符级建模", "使用 THUCNews 公开镜像构建 10 类平衡子集，降低类别偏差。", 4)
for i, (val, lab, color) in enumerate([("10,000", "训练样本", BLUE), ("10", "新闻类别", TEAL), ("1,000", "每类样本", AMBER), ("2,787", "字符词表", PURPLE)]):
    metric(s, val, lab, .72 + i * 2.55, 2.2, 2.15, color)
text(s, "类别：体育 · 娱乐 · 房产 · 教育 · 时政 · 游戏 · 社会 · 科技 · 股票 · 财经", .8, 3.72, 11.7, .3, 13, WHITE)
steps = ["原始 TXT", "标签映射", "CSV 清洗", "分层划分", "字符编码", "固定长度"]
for i, item in enumerate(steps):
    x = .72 + i * 2.02
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, 4.7, 1.55, .72, PANEL2, LINE)
    text(s, item, x + .1, 4.92, 1.35, .22, 11, WHITE, align=PP_ALIGN.CENTER)
    if i < 5: arrow(s, x + 1.62, 4.96, TEAL)
text(s, "80% / 10% / 10% 分层划分   ·   max_len = 256   ·   仅用训练集构建词表，避免数据泄漏", .8, 6.0, 11.7, .3, 12, MUTED, align=PP_ALIGN.CENTER)

# 5. OCR
s = prs.slides.add_slide(prs.slide_layouts[6])
header(s, "04 / OCR ENGINE", "OCR 技术：CRAFT 检测 + CRNN-CTC 识别", "EasyOCR 负责“文字在哪里”和“文字是什么”，项目增加多语言编排与融合。", 5)
card(s, "CRAFT 检测器", "VGG16-BN 多尺度特征\nU-Net 式特征融合\nRegion Score + Affinity Score\n输出文本框 / 多边形", .65, 2.15, 5.6, 2.45, BLUE, 13)
card(s, "CRNN 识别器", "CNN 提取视觉特征\n沿宽度方向形成序列\n两层 BiLSTM 建模上下文\nCTC 解码变长字符序列", 6.55, 2.15, 6.1, 2.45, TEAL, 13)
text(s, "多语言模型组", .9, 4.98, 2.1, .3, 15, WHITE, True)
for i, (label, color) in enumerate([("中文 + 英文", BLUE), ("韩文 + 英文", TEAL), ("日文 + 英文", AMBER)]):
    pill(s, label, 2.75 + i * 2.55, 4.93, 1.9, color)
text(s, "多模型结果按文本框 IoU 去重，同一区域优先保留置信度更高的文字。", .9, 5.65, 11.5, .3, 13, MUTED)

# 6. TextCNN
s = prs.slides.add_slide(prs.slide_layouts[6])
header(s, "05 / CLASSIFIER", "分类模型：TextCNN 捕捉局部关键词特征", "对新闻标题这类短文本，TextCNN 训练快、推理快，适合 CPU 部署。", 6)
blocks = [("字符 ID", "输入序列"), ("Embedding", "128 维"), ("Conv1D", "k = 2/3/4"), ("Max Pool", "全局池化"), ("Linear", "10 类 Softmax")]
for i, (title, body) in enumerate(blocks):
    x = .55 + i * 2.58
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, 2.35, 2.05, 1.1, PANEL, [BLUE, TEAL, AMBER, PURPLE, RED][i])
    text(s, title, x + .12, 2.58, 1.8, .28, 15, WHITE, True, PP_ALIGN.CENTER)
    text(s, body, x + .12, 2.98, 1.8, .22, 10, MUTED, align=PP_ALIGN.CENTER)
    if i < 4: arrow(s, x + 2.12, 2.82, BLUE)
for i, (val, lab, color) in enumerate([("128", "Embedding", BLUE), ("128×3", "卷积通道", TEAL), ("0.5", "Dropout", AMBER), ("10", "类别", RED)]):
    metric(s, val, lab, .8 + i * 3.0, 4.35, 2.1, color)
text(s, "选择理由：轻量、可并行、适合短文本、CPU 环境可训练与推理。", .8, 6.0, 11.7, .3, 13, TEAL, True, align=PP_ALIGN.CENTER)

# 7. Training
s = prs.slides.add_slide(prs.slide_layouts[6])
header(s, "06 / TRAINING", "训练与评估：可复现、可保存、可推理", "使用分层划分和验证集 Macro-F1 选择最佳模型，测试集只做最终评估。", 7)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, .65, 2.15, 5.75, 4.35, PANEL, LINE)
text(s, "训练流程", .95, 2.4, 1.4, .3, 17, WHITE, True)
bullets(s, ["读取 CSV 并清洗文本", "标签编码与分层划分", "训练集构建字符词表", "DataLoader 批处理", "AdamW + CrossEntropy", "保存验证集最佳模型"], .95, 2.92, 4.9, 2.7, 13, gap=8)
metric(s, "80.40%", "测试集 Accuracy", 6.9, 2.2, 2.65, TEAL)
metric(s, "80.51%", "测试集 Macro-F1", 9.82, 2.2, 2.65, BLUE)
configs = [("8", "训练轮数"), ("64", "Batch size"), ("1e-3", "学习率"), ("256", "最大长度")]
for i, (val, lab) in enumerate(configs):
    x = 6.9 + (i % 2) * 2.82; y = 3.8 + (i // 2) * 1.12
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, 2.5, .88, PANEL2, LINE)
    text(s, val, x + .18, y + .1, 1.1, .28, 18, AMBER, True)
    text(s, lab, x + .18, y + .52, 1.8, .2, 10, MUTED)
text(s, "checkpoint：state_dict + vocab + labels + max_len + config + metrics", 6.9, 6.12, 5.8, .25, 10, MUTED)

# 8. Application
s = prs.slides.add_slide(prs.slide_layouts[6])
header(s, "07 / APPLICATION", "系统实现：面向真实使用的交互设计", "Streamlit 将 OCR、文本处理、分类、历史记录和导出整合在同一页面。", 8)
# mock UI
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, .65, 2.15, 6.3, 4.15, RGBColor(236,239,244), LINE)
shape(s, MSO_SHAPE.RECTANGLE, .65, 2.15, 1.5, 4.15, RGBColor(220,226,236))
text(s, "设置", .85, 2.45, .7, .25, 12, RGBColor(35,45,60), True)
for i, lab in enumerate(["语言选择", "置信度", "分类模型", "历史记录"]):
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, .82, 2.94 + i * .58, 1.15, .34, RGBColor(246,248,251), RGBColor(180,190,205))
    text(s, lab, .9, 3.01 + i * .58, .95, .16, 8, RGBColor(80,95,115))
text(s, "OCR 识别结果", 2.45, 2.45, 2.2, .28, 12, RGBColor(35,45,60), True)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 2.45, 2.88, 4.1, 1.55, WHITE, RGBColor(180,190,205))
text(s, "上传截图\n\n文本可编辑、清洗、翻译", 2.7, 3.18, 3.5, .75, 11, RGBColor(80,95,115))
for i, lab in enumerate(["翻译成中文", "翻译成英文"]):
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 2.45 + i * 2.05, 4.67, 1.85, .38, RGBColor(246,248,251), RGBColor(180,190,205))
    text(s, lab, 2.5 + i * 2.05, 4.75, 1.75, .16, 8, RGBColor(50,65,85), align=PP_ALIGN.CENTER)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 2.45, 5.25, 4.1, .45, RGBColor(194,60,70))
text(s, "开始分类", 2.45, 5.35, 4.1, .17, 11, WHITE, True, align=PP_ALIGN.CENTER)
features = [("多语言 OCR", "中 / 韩 / 英 / 日"), ("一键清洗", "去除噪声"), ("仅标题分类", "自动跳过状态栏"), ("翻译", "中文 ↔ 英文"), ("历史记录", "持久化保存"), ("导出", "CSV / Excel")]
for i, (title, body) in enumerate(features):
    x = 7.3 + (i % 2) * 2.85; y = 2.15 + (i // 2) * 1.25
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, 2.55, .95, PANEL, LINE)
    text(s, title, x + .18, y + .16, 2.15, .25, 13, WHITE, True)
    text(s, body, x + .18, y + .51, 2.15, .2, 9, MUTED)

# 9. Results
s = prs.slides.add_slide(prs.slide_layouts[6])
header(s, "08 / RESULTS", "成果展示：真实 OCR、真实模型、在线 Demo", "截图文字由 EasyOCR 实际识别，分类结果来自已训练 TextCNN。", 9)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, .65, 2.2, 4.4, 3.55, PANEL, LINE)
text(s, "OCR 实际输出", .95, 2.45, 1.9, .28, 15, TEAL, True)
text(s, "第 6步: 用一张图片测试 OCR", .95, 2.98, 3.55, .38, 16, WHITE, True)
text(s, "平均置信度", .95, 3.72, 1.2, .22, 10, MUTED)
text(s, "62.17%", .95, 4.0, 1.7, .42, 25, AMBER, True)
text(s, "OCR 把图片变成可编辑文本", .95, 4.82, 3.7, .24, 11, MUTED)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 5.35, 2.2, 7.2, 3.55, PANEL, LINE)
text(s, "分类样例", 5.65, 2.45, 1.5, .28, 15, BLUE, True)
rows = [("国足在世界杯预选赛中取得胜利", "体育", "97.53%"), ("某款新游戏正式上线", "游戏", "99.84%"), ("高校发布最新招生政策", "教育", "96.79%"), ("人工智能芯片取得新突破", "科技", "78.21%")]
y = 2.98
for i, row in enumerate(rows):
    if i % 2 == 0: shape(s, MSO_SHAPE.RECTANGLE, 5.6, y - .08, 6.55, .52, PANEL2)
    text(s, row[0], 5.72, y, 4.2, .26, 11, WHITE)
    text(s, row[1], 10.05, y, .9, .26, 11, TEAL, True)
    text(s, row[2], 11.15, y, .85, .26, 11, AMBER, True, PP_ALIGN.RIGHT)
    y += .62
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, .65, 6.02, 11.9, .62, PANEL2, LINE)
text(s, "在线 Demo：ocr-news-classifier-krxnlyyhh6tfsvbhvoks8k.streamlit.app", .95, 6.2, 11.2, .22, 11, BLUE, True, align=PP_ALIGN.CENTER)

# 10. Highlights
s = prs.slides.add_slide(prs.slide_layouts[6])
header(s, "09 / HIGHLIGHTS", "项目亮点与工程难点", "不是单点模型实验，而是把多个模型和真实工程问题组合成可交付系统。", 10)
card(s, "多语言模型编排", "中、日、韩不能共用 Reader，拆成语言组并做 IoU 去重。", .68, 2.2, 5.9, 1.55, BLUE)
card(s, "OCR 鲁棒性", "OpenCV 无法读取中文路径，改为读取图片字节后交给 EasyOCR。", 6.75, 2.2, 5.9, 1.55, TEAL)
card(s, "从识别到决策", "清洗、标题提取、翻译、TextCNN 分类和 Top-3 概率。", .68, 4.05, 5.9, 1.55, AMBER)
card(s, "结果可追溯", "历史 JSONL 持久化，支持单次/全部导出 CSV 或 Excel。", 6.75, 4.05, 5.9, 1.55, PURPLE)
text(s, "工程价值：可运行  /  可解释  /  可复现  /  可扩展", .8, 6.15, 11.8, .28, 15, WHITE, True, align=PP_ALIGN.CENTER)

# 11. Member roles
s = prs.slides.add_slide(prs.slide_layouts[6])
header(s, "10 / TEAM", "成员分工（待填写）", "可直接在 PowerPoint 中补充姓名、负责模块、具体贡献和工作量占比。", 11)
table_shape = s.shapes.add_table(5, 4, Inches(.75), Inches(2.2), Inches(11.8), Inches(2.9))
table = table_shape.table
for j, h in enumerate(["姓名", "负责模块", "主要贡献", "工作量"]):
    cell = table.cell(0, j); cell.text = h; cell.fill.solid(); cell.fill.fore_color.rgb = PANEL2
    for p in cell.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs: r.font.name = FONT; r.font.size = Pt(13); r.font.bold = True; r.font.color.rgb = WHITE
for i in range(1, 5):
    for j in range(4):
        cell = table.cell(i, j); cell.text = ""; cell.fill.solid(); cell.fill.fore_color.rgb = PANEL
text(s, "建议填写：数据与预处理 / OCR 与多语言 / TextCNN 训练 / Streamlit 与部署 / 测试与文档", .8, 5.55, 11.7, .3, 13, TEAL, True)
text(s, "如果成员超过 4 人，可以复制表格行。", .8, 6.12, 11.5, .25, 10, MUTED)

# 12. Summary
s = prs.slides.add_slide(prs.slide_layouts[6])
header(s, "11 / SUMMARY", "总结：从模型实验到在线系统", "项目已完成核心闭环，并部署到公开在线地址。", 12)
cols = [("已完成", ["多语言 OCR", "清洗 / 翻译 / 标题", "TextCNN 训练与推理", "历史记录与导出"], BLUE), ("成果", ["10,000 条平衡数据", "80.40% Accuracy", "80.51% Macro-F1", "在线 Streamlit Demo"], TEAL), ("下一步", ["BERT 对比实验", "批量图片处理", "混淆矩阵与错误分析", "本地离线翻译"], AMBER)]
for i, (title, items, color) in enumerate(cols):
    x = .65 + i * 4.2
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, 2.2, 3.8, 3.55, PANEL, color)
    text(s, title, x + .3, 2.47, 2.8, .35, 18, color, True)
    bullets(s, items, x + .3, 3.05, 3.15, 2.25, 13, gap=9)
shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, .65, 6.02, 11.95, .72, PANEL2, LINE)
text(s, "GitHub: github.com/jiangsheng-dev/ocr-news-classifier", .9, 6.24, 5.8, .22, 10, WHITE)
text(s, "Demo: ocr-news-classifier-krxnlyyhh6tfsvbhvoks8k.streamlit.app", 6.55, 6.24, 5.8, .22, 10, TEAL, align=PP_ALIGN.RIGHT)

prs.save(str(OUT))
print(OUT)
print("slides:", len(prs.slides))



