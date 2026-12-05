import gc
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence, Union

import numpy as np

ImageSource = Union[str, Path, bytes, np.ndarray]


@dataclass
class OCRItem:
    text: str
    score: float
    box: list
    x: float
    y: float
    height: float


@dataclass
class OCRResult:
    text: str
    average_confidence: float
    items: List[OCRItem]


def build_language_groups(languages: Sequence[str]):
    """Build compatible EasyOCR language groups.

    EasyOCR cannot combine Chinese, Japanese and Korean recognizers in one
    Reader, so each CJK script gets its own model group. English is added to
    each group only when the user selected it.
    """
    selected = set(languages)
    groups = []

    if "ch_sim" in selected:
        group = ["ch_sim"]
        if "en" in selected:
            group.append("en")
        groups.append(tuple(group))

    if "ko" in selected:
        group = ["ko"]
        if "en" in selected:
            group.append("en")
        groups.append(tuple(group))

    if "ja" in selected:
        group = ["ja"]
        if "en" in selected:
            group.append("en")
        groups.append(tuple(group))

    if "en" in selected and not ({"ch_sim", "ko", "ja"} & selected):
        groups.append(("en",))

    return groups


class OCRService:
    def __init__(
        self,
        languages: Sequence[str] = ("ch_sim", "en"),
        model_storage_directory: Optional[Union[str, Path]] = None,
        gpu: bool = False,
        min_confidence: float = 0.3,
    ):
        try:
            import easyocr
        except ImportError as exc:
            raise ImportError(
                "没有安装 easyocr，请先安装，例如：python -m pip install easyocr"
            ) from exc

        kwargs = {"gpu": gpu}
        if model_storage_directory:
            kwargs["model_storage_directory"] = str(model_storage_directory)
        self.languages = tuple(languages)
        self.reader = easyocr.Reader(list(languages), **kwargs)
        self.min_confidence = min_confidence

    def extract(self, image_source: ImageSource, min_confidence: Optional[float] = None) -> OCRResult:
        threshold = self.min_confidence if min_confidence is None else min_confidence
        source = self._to_reader_input(image_source)
        result = self.reader.readtext(source, detail=1)

        items: List[OCRItem] = []
        for box, text, score in result:
            text = str(text).strip()
            score = float(score)
            if not text or score < threshold:
                continue
            points = np.asarray(box, dtype=float).reshape(-1, 2)
            x = float(points[:, 0].min())
            y = float(points[:, 1].min())
            height = float(points[:, 1].max() - points[:, 1].min())
            items.append(OCRItem(text=text, score=score, box=box, x=x, y=y, height=height))

        return self._format_items(items)

    @staticmethod
    def _format_items(items: List[OCRItem]) -> OCRResult:
        items.sort(key=lambda item: (item.y, item.x))
        lines: List[List[OCRItem]] = []
        for item in items:
            if not lines:
                lines.append([item])
                continue
            current_line = lines[-1]
            line_y = sum(entry.y for entry in current_line) / len(current_line)
            line_height = sum(entry.height for entry in current_line) / len(current_line)
            tolerance = max(8.0, 0.6 * line_height)
            if abs(item.y - line_y) <= tolerance:
                current_line.append(item)
            else:
                lines.append([item])

        ordered_lines = []
        for line in lines:
            line.sort(key=lambda item: item.x)
            ordered_lines.append(" ".join(item.text for item in line))

        full_text = "\n".join(ordered_lines)
        average_confidence = (
            sum(item.score for item in items) / len(items) if items else 0.0
        )
        return OCRResult(
            text=full_text,
            average_confidence=average_confidence,
            items=items,
        )

    @staticmethod
    def _box_iou(box_a, box_b) -> float:
        points_a = np.asarray(box_a, dtype=float).reshape(-1, 2)
        points_b = np.asarray(box_b, dtype=float).reshape(-1, 2)
        ax1, ay1 = points_a[:, 0].min(), points_a[:, 1].min()
        ax2, ay2 = points_a[:, 0].max(), points_a[:, 1].max()
        bx1, by1 = points_b[:, 0].min(), points_b[:, 1].min()
        bx2, by2 = points_b[:, 0].max(), points_b[:, 1].max()

        inter_x1 = max(ax1, bx1)
        inter_y1 = max(ay1, by1)
        inter_x2 = min(ax2, bx2)
        inter_y2 = min(ay2, by2)
        inter_area = max(0.0, inter_x2 - inter_x1) * max(0.0, inter_y2 - inter_y1)
        area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
        area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
        union = area_a + area_b - inter_area
        return inter_area / union if union > 0 else 0.0

    @staticmethod
    def _to_reader_input(image_source: ImageSource):
        # Reading bytes with Python avoids OpenCV failures on Chinese Windows paths.
        if isinstance(image_source, (str, Path)):
            return Path(image_source).read_bytes()
        return image_source


class MultiLanguageOCRService:
    def __init__(
        self,
        language_groups: Sequence[Sequence[str]],
        model_storage_directory: Optional[Union[str, Path]] = None,
        gpu: bool = False,
        min_confidence: float = 0.3,
    ):
        if not language_groups:
            raise ValueError("请至少选择一种 OCR 识别语言。")

        self.language_groups = tuple(tuple(group) for group in language_groups)
        self.model_storage_directory = model_storage_directory
        self.gpu = gpu
        self.min_confidence = min_confidence
        self.load_errors: List[str] = []
        self.last_errors: List[str] = []
        self._cached_group = None
        self._cached_service = None

    def _get_service(self, group):
        # Reuse the same EasyOCR reader for repeated images. Recreating the
        # native PyTorch/OpenCV reader on every upload leaks memory on the
        # free Streamlit runtime.
        if self._cached_service is None or self._cached_group != group:
            self._cached_service = None
            self._cached_group = None
            gc.collect()
            self._cached_service = OCRService(
                languages=group,
                model_storage_directory=self.model_storage_directory,
                gpu=self.gpu,
                min_confidence=self.min_confidence,
            )
            self._cached_group = group
        return self._cached_service

    def extract(self, image_source: ImageSource, min_confidence: Optional[float] = None) -> OCRResult:
        threshold = self.min_confidence if min_confidence is None else min_confidence
        all_items: List[OCRItem] = []
        errors: List[str] = []
        successful_groups = 0

        for group in self.language_groups:
            try:
                service = self._get_service(group)
                result = service.extract(image_source, min_confidence=threshold)
                all_items.extend(result.items)
                successful_groups += 1
            except Exception as exc:
                errors.append(f"{'+'.join(group)}: {exc}")

        self.last_errors = errors
        if successful_groups == 0 and errors:
            raise RuntimeError("所有 OCR 语言模型都加载或识别失败：\n" + "\n".join(errors))

        merged_items = self._merge_items(all_items)
        return OCRService._format_items(merged_items)

    @staticmethod
    def _merge_items(items: List[OCRItem]) -> List[OCRItem]:
        # Keep the highest-confidence text for overlapping boxes returned by
        # different language models.
        ordered = sorted(items, key=lambda item: item.score, reverse=True)
        merged: List[OCRItem] = []
        for item in ordered:
            if any(OCRService._box_iou(item.box, existing.box) >= 0.45 for existing in merged):
                continue
            merged.append(item)
        return merged

