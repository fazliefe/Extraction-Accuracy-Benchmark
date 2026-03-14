"""Genel metin benzerliği ve doğruluk metrikleri."""
import re
from typing import Optional

import Levenshtein
from rouge_score import rouge_scorer


def normalize_text(text: str) -> str:
    """Metni karşılaştırma için normalize et."""
    text = text.lower().strip()
    text = re.sub(r'\s+', ' ', text)  # Çoklu boşlukları tek boşluğa çevir
    text = re.sub(r'[^\w\s\$\\\{\}\(\)\[\]\+\-\*\/\=\.\,\;\:\!\?]', '', text)
    return text


def levenshtein_similarity(text1: str, text2: str) -> float:
    """
    İki metin arasındaki Levenshtein benzerliğini hesapla.

    Returns:
        0.0 - 1.0 arası benzerlik skoru
    """
    if not text1 and not text2:
        return 1.0
    if not text1 or not text2:
        return 0.0

    t1 = normalize_text(text1)
    t2 = normalize_text(text2)

    return Levenshtein.ratio(t1, t2)


def rouge_scores(prediction: str, reference: str) -> dict:
    """
    ROUGE skorlarını hesapla.

    Returns:
        Dict: rouge1, rouge2, rougeL skorları (precision, recall, fmeasure)
    """
    if not prediction or not reference:
        return {
            "rouge1": {"precision": 0, "recall": 0, "fmeasure": 0},
            "rouge2": {"precision": 0, "recall": 0, "fmeasure": 0},
            "rougeL": {"precision": 0, "recall": 0, "fmeasure": 0},
        }

    scorer = rouge_scorer.RougeScorer(['rouge1', 'rouge2', 'rougeL'], use_stemmer=False)
    scores = scorer.score(reference, prediction)

    return {
        key: {
            "precision": round(score.precision, 4),
            "recall": round(score.recall, 4),
            "fmeasure": round(score.fmeasure, 4),
        }
        for key, score in scores.items()
    }


def word_overlap_score(text1: str, text2: str) -> float:
    """
    Kelime bazında örtüşme skoru (Jaccard similarity).

    Returns:
        0.0 - 1.0 arası skor
    """
    if not text1 and not text2:
        return 1.0
    if not text1 or not text2:
        return 0.0

    words1 = set(normalize_text(text1).split())
    words2 = set(normalize_text(text2).split())

    if not words1 and not words2:
        return 1.0

    intersection = words1 & words2
    union = words1 | words2

    return len(intersection) / len(union) if union else 0.0


def character_accuracy(prediction: str, reference: str) -> float:
    """
    Karakter bazında doğruluk.

    Returns:
        0.0 - 1.0 arası skor
    """
    if not reference:
        return 1.0 if not prediction else 0.0

    pred_chars = list(normalize_text(prediction))
    ref_chars = list(normalize_text(reference))

    # Levenshtein mesafesi
    distance = Levenshtein.distance(
        normalize_text(prediction),
        normalize_text(reference)
    )

    max_len = max(len(pred_chars), len(ref_chars))
    if max_len == 0:
        return 1.0

    return max(0.0, 1.0 - distance / max_len)


def content_completeness(prediction: str, reference: str) -> float:
    """
    İçerik bütünlüğü - referanstaki kelimelerin yüzde kaçı tahmin edilen metinde var.

    Returns:
        0.0 - 1.0 arası skor
    """
    if not reference:
        return 1.0

    ref_words = set(normalize_text(reference).split())
    pred_words = set(normalize_text(prediction).split())

    if not ref_words:
        return 1.0

    found = ref_words & pred_words
    return len(found) / len(ref_words)


def compute_all_metrics(prediction: str, reference: str) -> dict:
    """
    Tüm metrikleri hesapla ve tek bir dict olarak döndür.
    """
    rouge = rouge_scores(prediction, reference)

    return {
        "levenshtein_similarity": round(levenshtein_similarity(prediction, reference), 4),
        "word_overlap": round(word_overlap_score(prediction, reference), 4),
        "character_accuracy": round(character_accuracy(prediction, reference), 4),
        "content_completeness": round(content_completeness(prediction, reference), 4),
        "rouge1_f": rouge["rouge1"]["fmeasure"],
        "rouge2_f": rouge["rouge2"]["fmeasure"],
        "rougeL_f": rouge["rougeL"]["fmeasure"],
    }
