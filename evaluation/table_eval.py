"""Tablo karşılaştırma metrikleri."""
import re
from typing import Optional

import Levenshtein


def parse_markdown_table(markdown: str) -> list[list[str]]:
    """
    Markdown tablosunu 2D liste olarak parse et.

    Args:
        markdown: Markdown tablo metni

    Returns:
        2D liste (satırlar x sütunlar)
    """
    if not markdown or not markdown.strip():
        return []

    lines = [l.strip() for l in markdown.strip().split('\n') if l.strip()]
    table = []

    for line in lines:
        # Ayırıcı satırı atla (|---|---|)
        if all(c in '-| :' for c in line):
            continue

        # Hücreleri ayır
        cells = [c.strip() for c in line.split('|')]
        # Baş ve sondaki boş hücreleri kaldır
        if cells and cells[0] == '':
            cells = cells[1:]
        if cells and cells[-1] == '':
            cells = cells[:-1]

        if cells:
            table.append(cells)

    return table


def table_structure_accuracy(pred_table: list[list[str]], truth_table: list[list[str]]) -> float:
    """
    Tablo yapısının doğruluğu (satır/sütun boyutu eşleşmesi).

    Returns:
        0.0 - 1.0 arası skor
    """
    if not truth_table:
        return 1.0 if not pred_table else 0.0

    truth_rows = len(truth_table)
    truth_cols = len(truth_table[0]) if truth_table else 0
    pred_rows = len(pred_table)
    pred_cols = len(pred_table[0]) if pred_table else 0

    row_score = 1.0 - abs(truth_rows - pred_rows) / max(truth_rows, pred_rows, 1)
    col_score = 1.0 - abs(truth_cols - pred_cols) / max(truth_cols, pred_cols, 1)

    return (row_score + col_score) / 2.0


def cell_content_accuracy(pred_table: list[list[str]], truth_table: list[list[str]]) -> float:
    """
    Hücre içeriği doğruluğu - eşleşen hücrelerdeki benzerlik ortalaması.

    Returns:
        0.0 - 1.0 arası skor
    """
    if not truth_table:
        return 1.0 if not pred_table else 0.0

    total_cells = 0
    total_similarity = 0.0

    min_rows = min(len(pred_table), len(truth_table))

    for i in range(min_rows):
        min_cols = min(len(pred_table[i]), len(truth_table[i]))
        for j in range(min_cols):
            pred_cell = pred_table[i][j].strip().lower()
            truth_cell = truth_table[i][j].strip().lower()
            total_similarity += Levenshtein.ratio(pred_cell, truth_cell)
            total_cells += 1

    # Eksik hücreler için ceza
    truth_total = sum(len(row) for row in truth_table)
    if truth_total > total_cells:
        missing = truth_total - total_cells
        total_cells += missing
        # Eksik hücreler 0 benzerlik

    return total_similarity / total_cells if total_cells > 0 else 0.0


def table_f1_score(pred_table: list[list[str]], truth_table: list[list[str]]) -> dict:
    """
    Tablo F1 skoru hesapla.

    Bir hücreyi "doğru" kabul etmek için %80'den fazla benzerlik gerekli.

    Returns:
        Dict: precision, recall, f1
    """
    threshold = 0.8

    truth_cells = set()
    pred_cells = set()

    for i, row in enumerate(truth_table):
        for j, cell in enumerate(row):
            truth_cells.add((i, j, cell.strip().lower()))

    for i, row in enumerate(pred_table):
        for j, cell in enumerate(row):
            pred_cells.add((i, j, cell.strip().lower()))

    # True positives: eşleşen hücreler
    tp = 0
    for ti, tj, tc in truth_cells:
        for pi, pj, pc in pred_cells:
            if ti == pi and tj == pj and Levenshtein.ratio(tc, pc) >= threshold:
                tp += 1
                break

    precision = tp / len(pred_cells) if pred_cells else 0.0
    recall = tp / len(truth_cells) if truth_cells else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0

    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def evaluate_tables(pred_tables: list, truth_tables: list) -> dict:
    """
    Tablo listelerini karşılaştır.

    Args:
        pred_tables: Tahmin edilen tablolar [{"markdown": "..."}]
        truth_tables: Gerçek tablolar [{"markdown": "..."}]

    Returns:
        Dict: Tablo değerlendirme sonuçları
    """
    if not truth_tables:
        return {
            "total_truth": 0,
            "total_predicted": len(pred_tables),
            "avg_structure_accuracy": 0.0,
            "avg_cell_accuracy": 0.0,
            "avg_f1": 0.0,
            "details": [],
        }

    details = []
    structure_scores = []
    cell_scores = []
    f1_scores = []

    for i, truth_t in enumerate(truth_tables):
        truth_md = truth_t.get("markdown", "")
        truth_parsed = parse_markdown_table(truth_md)

        # En iyi eşleşen pred tablosunu bul
        best_score = -1
        best_detail = None

        for j, pred_t in enumerate(pred_tables):
            pred_md = pred_t.get("markdown", "")
            pred_parsed = parse_markdown_table(pred_md)

            struct_acc = table_structure_accuracy(pred_parsed, truth_parsed)
            cell_acc = cell_content_accuracy(pred_parsed, truth_parsed)
            f1 = table_f1_score(pred_parsed, truth_parsed)
            combined = (struct_acc + cell_acc + f1["f1"]) / 3.0

            if combined > best_score:
                best_score = combined
                best_detail = {
                    "truth_index": i,
                    "pred_index": j,
                    "truth_size": f"{len(truth_parsed)}x{len(truth_parsed[0]) if truth_parsed else 0}",
                    "pred_size": f"{len(pred_parsed)}x{len(pred_parsed[0]) if pred_parsed else 0}",
                    "structure_accuracy": round(struct_acc, 4),
                    "cell_accuracy": round(cell_acc, 4),
                    "f1": f1,
                }

        if best_detail:
            details.append(best_detail)
            structure_scores.append(best_detail["structure_accuracy"])
            cell_scores.append(best_detail["cell_accuracy"])
            f1_scores.append(best_detail["f1"]["f1"])

    return {
        "total_truth": len(truth_tables),
        "total_predicted": len(pred_tables),
        "avg_structure_accuracy": round(sum(structure_scores) / len(structure_scores), 4) if structure_scores else 0.0,
        "avg_cell_accuracy": round(sum(cell_scores) / len(cell_scores), 4) if cell_scores else 0.0,
        "avg_f1": round(sum(f1_scores) / len(f1_scores), 4) if f1_scores else 0.0,
        "details": details,
    }
