"""NLP preprocessing, TF-IDF vectorization, numerical normalization, and ML evaluation."""
from __future__ import annotations

import csv
import functools
import re
from pathlib import Path
from typing import Any

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.feature_extraction.text import TfidfVectorizer

DATASET_PATH = Path(__file__).resolve().parent.parent / "data" / "creator_intent_dataset.csv"

STOP_WORDS = frozenset({
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "am", "for", "to",
    "of", "in", "on", "at", "by", "with", "about", "into", "from", "around", "my",
    "me", "i", "we", "our", "your", "you", "this", "that", "these", "it", "its",
    "and", "or", "but", "so", "if", "can", "could", "would", "should", "will",
    "please", "need", "want", "give", "make", "tell", "what", "how", "why", "which",
    "help", "using", "based", "over", "next",
})

PLATFORMS = ("Instagram", "YouTube", "TikTok", "Other")


def clean_and_tokenize(text: str) -> dict[str, Any]:
    """Lowercase, strip URLs/punctuation, tokenize, and remove stop words."""
    raw = str(text or "")
    no_urls = re.sub(r"https?://\S+", " ", raw.lower())
    alnum_only = re.sub(r"[^a-z0-9\s]", " ", no_urls)
    raw_tokens = [tok for tok in alnum_only.split() if len(tok) > 1]
    filtered_tokens = [tok for tok in raw_tokens if tok not in STOP_WORDS]
    return {
        "raw_length": len(raw),
        "raw_tokens": raw_tokens,
        "cleaned_tokens": filtered_tokens,
        "cleaned_text": " ".join(filtered_tokens),
        "removed_stop_words": len(raw_tokens) - len(filtered_tokens),
    }


def parse_duration_seconds(duration_text: str | int | float | None) -> float:
    """Convert studio duration labels such as '30-45 sec' or '8-12 min' into seconds."""
    if isinstance(duration_text, (int, float)):
        return max(0.0, float(duration_text))
    raw = str(duration_text or "").strip().lower()
    if not raw or "not applicable" in raw:
        return 0.0
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", raw)]
    if not nums:
        return 30.0
    avg = sum(nums[:2]) / min(len(nums), 2)
    return avg * 60.0 if "min" in raw else avg


def _encode_row_features(
    cleaned_text: str,
    platform: str,
    duration_sec: float,
    historical_ctr: float,
    posting_hour: int,
    has_cta: int,
) -> list[float]:
    plat = platform if platform in PLATFORMS else "Other"
    tok_count = float(len(cleaned_text.split()))
    return [
        float(duration_sec),
        float(historical_ctr),
        float(posting_hour),
        float(has_cta),
        tok_count,
        1.0 if plat == "Instagram" else 0.0,
        1.0 if plat == "YouTube" else 0.0,
        1.0 if plat == "TikTok" else 0.0,
        1.0 if plat == "Other" else 0.0,
    ]


def _load_dataset(path: Path = DATASET_PATH) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


@functools.lru_cache(maxsize=1)
def get_pipeline_bundle() -> dict[str, Any]:
    """Load dataset, preprocess text & features, split 70/20/10, train and evaluate models."""
    rows = _load_dataset()
    cleaned_texts: list[str] = []
    num_features: list[list[float]] = []
    intents: list[str] = []
    engagements: list[float] = []

    for row in rows:
        prep = clean_and_tokenize(row["prompt_text"])
        cleaned_texts.append(prep["cleaned_text"])
        num_features.append(
            _encode_row_features(
                cleaned_text=prep["cleaned_text"],
                platform=row["platform"],
                duration_sec=float(row["duration_sec"]),
                historical_ctr=float(row["historical_ctr"]),
                posting_hour=int(row["posting_hour"]),
                has_cta=int(row["has_cta"]),
            )
        )
        intents.append(row["intent"])
        engagements.append(float(row["engagement_rate"]))

    label_encoder = LabelEncoder()
    y_cls = label_encoder.fit_transform(intents)
    y_reg = np.array(engagements, dtype=float)
    indices = np.arange(len(rows))

    # Exact 70% train / 20% validation / 10% test stratified split
    idx_train, idx_temp, y_train, y_temp = train_test_split(
        indices, y_cls, test_size=0.30, stratify=y_cls, random_state=42
    )
    idx_val, idx_test, _, _ = train_test_split(
        idx_temp, y_temp, test_size=(1.0 / 3.0), stratify=y_temp, random_state=42
    )

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=450, sublinear_tf=True)
    X_tfidf_train = vectorizer.fit_transform([cleaned_texts[i] for i in idx_train])
    X_tfidf_val = vectorizer.transform([cleaned_texts[i] for i in idx_val])
    X_tfidf_test = vectorizer.transform([cleaned_texts[i] for i in idx_test])

    scaler = StandardScaler()
    X_num_all = np.array(num_features, dtype=float)
    X_num_train = scaler.fit_transform(X_num_all[idx_train])
    X_num_val = scaler.transform(X_num_all[idx_val])
    X_num_test = scaler.transform(X_num_all[idx_test])

    X_train = hstack([X_tfidf_train, csr_matrix(X_num_train)])
    X_val = hstack([X_tfidf_val, csr_matrix(X_num_val)])
    X_test = hstack([X_tfidf_test, csr_matrix(X_num_test)])

    classifier = LogisticRegression(max_iter=1000, C=2.0, random_state=42)
    classifier.fit(X_tfidf_train, y_cls[idx_train])

    regressor = Ridge(alpha=1.5, random_state=42)
    regressor.fit(X_train, y_reg[idx_train])

    def _cls_metrics(X_split: Any, y_true: np.ndarray) -> dict[str, Any]:
        preds = classifier.predict(X_split)
        probs = classifier.predict_proba(X_split)
        return {
            "samples": int(len(y_true)),
            "accuracy": round(float(accuracy_score(y_true, preds)), 4),
            "precision_macro": round(float(precision_score(y_true, preds, average="macro", zero_division=0)), 4),
            "recall_macro": round(float(recall_score(y_true, preds, average="macro", zero_division=0)), 4),
            "f1_macro": round(float(f1_score(y_true, preds, average="macro", zero_division=0)), 4),
            "roc_auc_ovr_macro": round(float(roc_auc_score(y_true, probs, multi_class="ovr", average="macro")), 4),
            "confusion_matrix": confusion_matrix(y_true, preds).tolist(),
        }

    def _reg_metrics(X_split: Any, y_true: np.ndarray) -> dict[str, Any]:
        preds = regressor.predict(X_split)
        return {
            "samples": int(len(y_true)),
            "mae": round(float(mean_absolute_error(y_true, preds)), 4),
            "rmse": round(float(root_mean_squared_error(y_true, preds)), 4),
            "r2": round(float(r2_score(y_true, preds)), 4),
        }

    report = {
        "dataset": {
            "path": str(DATASET_PATH.name),
            "total_samples": len(rows),
            "classes": label_encoder.classes_.tolist(),
            "split_ratio": "70% Train / 20% Validation / 10% Test",
            "split_counts": {
                "train": int(len(idx_train)),
                "validation": int(len(idx_val)),
                "test": int(len(idx_test)),
            },
        },
        "preprocessing": {
            "text_cleaning": "Lowercasing, URL removal, regex punctuation stripping, custom creator stop-word filtering",
            "vectorization": f"TF-IDF (1-2 n-grams, vocabulary_size={len(vectorizer.vocabulary_)})",
            "numerical_encoding": "StandardScaler on [duration_sec, historical_ctr, posting_hour, has_cta, token_count] + One-Hot platform encoding",
        },
        "classification_metrics": {
            "model": "LogisticRegression (multinomial TF-IDF n-grams)",
            "validation": _cls_metrics(X_tfidf_val, y_cls[idx_val]),
            "test": _cls_metrics(X_tfidf_test, y_cls[idx_test]),
        },
        "regression_metrics": {
            "model": "Ridge Regression (engagement_rate % estimator)",
            "validation": _reg_metrics(X_val, y_reg[idx_val]),
            "test": _reg_metrics(X_test, y_reg[idx_test]),
        },
    }

    return {
        "vectorizer": vectorizer,
        "scaler": scaler,
        "label_encoder": label_encoder,
        "classifier": classifier,
        "regressor": regressor,
        "report": report,
    }


def get_evaluation_report() -> dict[str, Any]:
    """Return cached NLP/ML preprocessing and 70/20/10 evaluation metrics."""
    return get_pipeline_bundle()["report"]


def analyze_request(
    prompt_text: str,
    platform: str = "Instagram",
    duration: str | float | int | None = "30-45 sec",
    historical_ctr: float = 4.8,
    posting_hour: int = 18,
    has_cta: int = 1,
) -> dict[str, Any]:
    """Run text preprocessing, TF-IDF vectorization, feature scaling, intent & engagement prediction."""
    bundle = get_pipeline_bundle()
    prep = clean_and_tokenize(prompt_text)
    duration_sec = parse_duration_seconds(duration)
    raw_num = np.array(
        [_encode_row_features(prep["cleaned_text"], platform, duration_sec, historical_ctr, posting_hour, has_cta)],
        dtype=float,
    )
    X_tfidf = bundle["vectorizer"].transform([prep["cleaned_text"]])
    X_num = bundle["scaler"].transform(raw_num)
    X_vec = hstack([X_tfidf, csr_matrix(X_num)])

    probs = bundle["classifier"].predict_proba(X_tfidf)[0]
    classes = bundle["label_encoder"].classes_
    ranked = sorted(
        [{"intent": str(cls), "probability": round(float(p), 4)} for cls, p in zip(classes, probs)],
        key=lambda item: item["probability"],
        reverse=True,
    )
    predicted_eng = float(np.clip(bundle["regressor"].predict(X_vec)[0], 1.0, 15.0))

    return {
        "raw_length": prep["raw_length"],
        "cleaned_tokens": prep["cleaned_tokens"][:18],
        "cleaned_text": prep["cleaned_text"],
        "removed_stop_words": prep["removed_stop_words"],
        "tfidf_nonzeros": int(X_tfidf.nnz),
        "normalized_features": [round(float(v), 3) for v in X_num[0][:5]],
        "detected_intent": ranked[0]["intent"],
        "confidence": ranked[0]["probability"],
        "top_candidates": ranked[:3],
        "predicted_engagement_pct": round(predicted_eng, 2),
    }
