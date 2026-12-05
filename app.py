from pathlib import Path
import hashlib
import io
import os
from datetime import datetime

import pandas as pd
import streamlit as st

from src.history import (
    HISTORY_PATH,
    append_history,
    clear_history,
    flatten_history,
    load_history,
)
from src.ocr import MultiLanguageOCRService
from src.text_utils import clean_ocr_text, prepare_classification_text
from src.translate import translate_text

PROJECT_ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = PROJECT_ROOT.parent
LOCAL_OCR_MODEL_DIR = WORKSPACE_ROOT / "EasyOCR" / "models"
CLOUD_OCR_MODEL_DIR = PROJECT_ROOT / "easyocr_models"
DEFAULT_OCR_MODEL_DIR = Path(
    os.environ.get(
        "EASYOCR_MODEL_DIR",
        str(LOCAL_OCR_MODEL_DIR if LOCAL_OCR_MODEL_DIR.exists() else CLOUD_OCR_MODEL_DIR),
    )
)
DEFAULT_CLASSIFIER_PATH = PROJECT_ROOT / "models" / "textcnn.pt"
IS_CLOUD = Path("/mount/src").exists()
OCR_LANGUAGE_GROUPS = {
    "中文 + 英文": ("ch_sim", "en"),
    "韩文 + 英文": ("ko", "en"),
    "日文 + 英文": ("ja", "en"),
    "仅英文": ("en",),
}

st.set_page_config(
    page_title="拍照识别 + 新闻分类",
    page_icon="📰",
    layout="wide",
)


@st.cache_resource(show_spinner=False)
def get_ocr_service(
    model_dir: str,
    min_confidence: float,
    language_groups: tuple,
):
    if IS_CLOUD or os.environ.get("OCR_BACKEND", "").lower() == "tesseract":
        from src.tesseract_ocr import TesseractOCRService

        return TesseractOCRService(
            languages=language_groups[0],
            min_confidence=min_confidence,
        )
    return MultiLanguageOCRService(
        language_groups=language_groups,
        model_storage_directory=model_dir,
        gpu=False,
        min_confidence=min_confidence,
    )


@st.cache_resource(show_spinner=False)
def get_classifier(checkpoint_path: str):
    from src.predict import TextClassifier
    return TextClassifier(checkpoint_path, device="cpu")


def clean_current_text():
    st.session_state["ocr_text"] = clean_ocr_text(st.session_state.get("ocr_text", ""))


def translate_current_text(target: str):
    text = st.session_state.get("ocr_text", "")
    if not text.strip():
        st.session_state["translation_message"] = "没有可翻译的文本。"
        return
    if not st.session_state.get("pre_translation_text"):
        st.session_state["pre_translation_text"] = text
    st.session_state["can_cancel_translation"] = True
    try:
        translated = translate_text(text, target=target)
        st.session_state["ocr_text"] = translated
        target_name = "中文" if target == "zh" else "英文"
        st.session_state["translation_message"] = f"已翻译成{target_name}。"
    except Exception as exc:
        message = str(exc)
        if "too many requests" in message.lower() or "requests per second" in message.lower():
            message = "翻译服务暂时限流，请等待几秒后再试。"
        st.session_state["translation_message"] = f"翻译失败：{message}"


def cancel_translation():
    original = st.session_state.get("pre_translation_text", "")
    if original:
        st.session_state["ocr_text"] = original
        st.session_state["translation_message"] = "已取消翻译，恢复翻译前文本。"
    else:
        st.session_state["translation_message"] = "没有可以恢复的翻译前文本。"
    st.session_state["can_cancel_translation"] = False


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


def dataframe_to_excel_bytes(df: pd.DataFrame, sheet_name: str = "results") -> bytes:
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    return output.getvalue()


def current_result_dataframe(record: dict) -> pd.DataFrame:
    return pd.DataFrame(flatten_history([record]))

if "ocr_text" not in st.session_state:
    st.session_state["ocr_text"] = ""
if "translation_message" not in st.session_state:
    st.session_state["translation_message"] = ""
if "pre_translation_text" not in st.session_state:
    st.session_state["pre_translation_text"] = ""
if "can_cancel_translation" not in st.session_state:
    st.session_state["can_cancel_translation"] = False
if "current_result" not in st.session_state:
    st.session_state["current_result"] = None

st.title("📰 拍照识别 + 新闻/评论自动分类")
st.caption("上传截图 → EasyOCR 多语言识别 → 清洗/翻译 → TextCNN 分类")

history_records = load_history(HISTORY_PATH)

with st.sidebar:
    st.header("设置")

    selected_group_label = st.selectbox(
        "OCR 识别语言组",
        options=list(OCR_LANGUAGE_GROUPS.keys()),
        index=0,
        key="ocr_language_group_v4",
        help="一次只加载一个模型组，避免 Streamlit Cloud 免费实例内存不足。",
    )
    selected_codes = OCR_LANGUAGE_GROUPS[selected_group_label]
    language_groups = (selected_codes,)
    st.caption(f"当前模型：{selected_group_label}")
    st.caption("云端使用轻量 Tesseract OCR；本地使用 EasyOCR。切换语言后重新上传即可。")

    ocr_model_dir = st.text_input(
        "EasyOCR 模型目录",
        value=str(DEFAULT_OCR_MODEL_DIR),
    )
    min_confidence = st.slider(
        "OCR 最低置信度",
        min_value=0.0,
        max_value=1.0,
        value=0.3,
        step=0.05,
    )
    classifier_path = st.text_input(
        "分类模型文件",
        value=str(DEFAULT_CLASSIFIER_PATH),
    )
    st.info("在线翻译需要网络；翻译结果会替换当前文本框内容。")

    st.divider()
    st.header("历史记录")
    if history_records:
        st.caption(f"共 {len(history_records)} 条，显示最近 10 条")
        for record in reversed(history_records[-10:]):
            timestamp = record.get("timestamp", "")
            label = record.get("predicted_label", "未知")
            probability = float(record.get("predicted_probability", 0.0) or 0.0)
            with st.expander(f"{timestamp} | {label} | {probability:.1%}"):
                st.write(f"图片：{record.get('image_name', '')}")
                preview = record.get("classification_text") or record.get("ocr_text") or ""
                st.text(preview[:300])

        history_df = pd.DataFrame(flatten_history(history_records))
        csv_name = f"classification_history_{datetime.now():%Y%m%d_%H%M%S}.csv"
        excel_name = f"classification_history_{datetime.now():%Y%m%d_%H%M%S}.xlsx"
        st.download_button(
            "导出全部历史 CSV",
            data=dataframe_to_csv_bytes(history_df),
            file_name=csv_name,
            mime="text/csv",
            width="stretch",
        )
        st.download_button(
            "导出全部历史 Excel",
            data=dataframe_to_excel_bytes(history_df),
            file_name=excel_name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
        )
        if st.button("清空历史记录", key="clear_history", width="stretch"):
            clear_history(HISTORY_PATH)
            st.session_state["current_result"] = None
            st.rerun()
    else:
        st.info("暂无历史记录。完成一次分类后会自动保存。")

uploaded_file = st.file_uploader(
    "上传新闻或评论截图",
    type=["png", "jpg", "jpeg", "bmp", "webp"],
)

if uploaded_file is not None:
    image_bytes = uploaded_file.getvalue()
    cache_payload = (
        image_bytes
        + "|".join(selected_codes).encode("utf-8")
        + f"|{min_confidence:.2f}".encode("utf-8")
    )
    ocr_cache_key = hashlib.md5(cache_payload).hexdigest()

    left, right = st.columns([1, 1])
    with left:
        st.subheader("原图")
        st.image(image_bytes, width="stretch")

    with right:
        st.subheader("OCR 识别结果")

        if not language_groups:
            st.warning("请至少选择一种 OCR 识别语言。")
        elif st.session_state.get("ocr_hash") != ocr_cache_key:
            with st.spinner("正在使用所选语言识别图片中的文字..."):
                try:
                    ocr_service = get_ocr_service(
                        ocr_model_dir,
                        min_confidence,
                        language_groups,
                    )
                    ocr_result = ocr_service.extract(
                        image_bytes,
                        min_confidence=min_confidence,
                    )
                    st.session_state["ocr_hash"] = ocr_cache_key
                    st.session_state["ocr_text"] = ocr_result.text
                    st.session_state["ocr_confidence"] = ocr_result.average_confidence
                    st.session_state["ocr_warnings"] = getattr(ocr_service, "last_errors", [])
                    st.session_state["translation_message"] = ""
                    st.session_state["pre_translation_text"] = ""
                    st.session_state["can_cancel_translation"] = False
                    st.session_state["current_result"] = None
                except Exception as exc:
                    st.error(f"OCR 识别失败：{exc}")
                    st.session_state["ocr_hash"] = ocr_cache_key
                    st.session_state["ocr_text"] = ""
                    st.session_state["ocr_confidence"] = 0.0
                    st.session_state["ocr_warnings"] = []
                    st.session_state["translation_message"] = ""
                    st.session_state["pre_translation_text"] = ""
                    st.session_state["can_cancel_translation"] = False
                    st.session_state["current_result"] = None

        for warning in st.session_state.get("ocr_warnings", []):
            st.warning(f"部分语言模型提示：{warning}")

        ocr_text = st.text_area(
            "可以手动修改识别结果",
            key="ocr_text",
            height=240,
        )

        translate_col1, translate_col2, translate_col3 = st.columns([1, 1, 1])
        with translate_col1:
            st.button(
                "翻译成中文",
                on_click=translate_current_text,
                args=("zh",),
                width="stretch",
                help="使用免费在线翻译接口，把当前文本框内容翻译成中文。",
            )
        with translate_col2:
            st.button(
                "翻译成英文",
                on_click=translate_current_text,
                args=("en",),
                width="stretch",
                help="使用免费在线翻译接口，把当前文本框内容翻译成英文。",
            )
        with translate_col3:
            st.button(
                "取消翻译",
                on_click=cancel_translation,
                width="stretch",
                disabled=not st.session_state.get("can_cancel_translation", False),
                help="恢复翻译前的 OCR 文本。",
            )
        st.caption("在线翻译需要网络，翻译结果会替换当前文本框内容；可点击“取消翻译”恢复原文。")

        if st.session_state.get("translation_message"):
            st.info(st.session_state["translation_message"])

        action_col1, action_col2 = st.columns([1, 1])
        with action_col1:
            st.button(
                "一键清洗",
                on_click=clean_current_text,
                width="stretch",
                help="去除多余空格、换行符以及 |、/ 等特殊分隔符。",
            )
        with action_col2:
            title_only = st.checkbox(
                "仅用标题分类",
                value=False,
                help="自动跳过状态栏、来源信息和正文，只提取标题送入分类模型。",
            )

        classification_text = prepare_classification_text(
            st.session_state.get("ocr_text", ""),
            title_only=title_only,
        )

        ocr_conf = float(st.session_state.get("ocr_confidence", 0.0))
        st.write(f"OCR 平均置信度：{ocr_conf:.2%}")
        st.write(f"当前文本长度：{len(st.session_state.get('ocr_text', ''))} 字")
        st.write(f"实际分类文本长度：{len(classification_text)} 字")

        if title_only:
            st.write("自动提取的标题：")
            st.text(classification_text or "（未提取到标题）")

        with st.expander("查看实际送入分类模型的文本"):
            st.text(classification_text or "（当前分类文本为空）")

    st.divider()
    if st.button("开始分类", type="primary", width="stretch"):
        if not classification_text.strip():
            st.warning("分类文本为空，请重新上传图片、点击一键清洗或手动输入文字。")
        else:
            checkpoint = Path(classifier_path)
            if not checkpoint.exists():
                st.error(
                    f"找不到分类模型：{checkpoint}\n\n"
                    "请先准备 THUCNews 数据并运行训练脚本，"
                    "或者把 .pt 模型放到 models/textcnn.pt。"
                )
            else:
                with st.spinner("正在分类..."):
                    try:
                        classifier = get_classifier(str(checkpoint))
                        predictions = classifier.predict(classification_text, topk=3)
                        best_label, best_score = predictions[0]
                        ocr_conf = float(st.session_state.get("ocr_confidence", 0.0))

                        record = {
                            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "image_name": uploaded_file.name,
                            "ocr_text": st.session_state.get("ocr_text", ""),
                            "classification_text": classification_text,
                            "predicted_label": best_label,
                            "predicted_probability": float(best_score),
                            "top3": [[label, float(score)] for label, score in predictions],
                            "ocr_confidence": ocr_conf,
                        }
                        st.session_state["current_result"] = record
                        append_history(record, HISTORY_PATH)

                        st.success(
                            f"预测类别：**{best_label}**　置信度：**{best_score:.2%}**"
                        )

                        chart_df = pd.DataFrame(
                            predictions,
                            columns=["类别", "概率"],
                        )
                        chart_df["概率"] = chart_df["概率"].round(4)
                        st.subheader("Top-3 概率")
                        st.bar_chart(chart_df.set_index("类别"))
                        st.dataframe(
                            chart_df,
                            width="stretch",
                            hide_index=True,
                        )
                    except Exception as exc:
                        st.error(f"分类失败：{exc}")

    if st.session_state.get("current_result"):
        current_df = current_result_dataframe(st.session_state["current_result"])
        st.subheader("导出本次结果")
        export_col1, export_col2 = st.columns([1, 1])
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        with export_col1:
            st.download_button(
                "下载本次结果 CSV",
                data=dataframe_to_csv_bytes(current_df),
                file_name=f"classification_result_{stamp}.csv",
                mime="text/csv",
                width="stretch",
            )
        with export_col2:
            st.download_button(
                "下载本次结果 Excel",
                data=dataframe_to_excel_bytes(current_df),
                file_name=f"classification_result_{stamp}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
            )
else:
    st.info("请先上传一张包含新闻标题、正文或评论内容的图片。")











