import json
from pathlib import Path
from typing import Dict, List

HISTORY_PATH = Path(__file__).resolve().parent.parent / "data" / "history" / "history.jsonl"


def load_history(path: Path = HISTORY_PATH) -> List[Dict]:
    if not path.exists():
        return []
    records = []
    with path.open("r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records


def append_history(record: Dict, path: Path = HISTORY_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


def clear_history(path: Path = HISTORY_PATH) -> None:
    if path.exists():
        path.unlink()


def flatten_history(records: List[Dict]) -> List[Dict]:
    rows = []
    for record in records:
        row = {
            "时间": record.get("timestamp", ""),
            "图片": record.get("image_name", ""),
            "提取文本": record.get("ocr_text", ""),
            "分类输入": record.get("classification_text", ""),
            "预测类别": record.get("predicted_label", ""),
            "预测概率": record.get("predicted_probability", ""),
            "OCR 置信度": record.get("ocr_confidence", ""),
        }
        for index, item in enumerate((record.get("top3") or [])[:3], start=1):
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                row[f"Top{index} 类别"] = item[0]
                row[f"Top{index} 概率"] = item[1]
        rows.append(row)
    return rows

