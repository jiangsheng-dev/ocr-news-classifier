from io import BytesIO
from pathlib import Path
from typing import List, Optional, Sequence, Union

import numpy as np
import pytesseract
from PIL import Image
from pytesseract import Output

from .ocr import OCRItem, OCRResult, OCRService

LANGUAGE_MAP = {
    "ch_sim": "chi_sim",
    "en": "eng",
    "ja": "jpn",
    "ko": "kor",
}


class TesseractOCRService:
    def __init__(
        self,
        languages: Sequence[str],
        min_confidence: float = 0.3,
    ):
        self.languages = tuple(languages)
        self.min_confidence = min_confidence
        tesseract_langs = [LANGUAGE_MAP[code] for code in languages if code in LANGUAGE_MAP]
        self.lang = "+".join(dict.fromkeys(tesseract_langs)) or "eng"
        self.last_errors: List[str] = []

    def extract(self, image_source, min_confidence: Optional[float] = None) -> OCRResult:
        threshold = self.min_confidence if min_confidence is None else min_confidence
        if isinstance(image_source, bytes):
            image = Image.open(BytesIO(image_source)).convert("RGB")
        elif isinstance(image_source, (str, Path)):
            image = Image.open(image_source).convert("RGB")
        elif isinstance(image_source, np.ndarray):
            image = Image.fromarray(image_source).convert("RGB")
        else:
            raise ValueError("不支持的图片输入格式。")

        data = pytesseract.image_to_data(
            image,
            lang=self.lang,
            output_type=Output.DICT,
            config="--psm 6",
        )

        items: List[OCRItem] = []
        for index, raw_text in enumerate(data.get("text", [])):
            text = str(raw_text or "").strip()
            try:
                score = float(data["conf"][index]) / 100.0
            except (TypeError, ValueError, IndexError):
                continue
            if not text or score < threshold:
                continue
            x = float(data["left"][index])
            y = float(data["top"][index])
            width = float(data["width"][index])
            height = float(data["height"][index])
            box = [
                [x, y],
                [x + width, y],
                [x + width, y + height],
                [x, y + height],
            ]
            items.append(
                OCRItem(
                    text=text,
                    score=score,
                    box=box,
                    x=x,
                    y=y,
                    height=height,
                )
            )

        return OCRService._format_items(items)
