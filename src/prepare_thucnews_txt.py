import argparse
import random
from pathlib import Path

import pandas as pd

DEFAULT_CLASS_MAP = {
    "finance": "财经",
    "realty": "房产",
    "stocks": "股票",
    "education": "教育",
    "science": "科技",
    "society": "社会",
    "politics": "时政",
    "sports": "体育",
    "game": "游戏",
    "entertainment": "娱乐",
}


def parse_args():
    parser = argparse.ArgumentParser(
        description="Convert THUCNews train/dev/test txt files to a text,label CSV."
    )
    parser.add_argument("--input-dir", default="data/raw/THUCNews_txt")
    parser.add_argument("--output", default="data/processed/thucnews.csv")
    parser.add_argument("--max-per-class", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def read_class_names(class_file: Path):
    names = [line.strip() for line in class_file.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    return {str(index): DEFAULT_CLASS_MAP.get(name, name) for index, name in enumerate(names)}


def main():
    args = parse_args()
    input_dir = Path(args.input_dir)
    class_file = input_dir / "class.txt"
    train_file = input_dir / "train.txt"

    if not train_file.exists():
        raise FileNotFoundError(
            f"找不到 {train_file}\n"
            "请先把 THUCNews 的 train.txt、dev.txt、test.txt 和 class.txt "
            "放到 data/raw/THUCNews_txt。"
        )

    label_map = read_class_names(class_file) if class_file.exists() else {
        str(index): name for index, name in enumerate(DEFAULT_CLASS_MAP.values())
    }

    rows = []
    for split_name in ("train.txt", "dev.txt", "test.txt"):
        split_file = input_dir / split_name
        if not split_file.exists():
            print(f"跳过不存在的文件：{split_file}")
            continue
        with split_file.open("r", encoding="utf-8-sig", errors="ignore") as file:
            for line in file:
                line = line.rstrip("\n\r")
                if not line.strip() or "\t" not in line:
                    continue
                text, label_id = line.rsplit("\t", 1)
                text = text.strip()
                label_id = label_id.strip()
                if text and label_id in label_map:
                    rows.append({"text": text, "label": label_map[label_id]})

    if not rows:
        raise RuntimeError("没有解析到任何样本，请检查 TXT 格式。")

    random.seed(args.seed)
    random.shuffle(rows)
    if args.max_per_class > 0:
        selected = []
        counts = {}
        for row in rows:
            label = row["label"]
            if counts.get(label, 0) >= args.max_per_class:
                continue
            selected.append(row)
            counts[label] = counts.get(label, 0) + 1
        rows = selected

    df = pd.DataFrame(rows)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"已保存：{output_path.resolve()}")
    print(f"总样本数：{len(df)}")
    print(df["label"].value_counts().to_string())


if __name__ == "__main__":
    main()

