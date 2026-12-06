# OCR News Classifier

## 在线体验

直接打开：

https://ocr-news-classifier-krxnlyyhh6tfsvbhvoks8k.streamlit.app/

> 第一次打开可能需要等待应用唤醒。云端使用轻量 Tesseract OCR，本地开发使用 EasyOCR。

## 项目简介

一个“图片 OCR + 多语言处理 + 中文新闻分类”的端到端课程项目。

用户可以上传新闻或评论截图，系统使用 EasyOCR 识别文字，支持清洗、标题提取和在线翻译，再使用 TextCNN 进行新闻类别分类，并展示 Top-3 概率、保存历史记录、导出 CSV/Excel。

## 功能

- 中文、韩文、英文、日文多语言 OCR
- 多语言识别结果 IoU 去重
- OCR 置信度过滤
- OCR 文本编辑
- 一键文本清洗
- 自动提取新闻标题
- 仅用标题分类
- 翻译成中文/英文
- TextCNN 中文新闻分类
- Top-3 分类概率
- 历史记录持久化
- 单次结果和全部历史导出 CSV/Excel
- Streamlit 交互界面

## 系统流程

```text
上传图片
→ 选择 OCR 语言
→ EasyOCR 多语言识别
→ 多模型结果融合
→ 编辑 / 清洗 / 翻译 / 标题提取
→ TextCNN 分类
→ 展示 Top-3 概率
→ 保存历史记录
→ 导出 CSV / Excel
```

## 技术栈

- Python 3.11
- PyTorch
- EasyOCR
- TextCNN
- Streamlit
- pandas
- scikit-learn
- deep-translator
- openpyxl

## 项目结构

```text
ocr_news_classifier/
├─ app.py                       Streamlit 界面
├─ src/
│  ├─ ocr.py                    多语言 EasyOCR、语言组、IoU 合并
│  ├─ text_utils.py             文本清洗、词表、编码、标题提取
│  ├─ textcnn.py                TextCNN 网络
│  ├─ train.py                  训练、验证、测试
│  ├─ predict.py                模型加载与推理
│  ├─ translate.py              在线翻译与源语言检测
│  ├─ history.py                历史记录持久化与导出转换
│  ├─ prepare_data.py           类别文件夹数据转 CSV
│  └─ prepare_thucnews_txt.py   THUCNews TXT 转 CSV
├─ data/
│  ├─ processed/thucnews.csv    处理后的 10000 条训练数据
│  ├─ raw/                      原始数据，默认不提交
│  └─ history/                  本地历史记录，默认不提交
├─ models/textcnn.pt            已训练 TextCNN 模型
├─ requirements.txt
├─ 项目知识点整理.md
└─ README.md
```

## 数据集

项目使用 THUCNews 十类别公开数据镜像整理出的 10000 条平衡子集，每类 1000 条。

类别：

```text
体育、娱乐、房产、教育、时政、游戏、社会、科技、股票、财经
```

仓库包含处理后的：

```text
data/processed/thucnews.csv
```

原始数据和训练集压缩包未提交到 Git，阅读 `项目知识点整理.md` 可以查看数据准备流程。

## 模型效果

当前 `models/textcnn.pt` 在独立测试集上的结果：

```text
Accuracy: 0.8040
Macro-F1: 0.8051
```

模型结构：

```text
字符 Embedding
→ Conv1D(k=2,3,4)
→ ReLU
→ Global Max Pooling
→ 特征拼接
→ Dropout
→ Linear
→ Softmax
```

### 测试结果

| 测试项目 | 结果 |
|---|---:|
| 测试集 Accuracy | 80.40% |
| 测试集 Macro-F1 | 80.51% |
| 训练数据 | 10,000 条，10 类，每类 1,000 条 |
| OCR 测试置信度 | 78.53% |
| 样例预测 | “国足在世界杯预选赛中取得胜利” → 体育，99.61% |

## 运行结果

以下为系统真实运行截图：上传新闻截图后完成 OCR、分类，并输出 Top-3 概率。

<img src="docs/images/result.png" alt="系统运行结果" width="900">

## 本地开发

建议使用 Python 3.11。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

如果使用 CPU 版 PyTorch：

```powershell
python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

安装项目依赖：

```powershell
python -m pip install -r requirements.txt
```

启动本地开发界面：

```powershell
python -m streamlit run app.py
```



## 重新训练

```powershell
python -m src.train `
  --csv "data/processed/thucnews.csv" `
  --epochs 8 `
  --batch-size 64 `
  --max-len 256 `
  --output "models/textcnn.pt"
```

## 使用说明

1. 在侧边栏选择一个 OCR 语言组，默认“中文 + 英文”，日文、韩文可按需切换；
2. 上传新闻或评论截图；
3. 检查 OCR 结果，可以使用：
   - 一键清洗；
   - 翻译成中文/英文；
   - 仅用标题分类；
4. 点击“开始分类”；
5. 查看 Top-3 概率；
6. 在侧边栏查看历史记录；
7. 下载本次结果或全部历史 CSV/Excel。

## 注意事项

- 云端建议同时选择不超过两种 OCR 语言；多语言模型会占用较多 CPU 和内存；
- 首次选择日文或韩文时，EasyOCR 会下载对应模型；
- 在线翻译依赖网络和 MyMemory 免费接口额度；
- 原始数据集不提交到仓库，避免仓库体积过大。

## 致谢

- [EasyOCR](https://github.com/JaidedAI/EasyOCR)
- [THUCNews](https://thuctc.thunlp.org/)
- [PyTorch](https://pytorch.org/)
- [Streamlit](https://streamlit.io/)
- [deep-translator](https://github.com/nidhaloff/deep-translator)











