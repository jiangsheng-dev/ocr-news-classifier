import re
from typing import Dict, Iterable, List

PAD_TOKEN = "<PAD>"
UNK_TOKEN = "<UNK>"

STATUS_PATTERN = re.compile(
    r"(^\s*\d{1,2}[:：]\d{2}\b)|(\b(?:5GA|4GA|5G|4G|WiFi|WIFI|LTE)\b)|"
    r"(\d{1,3}\s*%)|(电量|电池|充电|信号|运营商)",
    re.IGNORECASE,
)
META_PATTERN = re.compile(
    r"(星标|关注|分享|评论|点赞|推荐|写留言|责任编辑|来源[:：]?|"
    r"发布时间|编辑[:：]?|记者[:：]?)|"
    r"(\d{4}年\d{1,2}月\d{1,2}日)|"
    r"(^\s*\d+\s*人\s*$)",
)
BODY_START_PATTERN = re.compile(
    r"^(近日|日前|昨日|昨天|今天|据悉|据报道|记者|来源[:：]?|"
    r"编辑[:：]?|责任编辑|12月\d{1,2}日)"
)


def clean_text(text: object) -> str:
    """Basic text normalization for both OCR output and training text."""
    if text is None:
        return ""
    text = str(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    text = re.sub(r"[\x00-\x1f\x7f]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def build_vocab(
    texts: Iterable[str],
    min_freq: int = 2,
    max_vocab: int = 50000,
) -> Dict[str, int]:
    """Build a character-level vocabulary."""
    counts: Dict[str, int] = {}
    for text in texts:
        for char in clean_text(text):
            counts[char] = counts.get(char, 0) + 1

    sorted_chars = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    vocab = {PAD_TOKEN: 0, UNK_TOKEN: 1}
    for char, freq in sorted_chars:
        if freq < min_freq:
            continue
        if len(vocab) >= max_vocab:
            break
        vocab[char] = len(vocab)
    return vocab


def encode_text(text: str, vocab: Dict[str, int], max_len: int = 256) -> List[int]:
    ids = [vocab.get(char, vocab[UNK_TOKEN]) for char in clean_text(text)]
    ids = ids[:max_len]
    if len(ids) < max_len:
        ids += [vocab[PAD_TOKEN]] * (max_len - len(ids))
    return ids


def label_names_from_series(series) -> List[str]:
    return [str(item) for item in sorted(series.astype(str).unique().tolist())]


def clean_ocr_text(text: object) -> str:
    """Clean OCR text while preserving meaningful line breaks."""
    if text is None:
        return ""
    text = str(text).replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[|/\\•·]+", " ", text)
    lines = []
    for raw_line in text.split("\n"):
        line = re.sub(r"[ \t\u3000]+", " ", raw_line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def _chinese_ratio(text: str) -> float:
    compact = re.sub(r"\s+", "", text)
    if not compact:
        return 0.0
    chinese_count = len(re.findall(r"[\u4e00-\u9fff]", compact))
    return chinese_count / len(compact)


def _is_ui_or_metadata_line(line: str) -> bool:
    compact = re.sub(r"\s+", "", line)
    if len(compact) <= 3 and not re.search(r"[\u4e00-\u9fff].{2,}", compact):
        return True
    if STATUS_PATTERN.search(line):
        return True
    if META_PATTERN.search(line):
        return True
    if re.fullmatch(r"[\d\s:：.%()（）+\-A-Za-z/]+", line):
        return True
    if len(compact) <= 30 and len(re.findall(r"\d", compact)) >= max(4, len(compact) // 2):
        return True
    if re.search(r"(变清晰|去水印|抠图|打印|下载|编辑|分享|更多)", line) and len(compact) < 30:
        return True
    if re.fullmatch(r"(首页|推荐|热点|视频|关注|搜索|更多|登录|注册)\s*[>›/|]?\s*[\u4e00-\u9fff]{0,8}", compact):
        return True
    return False


def _strip_title_noise(line: str) -> str:
    line = line.strip()
    line = re.sub(r"^[\"'“”‘’]+|[\"'“”‘’]+$", "", line)
    # OCR commonly turns a Chinese opening quote into "66".
    line = re.sub(r"^66(?=[\u4e00-\u9fff])", "", line)
    return line.strip()


def _title_score(line: str, position: int) -> float:
    chinese_count = len(re.findall(r"[\u4e00-\u9fff]", line))
    length_score = min(len(line), 50) / 10.0
    position_score = max(0, 8 - position)
    punctuation_score = 1.5 if re.search(r"[，。！？；：、“”]", line) else 0.0
    return chinese_count + length_score + position_score + punctuation_score


def extract_title(text: object) -> str:
    """Extract the most title-like OCR lines and skip status bars/metadata."""
    if text is None:
        return ""

    cleaned = clean_ocr_text(text)
    candidates = []
    for line in cleaned.splitlines():
        line = _strip_title_noise(line)
        if not line or _is_ui_or_metadata_line(line):
            continue
        if _chinese_ratio(line) < 0.25:
            continue
        if BODY_START_PATTERN.search(line) and candidates:
            continue
        if len(line) < 5:
            continue
        candidates.append(line)

    if not candidates:
        return ""

    # The first meaningful line after status/header elements is usually the title.
    title_parts = [candidates[0]]
    for line in candidates[1:3]:
        if BODY_START_PATTERN.search(line) or _is_ui_or_metadata_line(line):
            break
        if _chinese_ratio(line) < 0.25:
            break
        if len(" ".join(title_parts)) + len(line) > 110:
            break
        if len(line) > 70:
            break
        title_parts.append(line)

    return " ".join(title_parts).strip()

def flatten_for_classification(text: object) -> str:
    """Collapse spaces and line breaks before sending text to the classifier."""
    if text is None:
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def prepare_classification_text(text: object, title_only: bool = False) -> str:
    """Clean OCR text and optionally keep only the extracted title."""
    cleaned = clean_ocr_text(text)
    if title_only:
        cleaned = extract_title(cleaned)
    return flatten_for_classification(cleaned)




