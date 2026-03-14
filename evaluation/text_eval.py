"""Metin karşılaştırma ve genel doğruluk değerlendirmesi."""
from evaluation.metrics import compute_all_metrics, normalize_text


def evaluate_text(pred_text: str, truth_text: str) -> dict:
    """
    Parse edilen metni ground truth ile karşılaştır.

    Args:
        pred_text: Tahmin edilen (parse edilen) metin
        truth_text: Gerçek (beklenen) metin

    Returns:
        Dict: Tüm metin metrikleri
    """
    metrics = compute_all_metrics(pred_text, truth_text)

    # Ek metin istatistikleri
    pred_words = len(normalize_text(pred_text).split()) if pred_text else 0
    truth_words = len(normalize_text(truth_text).split()) if truth_text else 0

    metrics["pred_word_count"] = pred_words
    metrics["truth_word_count"] = truth_words
    metrics["word_count_ratio"] = round(pred_words / truth_words, 4) if truth_words > 0 else 0.0

    return metrics


def compare_parsers_text(docling_text: str, llamaparse_text: str, truth_text: str = "") -> dict:
    """
    İki parser'ın metin çıktılarını karşılaştır.

    Args:
        docling_text: Docling çıktısı
        llamaparse_text: LlamaParse çıktısı
        truth_text: Opsiyonel ground truth

    Returns:
        Dict: Karşılaştırma sonuçları
    """
    result = {
        "docling_vs_llamaparse": compute_all_metrics(docling_text, llamaparse_text),
        "parser_agreement": {},
    }

    if truth_text:
        result["docling_vs_truth"] = evaluate_text(docling_text, truth_text)
        result["llamaparse_vs_truth"] = evaluate_text(llamaparse_text, truth_text)

        # Hangi parser daha iyi?
        d_score = result["docling_vs_truth"]["levenshtein_similarity"]
        l_score = result["llamaparse_vs_truth"]["levenshtein_similarity"]

        result["winner"] = "Docling" if d_score > l_score else "LlamaParse" if l_score > d_score else "Berabere"
        result["score_diff"] = round(abs(d_score - l_score), 4)

    return result
