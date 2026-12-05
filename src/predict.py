from pathlib import Path
from typing import Dict, List, Tuple, Union

import torch

from .text_utils import clean_text, encode_text
from .textcnn import TextCNN


class TextClassifier:
    def __init__(self, checkpoint_path: Union[str, Path], device: str = "cpu"):
        self.checkpoint_path = str(checkpoint_path)
        self.device = torch.device(device)
        checkpoint = torch.load(self.checkpoint_path, map_location=self.device, weights_only=False)
        self.vocab: Dict[str, int] = checkpoint["vocab"]
        self.labels: List[str] = checkpoint["labels"]
        config = checkpoint["config"]
        self.max_len = int(checkpoint.get("max_len", config.get("max_len", 256)))

        self.model = TextCNN(
            vocab_size=len(self.vocab),
            num_classes=len(self.labels),
            embed_dim=int(config["embed_dim"]),
            num_filters=int(config["num_filters"]),
            kernel_sizes=tuple(config["kernel_sizes"]),
            dropout=float(config["dropout"]),
        ).to(self.device)
        self.model.load_state_dict(checkpoint["state_dict"])
        self.model.eval()

    @torch.no_grad()
    def predict(self, text: str, topk: int = 3) -> List[Tuple[str, float]]:
        text = clean_text(text)
        if not text:
            raise ValueError("请输入需要分类的文本。")
        input_ids = torch.tensor(
            [encode_text(text, self.vocab, self.max_len)],
            dtype=torch.long,
            device=self.device,
        )
        logits = self.model(input_ids)
        probs = torch.softmax(logits, dim=1)[0]
        k = min(max(1, topk), len(self.labels))
        values, indices = torch.topk(probs, k=k)
        return [
            (self.labels[int(index)], float(value))
            for value, index in zip(values.cpu(), indices.cpu())
        ]

