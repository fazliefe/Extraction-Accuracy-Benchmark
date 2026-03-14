"""Merkezi konfigürasyon dosyası."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Proje kök dizini
PROJECT_ROOT = Path(__file__).parent

# API Keys
LLAMA_CLOUD_API_KEY = os.getenv("LLAMA_CLOUD_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# Dizin yapılandırması
TEST_DOCUMENTS_DIR = PROJECT_ROOT / "test_documents"
GROUND_TRUTH_DIR = PROJECT_ROOT / "ground_truth"
RESULTS_DIR = PROJECT_ROOT / "results"
VECTORSTORE_DIR = PROJECT_ROOT / "vectorstore_data"

# Dizinleri oluştur
for d in [TEST_DOCUMENTS_DIR, GROUND_TRUTH_DIR, RESULTS_DIR, VECTORSTORE_DIR]:
    d.mkdir(exist_ok=True)

# Docling ayarları
DOCLING_CONFIG = {
    "ocr_enabled": True,
    "table_structure": True,
    "formula_detection": True,
}

# LlamaParse ayarları
LLAMAPARSE_CONFIG = {
    "result_type": "markdown",
    "num_workers": 1,
    "language": "tr",
    "parsing_instruction": (
        "Bu belge matematiksel formüller, tablolar ve teknik içerik barındırabilir. "
        "Formülleri LaTeX formatında çıkar. Tabloları markdown tablo formatında koru. "
        "Tüm metni düzgün şekilde dönüştür."
    ),
}

# RAG Pipeline ayarları
RAG_CONFIG = {
    "embedding_model": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    "chunk_size": 500,
    "chunk_overlap": 50,
    "top_k": 5,
    "llm_model": "llama-3.3-70b-versatile",
    "temperature": 0.1,
}

# Streamlit ayarları
STREAMLIT_CONFIG = {
    "page_title": "Docling vs LlamaParse Karşılaştırma",
    "page_icon": "📄",
    "layout": "wide",
}
