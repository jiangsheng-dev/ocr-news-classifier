import re
import time
from functools import lru_cache
from typing import List

import requests

LANGUAGE_CODES = {
    "zh": "zh-CN",
    "en": "en-GB",
    "ja": "ja-JP",
    "ko": "ko-KR",
}

MYMEMORY_URL = "https://api.mymemory.translated.net/get"


class TranslationRateLimitError(RuntimeError):
    pass


def detect_source_language(text: str) -> str:
    text = str(text or "")
    if re.search(r"[\uac00-\ud7af]", text):
        return "ko"
    if re.search(r"[\u3040-\u30ff]", text):
        return "ja"
    chinese_count = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin_count = len(re.findall(r"[A-Za-z]", text))
    if chinese_count > max(2, latin_count * 0.2):
        return "zh"
    return "en"


def _split_text(text: str, max_chars: int = 450) -> List[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    sentences = re.split(r"(?<=[。！？!?；;])\s*", text)
    chunks: List[str] = []
    current = ""
    for sentence in sentences:
        if not sentence:
            continue
        if current and len(current) + len(sentence) > max_chars:
            chunks.append(current)
            current = sentence
        else:
            current += sentence
    if current:
        chunks.append(current)
    return chunks


def _translate_chunk(text: str, source_code: str, target_code: str) -> str:
    try:
        response = requests.get(
            MYMEMORY_URL,
            params={
                "q": text,
                "langpair": f"{source_code}|{target_code}",
            },
            timeout=15,
        )
        data = response.json()
    except requests.RequestException as exc:
        raise RuntimeError("在线翻译连接失败，请检查网络后重试。") from exc
    except ValueError as exc:
        raise RuntimeError("翻译接口返回了无法解析的结果。") from exc

    message = str(data).lower()
    if response.status_code == 429 or "too many requests" in message or "requests per second" in message:
        raise TranslationRateLimitError("翻译请求过于频繁，请等待几秒后再试。")

    translated = (data.get("responseData") or {}).get("translatedText", "")
    if response.status_code >= 400 or not translated:
        raise RuntimeError("翻译接口暂时不可用，请稍后重试。")
    return str(translated).strip()


def _translate_with_yandex(chunks: List[str], target_code: str) -> str:
    from translatepy import Translator
    from translatepy.translators.yandex import YandexTranslate

    translator = Translator(services_list=[YandexTranslate], fast=True)
    target_language = "zh" if target_code.startswith("zh") else "en"
    results = []
    for chunk in chunks:
        result = translator.translate(chunk, target_language)
        translated = getattr(result, "result", str(result))
        if not translated:
            raise RuntimeError("备用翻译接口没有返回结果。")
        results.append(str(translated).strip())
    return " ".join(results)


@lru_cache(maxsize=128)
def _translate_cached(text: str, source_code: str, target_code: str) -> str:
    chunks = _split_text(text)
    if not chunks:
        return ""

    primary_error = None
    try:
        return _translate_with_yandex(chunks, target_code)
    except Exception as exc:
        primary_error = exc

    results = []
    for chunk in chunks:
        last_error = None
        for attempt in range(2):
            try:
                results.append(_translate_chunk(chunk, source_code, target_code))
                last_error = None
                break
            except TranslationRateLimitError as exc:
                last_error = exc
                if attempt == 0:
                    time.sleep(2)
        if last_error:
            raise last_error
        time.sleep(0.4)
    return " ".join(results)


def translate_text(text: str, target: str) -> str:
    if target not in {"zh", "en"}:
        raise ValueError("target 只能是 'zh' 或 'en'")

    text = str(text or "").strip()
    if not text:
        raise ValueError("没有可翻译的文本。")

    source_lang = detect_source_language(text)
    if source_lang == target:
        return text

    return _translate_cached(
        text,
        LANGUAGE_CODES[source_lang],
        LANGUAGE_CODES[target],
    )

