import argparse
import random
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from torch import nn
from torch.utils.data import DataLoader, Dataset

from .text_utils import build_vocab, clean_text, encode_text
from .textcnn import TextCNN


class NewsDataset(Dataset):
    def __init__(self, texts: List[str], labels: List[int], vocab: Dict[str, int], max_len: int):
        self.texts = texts
        self.labels = labels
        self.vocab = vocab
        self.max_len = max_len

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, index):
        input_ids = torch.tensor(
            encode_text(self.texts[index], self.vocab, self.max_len),
            dtype=torch.long,
        )
        label = torch.tensor(self.labels[index], dtype=torch.long)
        return input_ids, label


def set_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def evaluate(model, loader, device) -> Tuple[float, float]:
    model.eval()
    all_labels, all_preds = [], []
    with torch.no_grad():
        for input_ids, labels in loader:
            input_ids = input_ids.to(device)
            logits = model(input_ids)
            preds = logits.argmax(dim=1).cpu().tolist()
            all_preds.extend(preds)
            all_labels.extend(labels.tolist())
    return accuracy_score(all_labels, all_preds), f1_score(
        all_labels, all_preds, average="macro", zero_division=0
    )


def parse_args():
    parser = argparse.ArgumentParser(description="Train a character-level TextCNN news classifier.")
    parser.add_argument("--csv", default="data/processed/thucnews.csv")
    parser.add_argument("--text-col", default="text")
    parser.add_argument("--label-col", default="label")
    parser.add_argument("--output", default="models/textcnn.pt")
    parser.add_argument("--max-len", type=int, default=256)
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--embed-dim", type=int, default=128)
    parser.add_argument("--num-filters", type=int, default=128)
    parser.add_argument("--dropout", type=float, default=0.5)
    parser.add_argument("--min-freq", type=int, default=2)
    parser.add_argument("--max-vocab", type=int, default=50000)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main():
    args = parse_args()
    set_seed(args.seed)

    data_path = Path(args.csv)
    if not data_path.exists():
        raise FileNotFoundError(
            f"找不到数据文件：{data_path}\n"
            "请先运行 src/prepare_data.py 生成 CSV，或准备包含 text,label 两列的 CSV。"
        )

    df = pd.read_csv(data_path, encoding="utf-8-sig")
    if args.text_col not in df.columns or args.label_col not in df.columns:
        raise ValueError(
            f"CSV 必须包含 {args.text_col!r} 和 {args.label_col!r} 两列，"
            f"当前列：{list(df.columns)}"
        )

    df = df[[args.text_col, args.label_col]].dropna()
    df[args.text_col] = df[args.text_col].map(clean_text)
    df = df[df[args.text_col].str.len() > 0]
    df[args.label_col] = df[args.label_col].astype(str)

    if df[args.label_col].nunique() < 2:
        raise ValueError("训练数据至少需要两个类别。")

    labels = sorted(df[args.label_col].unique().tolist())
    label_to_id = {label: index for index, label in enumerate(labels)}
    y = df[args.label_col].map(label_to_id).to_numpy(dtype=np.int64)
    texts = df[args.text_col].tolist()

    train_texts, temp_texts, train_y, temp_y = train_test_split(
        texts, y, test_size=0.2, random_state=args.seed, stratify=y
    )
    val_texts, test_texts, val_y, test_y = train_test_split(
        temp_texts, temp_y, test_size=0.5, random_state=args.seed, stratify=temp_y
    )

    vocab = build_vocab(train_texts, min_freq=args.min_freq, max_vocab=args.max_vocab)
    train_loader = DataLoader(
        NewsDataset(train_texts, train_y.tolist(), vocab, args.max_len),
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=0,
    )
    val_loader = DataLoader(
        NewsDataset(val_texts, val_y.tolist(), vocab, args.max_len),
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=0,
    )
    test_loader = DataLoader(
        NewsDataset(test_texts, test_y.tolist(), vocab, args.max_len),
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=0,
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = TextCNN(
        vocab_size=len(vocab),
        num_classes=len(labels),
        embed_dim=args.embed_dim,
        num_filters=args.num_filters,
        dropout=args.dropout,
    ).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    criterion = nn.CrossEntropyLoss()

    print(f"设备：{device}")
    print(f"训练/验证/测试：{len(train_texts)} / {len(val_texts)} / {len(test_texts)}")
    print(f"类别：{labels}")
    print(f"词表大小：{len(vocab)}")

    best_val_f1 = -1.0
    best_state = None
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    for epoch in range(1, args.epochs + 1):
        model.train()
        total_loss = 0.0
        for input_ids, labels_batch in train_loader:
            input_ids = input_ids.to(device)
            labels_batch = labels_batch.to(device)
            optimizer.zero_grad()
            logits = model(input_ids)
            loss = criterion(logits, labels_batch)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * input_ids.size(0)

        train_loss = total_loss / max(1, len(train_loader.dataset))
        val_acc, val_f1 = evaluate(model, val_loader, device)
        print(
            f"Epoch {epoch:02d}/{args.epochs} "
            f"loss={train_loss:.4f} val_acc={val_acc:.4f} val_macro_f1={val_f1:.4f}"
        )

        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}

    if best_state is not None:
        model.load_state_dict(best_state)

    test_acc, test_f1 = evaluate(model, test_loader, device)
    print(f"测试集 accuracy={test_acc:.4f} macro_f1={test_f1:.4f}")

    checkpoint = {
        "state_dict": model.state_dict(),
        "vocab": vocab,
        "labels": labels,
        "max_len": args.max_len,
        "config": {
            "embed_dim": args.embed_dim,
            "num_filters": args.num_filters,
            "kernel_sizes": [2, 3, 4],
            "dropout": args.dropout,
        },
        "metrics": {"test_accuracy": test_acc, "test_macro_f1": test_f1},
    }
    torch.save(checkpoint, output_path)
    print(f"模型已保存到：{output_path.resolve()}")


if __name__ == "__main__":
    main()
