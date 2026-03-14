"""Matematiksel formül karşılaştırma metrikleri."""
import re
from typing import Optional

import Levenshtein


def normalize_latex(latex: str) -> str:
    """LaTeX formülünü normalize et."""
    if not latex:
        return ""

    s = latex.strip()
    # Dış $, $$, \[, \], \(, \) işaretlerini kaldır
    s = re.sub(r'^\$\$|\$\$$', '', s)
    s = re.sub(r'^\$|\$$', '', s)
    s = re.sub(r'^\\\[|\\\]$', '', s)
    s = re.sub(r'^\\\(|\\\)$', '', s)

    # Boşlukları normalize et
    s = re.sub(r'\s+', ' ', s).strip()

    # Yaygın eşdeğerlikleri normalize et
    s = s.replace(r'\left(', '(').replace(r'\right)', ')')
    s = s.replace(r'\left[', '[').replace(r'\right]', ']')
    s = s.replace(r'\left\{', r'\{').replace(r'\right\}', r'\}')
    s = s.replace(r'\cdot', r'\times')

    return s


def latex_similarity(pred_latex: str, truth_latex: str) -> float:
    """
    İki LaTeX formülü arasındaki benzerliği hesapla.

    Returns:
        0.0 - 1.0 arası benzerlik skoru
    """
    pred_norm = normalize_latex(pred_latex)
    truth_norm = normalize_latex(truth_latex)

    if not pred_norm and not truth_norm:
        return 1.0
    if not pred_norm or not truth_norm:
        return 0.0

    return Levenshtein.ratio(pred_norm, truth_norm)


def extract_math_tokens(latex: str) -> set:
    """LaTeX'ten mathematiksel token'ları çıkar."""
    normalized = normalize_latex(latex)

    # Komutları çıkar
    commands = set(re.findall(r'\\[a-zA-Z]+', normalized))

    # Operatörleri çıkar
    operators = set(re.findall(r'[\+\-\*\/\=\<\>\^\_]', normalized))

    # Rakamları çıkar
    numbers = set(re.findall(r'\d+\.?\d*', normalized))

    # Değişkenleri çıkar
    variables = set(re.findall(r'(?<!\\)[a-zA-Z](?![a-zA-Z])', normalized))

    return commands | operators | numbers | variables


def formula_structure_match(pred: str, truth: str) -> float:
    """
    Formül yapısının eşleşme oranı (token bazlı).

    Returns:
        0.0 - 1.0 arası skor
    """
    pred_tokens = extract_math_tokens(pred)
    truth_tokens = extract_math_tokens(truth)

    if not truth_tokens:
        return 1.0 if not pred_tokens else 0.0

    intersection = pred_tokens & truth_tokens
    union = pred_tokens | truth_tokens

    return len(intersection) / len(union) if union else 0.0


def formula_exact_match(pred: str, truth: str) -> bool:
    """Formüllerin tam eşleşip eşleşmediği."""
    return normalize_latex(pred) == normalize_latex(truth)


def evaluate_formulas(pred_formulas: list, truth_formulas: list) -> dict:
    """
    Formül listelerini karşılaştır.

    Args:
        pred_formulas: Tahmin edilen formüller [{"latex": "..."}]
        truth_formulas: Gerçek formüller [{"latex": "..."}]

    Returns:
        Dict: Formül değerlendirme sonuçları
    """
    if not truth_formulas:
        return {
            "total_truth": 0,
            "total_predicted": len(pred_formulas),
            "exact_matches": 0,
            "avg_similarity": 0.0,
            "avg_structure_match": 0.0,
            "formula_recall": 0.0,
            "details": [],
        }

    pred_latex_list = [f.get("latex", "") for f in pred_formulas if "latex" in f]
    truth_latex_list = [f.get("latex", "") for f in truth_formulas if "latex" in f]

    exact_matches = 0
    similarities = []
    structure_matches = []
    details = []

    for i, truth_latex in enumerate(truth_latex_list):
        best_sim = 0.0
        best_struct = 0.0
        best_pred = ""
        is_exact = False

        for pred_latex in pred_latex_list:
            sim = latex_similarity(pred_latex, truth_latex)
            struct = formula_structure_match(pred_latex, truth_latex)
            exact = formula_exact_match(pred_latex, truth_latex)

            if sim > best_sim:
                best_sim = sim
                best_struct = struct
                best_pred = pred_latex
                is_exact = exact

        if is_exact:
            exact_matches += 1

        similarities.append(best_sim)
        structure_matches.append(best_struct)

        details.append({
            "truth": truth_latex,
            "best_prediction": best_pred,
            "similarity": round(best_sim, 4),
            "structure_match": round(best_struct, 4),
            "exact_match": is_exact,
        })

    return {
        "total_truth": len(truth_latex_list),
        "total_predicted": len(pred_latex_list),
        "exact_matches": exact_matches,
        "avg_similarity": round(sum(similarities) / len(similarities), 4) if similarities else 0.0,
        "avg_structure_match": round(sum(structure_matches) / len(structure_matches), 4) if structure_matches else 0.0,
        "formula_recall": round(exact_matches / len(truth_latex_list), 4) if truth_latex_list else 0.0,
        "details": details,
    }
