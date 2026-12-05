import argparse
import random
from pathlib import Path

import pandas as pd


def parse_args():
    parser = argparse.ArgumentParser(description="Build a text,label CSV from class folders.")
    parser.add_argument("--raw-dir", default="data/raw/THUCNews")
    parser.add_argument("--output", default="data/processed/thucnews.csv")
    parser.add_argument("--max-per-class", type=int, default=3000)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main():
    args = parse_args()
    raw_dir = Path(args.raw_dir)
    if not raw_dir.exists():
        raise FileNotFoundError(
            f"找不到原始数据目录：{raw_dir}\n"
            "请把 THUCNews 解压到 data/raw/THUCNews，"
            "目录下每个子文件夹名称就是类别。"
        )

    random.seed(args.seed)
    rows = []
    class_dirs = [path for path in raw_dir.iterdir() if path.is_dir() and not path.name.startswith(".")]

    for class_dir in sorted(class_dirs):
        files = list(class_dir.rglob("*.txt"))
        random.shuffle(files)
        if args.max_per_class > 0:
            files = files[: args.max_per_class]

        for file_path in files:
            text = file_path.read_text(encoding="utf-8-sig", errors="ignore").strip()
            if text:
                rows.append({"text": text, "label": class_dir.name})

        print(f"{class_dir.name}: {len(files)} 条")

    if not rows:
        raise RuntimeError("没有读取到任何文本，请检查 data/raw/THUCNews 的目录结构。")

    df = pd.DataFrame(rows)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"总计：{len(df)} 条")
    print(f"已保存：{output_path.resolve()}")
    print(df["label"].value_counts().to_string())


if __name__ == "__main__":
    main()
