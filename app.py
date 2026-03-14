"""
Docling vs LlamaParse Karşılaştırma Uygulaması
================================================
PDF belgelerini Docling ve LlamaParse ile parse edip doğruluk oranlarını
karşılaştıran Streamlit web uygulaması.
"""
import os
import sys
import json
import time
from pathlib import Path
from datetime import datetime

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

# Proje kökünü path'e ekle
sys.path.insert(0, str(Path(__file__).parent))

from config import (
    LLAMA_CLOUD_API_KEY, RESULTS_DIR, TEST_DOCUMENTS_DIR,
    GROUND_TRUTH_DIR, DOCLING_CONFIG, LLAMAPARSE_CONFIG,
    STREAMLIT_CONFIG,
)
from evaluation.metrics import compute_all_metrics
from evaluation.formula_eval import evaluate_formulas
from evaluation.table_eval import evaluate_tables, parse_markdown_table
from evaluation.text_eval import evaluate_text, compare_parsers_text


# ─── Sayfa Konfigürasyonu ───────────────────────────────────────────────
st.set_page_config(
    page_title=STREAMLIT_CONFIG["page_title"],
    page_icon=STREAMLIT_CONFIG["page_icon"],
    layout=STREAMLIT_CONFIG["layout"],
    initial_sidebar_state="expanded",
)


# ─── Custom CSS ─────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    /* Ana tema */
    .stApp {
        font-family: 'Inter', sans-serif;
    }

    /* Header gradient */
    .main-header {
        background: linear-gradient(135deg, #0F0C29 0%, #302B63 50%, #24243e 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        box-shadow: 0 8px 32px rgba(0,0,0,0.3);
    }
    .main-header h1 {
        color: #FFFFFF;
        font-size: 2rem;
        font-weight: 800;
        margin: 0;
        letter-spacing: -0.5px;
    }
    .main-header p {
        color: #A5B4FC;
        font-size: 1rem;
        margin-top: 0.5rem;
        font-weight: 400;
    }

    /* Metrik kartları */
    .metric-card {
        background: linear-gradient(145deg, #1E1B4B, #312E81);
        border: 1px solid rgba(139, 92, 246, 0.3);
        border-radius: 14px;
        padding: 1.4rem;
        text-align: center;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
    }
    .metric-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 8px 25px rgba(139, 92, 246, 0.25);
        border-color: rgba(139, 92, 246, 0.6);
    }
    .metric-card .value {
        font-size: 2rem;
        font-weight: 800;
        background: linear-gradient(135deg, #818CF8, #C084FC);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-card .label {
        color: #A5B4FC;
        font-size: 0.8rem;
        margin-top: 0.4rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    /* Parser karşılaştırma kutuları */
    .parser-box {
        border-radius: 14px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 15px rgba(0,0,0,0.15);
    }
    .parser-box.docling {
        background: linear-gradient(145deg, #064E3B, #065F46);
        border: 1px solid rgba(52, 211, 153, 0.3);
    }
    .parser-box.llamaparse {
        background: linear-gradient(145deg, #7C2D12, #9A3412);
        border: 1px solid rgba(251, 146, 60, 0.3);
    }
    .parser-box h3 {
        color: #FFFFFF;
        font-size: 1.1rem;
        font-weight: 700;
        margin: 0 0 0.3rem 0;
    }
    .parser-box .time {
        color: rgba(255,255,255,0.7);
        font-size: 0.85rem;
    }

    /* Kazanan badge */
    .winner-badge {
        display: inline-block;
        padding: 0.35rem 1rem;
        border-radius: 20px;
        font-weight: 700;
        font-size: 0.85rem;
        letter-spacing: 0.3px;
    }
    .winner-badge.docling {
        background: linear-gradient(135deg, #059669, #10B981);
        color: white;
    }
    .winner-badge.llamaparse {
        background: linear-gradient(135deg, #EA580C, #F97316);
        color: white;
    }
    .winner-badge.tie {
        background: linear-gradient(135deg, #6366F1, #8B5CF6);
        color: white;
    }

    /* Tablo stilleri */
    .comparison-table {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 4px 15px rgba(0,0,0,0.15);
    }
    .comparison-table th {
        background: linear-gradient(135deg, #1E1B4B, #312E81);
        color: #E0E7FF;
        padding: 0.9rem 1rem;
        font-weight: 600;
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .comparison-table td {
        padding: 0.75rem 1rem;
        border-bottom: 1px solid rgba(99, 102, 241, 0.1);
        color: #E2E8F0;
        font-size: 0.9rem;
    }
    .comparison-table tr:nth-child(even) td {
        background: rgba(99, 102, 241, 0.04);
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0F0C29 0%, #1a1640 100%);
    }
    section[data-testid="stSidebar"] .stMarkdown {
        color: #C7D2FE;
    }

    /* Status bilgileri */
    .status-info {
        background: rgba(99, 102, 241, 0.1);
        border-left: 3px solid #6366F1;
        padding: 0.8rem 1.2rem;
        border-radius: 0 8px 8px 0;
        margin: 0.5rem 0;
        color: #C7D2FE;
        font-size: 0.9rem;
    }

    /* Skor barı */
    .score-bar-container {
        background: rgba(30, 27, 75, 0.6);
        border-radius: 8px;
        padding: 0.6rem 1rem;
        margin: 0.3rem 0;
    }
    .score-bar {
        height: 8px;
        border-radius: 4px;
        transition: width 0.8s ease;
    }
    .score-bar.docling { background: linear-gradient(90deg, #059669, #34D399); }
    .score-bar.llamaparse { background: linear-gradient(90deg, #EA580C, #FB923C); }

    /* Tab stilleri */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        padding: 8px 20px;
        font-weight: 600;
    }

    /* File uploader */
    [data-testid="stFileUploader"] {
        border: 2px dashed rgba(139, 92, 246, 0.3);
        border-radius: 12px;
        padding: 1rem;
    }
</style>
""", unsafe_allow_html=True)


# ─── Yardımcı Fonksiyonlar ──────────────────────────────────────────────

def render_header():
    """Ana başlığı render et."""
    st.markdown("""
    <div class="main-header">
        <h1>📄 Docling vs LlamaParse</h1>
        <p>PDF belge ayrıştırıcılarının doğruluk karşılaştırması — Formüller • Tablolar • Metin</p>
    </div>
    """, unsafe_allow_html=True)


def render_metric_card(label: str, value: str, col):
    """Metrik kartı render et."""
    with col:
        st.markdown(f"""
        <div class="metric-card">
            <div class="value">{value}</div>
            <div class="label">{label}</div>
        </div>
        """, unsafe_allow_html=True)


def render_score_comparison(label: str, docling_score: float, llama_score: float):
    """İki parser'ın skorlarını karşılaştırmalı bar ile göster."""
    winner = ""
    if docling_score > llama_score:
        winner = "🟢 Docling"
    elif llama_score > docling_score:
        winner = "🟠 LlamaParse"
    else:
        winner = "🟣 Berabere"

    st.markdown(f"""
    <div class="score-bar-container">
        <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
            <span style="color:#C7D2FE; font-size:0.85rem; font-weight:600;">{label}</span>
            <span style="color:#A5B4FC; font-size:0.8rem;">{winner}</span>
        </div>
        <div style="display:flex; gap:6px; align-items:center;">
            <span style="color:#34D399; font-size:0.75rem; min-width:55px;">D: {docling_score:.1%}</span>
            <div style="flex:1; background:rgba(5,150,105,0.15); border-radius:4px; height:8px;">
                <div class="score-bar docling" style="width:{docling_score*100:.1f}%;"></div>
            </div>
        </div>
        <div style="display:flex; gap:6px; align-items:center; margin-top:3px;">
            <span style="color:#FB923C; font-size:0.75rem; min-width:55px;">L: {llama_score:.1%}</span>
            <div style="flex:1; background:rgba(234,88,12,0.15); border-radius:4px; height:8px;">
                <div class="score-bar llamaparse" style="width:{llama_score*100:.1f}%;"></div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def create_radar_chart(docling_scores: dict, llama_scores: dict) -> go.Figure:
    """Radar chart ile karşılaştırma."""
    categories = list(docling_scores.keys())
    d_values = [docling_scores[c] for c in categories]
    l_values = [llama_scores[c] for c in categories]

    # Döngüyü kapat
    categories += [categories[0]]
    d_values += [d_values[0]]
    l_values += [l_values[0]]

    fig = go.Figure()

    fig.add_trace(go.Scatterpolar(
        r=d_values,
        theta=categories,
        fill='toself',
        name='Docling',
        line_color='#10B981',
        fillcolor='rgba(16, 185, 129, 0.15)',
    ))

    fig.add_trace(go.Scatterpolar(
        r=l_values,
        theta=categories,
        fill='toself',
        name='LlamaParse',
        line_color='#F97316',
        fillcolor='rgba(249, 115, 22, 0.15)',
    ))

    fig.update_layout(
        polar=dict(
            bgcolor='rgba(15, 12, 41, 0.8)',
            radialaxis=dict(
                visible=True,
                range=[0, 1],
                gridcolor='rgba(99, 102, 241, 0.2)',
                linecolor='rgba(99, 102, 241, 0.3)',
                tickfont=dict(color='#A5B4FC', size=10),
            ),
            angularaxis=dict(
                gridcolor='rgba(99, 102, 241, 0.2)',
                linecolor='rgba(99, 102, 241, 0.3)',
                tickfont=dict(color='#C7D2FE', size=11, family='Inter'),
            ),
        ),
        showlegend=True,
        legend=dict(
            font=dict(color='#C7D2FE', size=12, family='Inter'),
            bgcolor='rgba(30, 27, 75, 0.8)',
            bordercolor='rgba(99, 102, 241, 0.3)',
            borderwidth=1,
        ),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(t=30, b=30, l=60, r=60),
        height=420,
    )

    return fig


def create_bar_comparison(metrics: dict, title: str) -> go.Figure:
    """Yan yana bar chart."""
    categories = list(metrics["docling"].keys())
    d_values = [metrics["docling"][c] for c in categories]
    l_values = [metrics["llamaparse"][c] for c in categories]

    fig = go.Figure(data=[
        go.Bar(
            name='Docling',
            x=categories,
            y=d_values,
            marker_color='#10B981',
            marker_line=dict(width=0),
            opacity=0.9,
        ),
        go.Bar(
            name='LlamaParse',
            x=categories,
            y=l_values,
            marker_color='#F97316',
            marker_line=dict(width=0),
            opacity=0.9,
        ),
    ])

    fig.update_layout(
        barmode='group',
        title=dict(text=title, font=dict(color='#E0E7FF', size=16, family='Inter')),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(15, 12, 41, 0.5)',
        font=dict(color='#A5B4FC', family='Inter'),
        xaxis=dict(
            gridcolor='rgba(99, 102, 241, 0.1)',
            tickfont=dict(size=10),
        ),
        yaxis=dict(
            gridcolor='rgba(99, 102, 241, 0.15)',
            range=[0, 1],
            tickformat='.0%',
        ),
        legend=dict(
            bgcolor='rgba(30, 27, 75, 0.8)',
            bordercolor='rgba(99, 102, 241, 0.3)',
            borderwidth=1,
        ),
        margin=dict(t=50, b=40),
        height=380,
    )

    return fig


@st.cache_resource
def get_docling_parser():
    """Docling parser'ı cache'le."""
    from parsers.docling_parser import DoclingParser
    return DoclingParser(config=DOCLING_CONFIG)


@st.cache_resource
def get_llamaparse_parser():
    """LlamaParse parser'ı cache'le."""
    from parsers.llamaparse_parser import LlamaParseParser
    api_key = st.session_state.get("llama_api_key", LLAMA_CLOUD_API_KEY)
    return LlamaParseParser(api_key=api_key, config=LLAMAPARSE_CONFIG)


def save_results(results: dict, filename: str):
    """Sonuçları JSON olarak kaydet."""
    RESULTS_DIR.mkdir(exist_ok=True)
    filepath = RESULTS_DIR / filename
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    return filepath


# ─── Sidebar ────────────────────────────────────────────────────────────

def render_sidebar():
    """Sidebar içeriği."""
    with st.sidebar:
        st.markdown("### ⚙️ Ayarlar")

        # Toplu sayfa işleme limiti
        max_pages_limit = st.number_input(
            "Maksimum İşlenecek Sayfa",
            min_value=1,
            max_value=200,
            value=5,
            key="max_pages_limit",
            help="Çok büyük dosyalarda API ve RAM limitleri için sayfa kırpma yapabilirsiniz."
        )

        st.divider()

        # Ground truth seçenekleri
        st.markdown("### 📋 Ground Truth")
        gt_mode = st.radio(
            "Ground truth modu",
            ["Manuel Giriş", "JSON Dosyası Yükle", "Ground Truth Yok"],
            index=2,
            help="Doğruluk hesaplamak için beklenen çıktıyı belirleyin",
        )
        st.session_state["gt_mode"] = gt_mode

        st.divider()

        st.markdown("### 📊 Geçmiş Sonuçlar")
        if RESULTS_DIR.exists():
            result_files = list(RESULTS_DIR.glob("*.json"))
            if result_files:
                selected = st.selectbox(
                    "Sonuç dosyası",
                    result_files,
                    format_func=lambda x: x.name,
                )
                if st.button("📂 Yükle", use_container_width=True):
                    with open(selected, 'r', encoding='utf-8') as f:
                        st.session_state["loaded_results"] = json.load(f)
                    st.success("Sonuçlar yüklendi!")
            else:
                st.info("Henüz kayıtlı sonuç yok.")

        st.divider()
        st.markdown("""
        <div style="text-align:center; padding: 1rem 0; color: #6366F1; font-size: 0.75rem;">
            Docling vs LlamaParse v1.0<br>
            Doğruluk Karşılaştırma Aracı
        </div>
        """, unsafe_allow_html=True)


# ─── Ana Sayfalar ───────────────────────────────────────────────────────

def page_upload_parse():
    """📄 PDF Yükle & Parse Et sayfası."""

    uploaded_file = st.file_uploader(
        "PDF dosyası yükleyin",
        type=["pdf"],
        help="Docling ve LlamaParse ile ayrı ayrı parse edilecek",
        key="pdf_uploader",
    )

    if not uploaded_file:
        st.markdown("""
        <div class="status-info">
            📁 Bir PDF dosyası yükleyerek karşılaştırmaya başlayın.
            Formül, tablo ve metin içeren PDF'ler en iyi sonucu verir.
        </div>
        """, unsafe_allow_html=True)

        # Demo bilgileri
        with st.expander("ℹ️ Nasıl çalışır?", expanded=True):
            st.markdown("""
            1. **PDF Yükle** → Dosyanızı sürükleyip bırakın
            2. **Parse Et** → Docling ve LlamaParse ayrı ayrı çalışır
            3. **Karşılaştır** → Metin, formül ve tablo doğruluk oranları hesaplanır
            4. **Analiz Et** → Radar chart, bar grafikler ve detaylı raporlarla inceleyin

            **Desteklenen içerik türleri:**
            - 📐 Matematiksel formüller (LaTeX dönüşümü)
            - 📊 Tablolar (yapı ve içerik korunumu)
            - 📝 Düz metin (OCR doğruluğu)
            - 🖼️ Görüntüler ve şekiller
            """)
        return

    # PDF'i geçici olarak kaydet
    import tempfile
    from pypdf import PdfReader, PdfWriter

    with tempfile.NamedTemporaryFile(delete=False, suffix=".full.pdf") as tmp_full:
        tmp_full.write(uploaded_file.read())
        full_tmp_path = tmp_full.name

    # Sidebar ayarından alınan kırpma limiti
    # Check if max_pages_limit is declared locally in sidebar or session state
    max_pages_limit = st.session_state.get("max_pages_limit", 5)

    try:
        reader = PdfReader(full_tmp_path)
        total_pages = len(reader.pages)
        if total_pages > max_pages_limit:
            st.warning(f"⚠️ PDF çok büyük ({total_pages} sayfa)! RAM çökmesini (std::bad_alloc) ve LlamaParse'ın boş dönmesini engellemek için sadece ilk {max_pages_limit} sayfası işlenecek.")
            writer = PdfWriter()
            for i in range(min(total_pages, max_pages_limit)):
                writer.add_page(reader.pages[i])
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_clipped:
                writer.write(tmp_clipped)
                tmp_path = tmp_clipped.name
        else:
            tmp_path = full_tmp_path
    except Exception as e:
        st.error(f"PDF okunurken hata: {e}")
        tmp_path = full_tmp_path


    st.markdown(f"""
    <div class="status-info">
        📄 <strong>{uploaded_file.name}</strong> yüklendi ({uploaded_file.size/1024:.1f} KB)
    </div>
    """, unsafe_allow_html=True)

    # Parse butonları
    col1, col2, col3 = st.columns([1, 1, 1])

    with col1:
        parse_docling = st.button("🟢 Docling ile Parse Et", use_container_width=True, type="primary")
    with col2:
        parse_llama = st.button("🟠 LlamaParse ile Parse Et", use_container_width=True, type="primary")
    with col3:
        parse_both = st.button("⚡ İkisini Birden Çalıştır", use_container_width=True, type="secondary")

    # Parse işlemleri
    if parse_docling or parse_both:
        with st.spinner("🟢 Docling ile parse ediliyor..."):
            try:
                parser = get_docling_parser()
                result = parser.parse_pdf(tmp_path)
                st.session_state["docling_result"] = result
                if result.success:
                    st.success(f"✅ Docling tamamlandı! ({result.parse_time_seconds:.2f}s)")
                else:
                    st.error(f"❌ Docling hatası: {result.error_message}")
            except Exception as e:
                st.error(f"❌ Docling yüklenemedi: {str(e)}")

    if parse_llama or parse_both:
        with st.spinner("🟠 LlamaParse ile parse ediliyor..."):
            try:
                api_key = LLAMA_CLOUD_API_KEY
                if not api_key or api_key == "your_llama_cloud_api_key_here":
                    st.error("❌ LlamaParse API key'i .env dosyasında bulunamadı!")
                else:
                    from parsers.llamaparse_parser import LlamaParseParser
                    parser = LlamaParseParser(api_key=api_key, config=LLAMAPARSE_CONFIG)
                    result = parser.parse_pdf(tmp_path)
                    st.session_state["llamaparse_result"] = result
                    if result.success:
                        st.success(f"✅ LlamaParse tamamlandı! ({result.parse_time_seconds:.2f}s)")
                    else:
                        st.error(f"❌ LlamaParse hatası: {result.error_message}")
            except Exception as e:
                st.error(f"❌ LlamaParse hatası: {str(e)}")

    # Sonuçları göster
    docling_result = st.session_state.get("docling_result")
    llama_result = st.session_state.get("llamaparse_result")

    if docling_result or llama_result:
        st.markdown("---")
        st.markdown("### 📋 Parse Sonuçları")

        col1, col2 = st.columns(2)

        with col1:
            if docling_result and docling_result.success:
                st.markdown(f"""
                <div class="parser-box docling">
                    <h3>🟢 Docling</h3>
                    <div class="time">⏱️ {docling_result.parse_time_seconds:.2f}s • 
                    📊 {len(docling_result.tables)} tablo • 
                    📐 {len(docling_result.formulas)} formül •
                    🖼️ {len(docling_result.images)} görüntü</div>
                </div>
                """, unsafe_allow_html=True)
                with st.expander("📝 Docling Çıktısı", expanded=True):
                    d_tab1, d_tab2 = st.tabs(["👁️ Görsel (Rendered)", "📋 Raw Markdown"])
                    with d_tab1:
                        st.markdown(docling_result.markdown_content)
                    with d_tab2:
                        st.text_area(
                            "Docling çıktısı",
                            docling_result.markdown_content,
                            height=400,
                            key="docling_output",
                            label_visibility="collapsed",
                        )
            elif docling_result:
                st.error(f"Docling hatası: {docling_result.error_message[:200]}")

        with col2:
            if llama_result and llama_result.success:
                st.markdown(f"""
                <div class="parser-box llamaparse">
                    <h3>🟠 LlamaParse</h3>
                    <div class="time">⏱️ {llama_result.parse_time_seconds:.2f}s • 
                    📊 {len(llama_result.tables)} tablo • 
                    📐 {len(llama_result.formulas)} formül •
                    🖼️ {len(llama_result.images)} görüntü</div>
                </div>
                """, unsafe_allow_html=True)
                with st.expander("📝 LlamaParse Çıktısı", expanded=True):
                    l_tab1, l_tab2 = st.tabs(["👁️ Görsel (Rendered)", "📋 Raw Markdown"])
                    with l_tab1:
                        st.markdown(llama_result.markdown_content)
                    with l_tab2:
                        st.text_area(
                            "LlamaParse çıktısı",
                            llama_result.markdown_content,
                            height=400,
                            key="llama_output",
                            label_visibility="collapsed",
                        )
            elif llama_result:
                st.error(f"LlamaParse hatası: {llama_result.error_message[:200]}")

    # Ground truth girişi
    gt_mode = st.session_state.get("gt_mode", "Ground Truth Yok")
    if gt_mode == "Manuel Giriş" and (docling_result or llama_result):
        st.markdown("---")
        st.markdown("### ✍️ Ground Truth Girişi")

        gt_text = st.text_area(
            "Beklenen metin çıktısı (ground truth)",
            height=200,
            help="PDF'in beklenen metin içeriğini buraya yapıştırın",
            key="gt_text_input",
        )
        if gt_text:
            st.session_state["ground_truth_text"] = gt_text

        gt_formulas = st.text_area(
            "Beklenen formüller (her satırda bir LaTeX formül)",
            height=100,
            help="Örn: E = mc^2",
            key="gt_formula_input",
        )
        if gt_formulas:
            formulas = [{"latex": f.strip()} for f in gt_formulas.split('\n') if f.strip()]
            st.session_state["ground_truth_formulas"] = formulas

        gt_tables_json = st.text_area(
            "Beklenen tablolar (JSON formatında)",
            height=100,
            help='[{"markdown": "|A|B|\\n|---|---|\\n|1|2|"}]',
            key="gt_table_input",
        )
        if gt_tables_json:
            try:
                st.session_state["ground_truth_tables"] = json.loads(gt_tables_json)
            except json.JSONDecodeError:
                st.warning("⚠️ Geçersiz JSON formatı")

    elif gt_mode == "JSON Dosyası Yükle" and (docling_result or llama_result):
        st.markdown("---")
        gt_file = st.file_uploader("Ground Truth JSON Yükle", type=["json"], key="gt_file_uploader")
        if gt_file:
            gt_data = json.loads(gt_file.read())
            st.session_state["ground_truth_text"] = gt_data.get("text", "")
            st.session_state["ground_truth_formulas"] = gt_data.get("formulas", [])
            st.session_state["ground_truth_tables"] = gt_data.get("tables", [])
            st.success("✅ Ground truth yüklendi!")

    # Temizle
    try:
        os.unlink(tmp_path)
    except:
        pass


def page_comparison():
    """📊 Karşılaştırma Raporu sayfası."""

    docling_result = st.session_state.get("docling_result")
    llama_result = st.session_state.get("llamaparse_result")

    if not docling_result or not llama_result:
        st.markdown("""
        <div class="status-info">
            ⚠️ Karşılaştırma için her iki parser'ın da çalıştırılması gerekiyor.
            <strong>"PDF Yükle & Parse Et"</strong> sayfasından başlayın.
        </div>
        """, unsafe_allow_html=True)
        return

    if not docling_result.success or not llama_result.success:
        st.error("Her iki parser'ın da başarılı olması gerekiyor!")
        return

    gt_text = st.session_state.get("ground_truth_text", "")
    gt_formulas = st.session_state.get("ground_truth_formulas", [])
    gt_tables = st.session_state.get("ground_truth_tables", [])

    # ── Üst Metrik Kartları ──
    col1, col2, col3, col4 = st.columns(4)

    render_metric_card("Docling Süre", f"{docling_result.parse_time_seconds:.1f}s", col1)
    render_metric_card("LlamaParse Süre", f"{llama_result.parse_time_seconds:.1f}s", col2)
    render_metric_card("Docling Tablo", f"{len(docling_result.tables)}", col3)
    render_metric_card("LlamaParse Tablo", f"{len(llama_result.tables)}", col4)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Parser'lar Arası Karşılaştırma ──
    st.markdown("### 🔄 Parser Çıktıları Arası Benzerlik")

    cross_metrics = compute_all_metrics(
        docling_result.markdown_content,
        llama_result.markdown_content
    )

    col1, col2, col3, col4 = st.columns(4)
    render_metric_card("Levenshtein", f"{cross_metrics['levenshtein_similarity']:.1%}", col1)
    render_metric_card("Kelime Örtüşme", f"{cross_metrics['word_overlap']:.1%}", col2)
    render_metric_card("ROUGE-1 F", f"{cross_metrics['rouge1_f']:.1%}", col3)
    render_metric_card("ROUGE-L F", f"{cross_metrics['rougeL_f']:.1%}", col4)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Ground Truth varsa doğruluk metrikleri ──
    if gt_text:
        st.markdown("### 🎯 Ground Truth ile Doğruluk Karşılaştırması")

        d_metrics = compute_all_metrics(docling_result.markdown_content, gt_text)
        l_metrics = compute_all_metrics(llama_result.markdown_content, gt_text)

        # Skor barları
        render_score_comparison("Levenshtein Benzerliği", d_metrics["levenshtein_similarity"], l_metrics["levenshtein_similarity"])
        render_score_comparison("Kelime Örtüşme", d_metrics["word_overlap"], l_metrics["word_overlap"])
        render_score_comparison("Karakter Doğruluğu", d_metrics["character_accuracy"], l_metrics["character_accuracy"])
        render_score_comparison("İçerik Bütünlüğü", d_metrics["content_completeness"], l_metrics["content_completeness"])
        render_score_comparison("ROUGE-1 F", d_metrics["rouge1_f"], l_metrics["rouge1_f"])
        render_score_comparison("ROUGE-2 F", d_metrics["rouge2_f"], l_metrics["rouge2_f"])
        render_score_comparison("ROUGE-L F", d_metrics["rougeL_f"], l_metrics["rougeL_f"])

        st.markdown("<br>", unsafe_allow_html=True)

        # Radar chart
        radar_d = {
            "Levenshtein": d_metrics["levenshtein_similarity"],
            "Kelime Örtüşme": d_metrics["word_overlap"],
            "Karakter Doğr.": d_metrics["character_accuracy"],
            "İçerik Bütünl.": d_metrics["content_completeness"],
            "ROUGE-1": d_metrics["rouge1_f"],
            "ROUGE-L": d_metrics["rougeL_f"],
        }
        radar_l = {
            "Levenshtein": l_metrics["levenshtein_similarity"],
            "Kelime Örtüşme": l_metrics["word_overlap"],
            "Karakter Doğr.": l_metrics["character_accuracy"],
            "İçerik Bütünl.": l_metrics["content_completeness"],
            "ROUGE-1": l_metrics["rouge1_f"],
            "ROUGE-L": l_metrics["rougeL_f"],
        }

        col1, col2 = st.columns([1, 1])
        with col1:
            st.plotly_chart(create_radar_chart(radar_d, radar_l), use_container_width=True)
        with col2:
            bar_data = {"docling": radar_d, "llamaparse": radar_l}
            st.plotly_chart(create_bar_comparison(bar_data, "Metrik Karşılaştırması"), use_container_width=True)

        # Genel kazanan
        d_avg = sum(d_metrics.values()) / len(d_metrics)
        l_avg = sum(l_metrics.values()) / len(l_metrics)

        if d_avg > l_avg:
            w_class, w_name = "docling", "Docling"
        elif l_avg > d_avg:
            w_class, w_name = "llamaparse", "LlamaParse"
        else:
            w_class, w_name = "tie", "Berabere"

        st.markdown(f"""
        <div style="text-align:center; padding:1.5rem 0;">
            <span style="color:#A5B4FC; font-size:1rem; font-weight:600;">Metin Doğruluğu Kazananı:</span><br><br>
            <span class="winner-badge {w_class}">🏆 {w_name} (Ort: {max(d_avg, l_avg):.1%})</span>
        </div>
        """, unsafe_allow_html=True)

    # ── Formül karşılaştırması ──
    if gt_formulas or (docling_result.formulas and llama_result.formulas):
        st.markdown("---")
        st.markdown("### 📐 Formül Karşılaştırması")

        if gt_formulas:
            d_formula_eval = evaluate_formulas(docling_result.formulas, gt_formulas)
            l_formula_eval = evaluate_formulas(llama_result.formulas, gt_formulas)

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**🟢 Docling Formül Sonuçları**")
                st.metric("Tespit Edilen", f"{d_formula_eval['total_predicted']}/{d_formula_eval['total_truth']}")
                st.metric("Tam Eşleşme", f"{d_formula_eval['exact_matches']}")
                st.metric("Ort. Benzerlik", f"{d_formula_eval['avg_similarity']:.1%}")

            with col2:
                st.markdown("**🟠 LlamaParse Formül Sonuçları**")
                st.metric("Tespit Edilen", f"{l_formula_eval['total_predicted']}/{l_formula_eval['total_truth']}")
                st.metric("Tam Eşleşme", f"{l_formula_eval['exact_matches']}")
                st.metric("Ort. Benzerlik", f"{l_formula_eval['avg_similarity']:.1%}")

            # Detaylı karşılaştırma
            with st.expander("📋 Formül Detayları"):
                for i, (d_det, l_det) in enumerate(zip(
                    d_formula_eval.get("details", []),
                    l_formula_eval.get("details", [])
                )):
                    st.markdown(f"**Formül {i+1}:** `{d_det['truth']}`")
                    dc, lc = st.columns(2)
                    with dc:
                        st.code(d_det.get("best_prediction", "—"), language="latex")
                        st.caption(f"Benzerlik: {d_det['similarity']:.1%}")
                    with lc:
                        st.code(l_det.get("best_prediction", "—"), language="latex")
                        st.caption(f"Benzerlik: {l_det['similarity']:.1%}")
        else:
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**🟢 Docling:** {len(docling_result.formulas)} formül tespit edildi")
                for f in docling_result.formulas[:10]:
                    if "latex" in f:
                        st.code(f["latex"], language="latex")
            with col2:
                st.markdown(f"**🟠 LlamaParse:** {len(llama_result.formulas)} formül tespit edildi")
                for f in llama_result.formulas[:10]:
                    if "latex" in f:
                        st.code(f["latex"], language="latex")

    # ── Tablo karşılaştırması ──
    if gt_tables or (docling_result.tables and llama_result.tables):
        st.markdown("---")
        st.markdown("### 📊 Tablo Karşılaştırması")

        if gt_tables:
            d_table_eval = evaluate_tables(docling_result.tables, gt_tables)
            l_table_eval = evaluate_tables(llama_result.tables, gt_tables)

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**🟢 Docling Tablo Sonuçları**")
                st.metric("Tespit Edilen", f"{d_table_eval['total_predicted']}/{d_table_eval['total_truth']}")
                st.metric("Yapı Doğruluğu", f"{d_table_eval['avg_structure_accuracy']:.1%}")
                st.metric("Hücre Doğruluğu", f"{d_table_eval['avg_cell_accuracy']:.1%}")
                st.metric("F1 Skoru", f"{d_table_eval['avg_f1']:.1%}")

            with col2:
                st.markdown("**🟠 LlamaParse Tablo Sonuçları**")
                st.metric("Tespit Edilen", f"{l_table_eval['total_predicted']}/{l_table_eval['total_truth']}")
                st.metric("Yapı Doğruluğu", f"{l_table_eval['avg_structure_accuracy']:.1%}")
                st.metric("Hücre Doğruluğu", f"{l_table_eval['avg_cell_accuracy']:.1%}")
                st.metric("F1 Skoru", f"{l_table_eval['avg_f1']:.1%}")
        else:
            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**🟢 Docling:** {len(docling_result.tables)} tablo tespit edildi")
                for t in docling_result.tables[:5]:
                    md = t.get("markdown", "")
                    if md:
                        st.markdown(md)
            with col2:
                st.markdown(f"**🟠 LlamaParse:** {len(llama_result.tables)} tablo tespit edildi")
                for t in llama_result.tables[:5]:
                    md = t.get("markdown", "")
                    if md:
                        st.markdown(md)

    # ── Performans karşılaştırması ──
    st.markdown("---")
    st.markdown("### ⚡ Performans Karşılaştırması")

    perf_data = {
        "Metrik": ["Parse Süresi", "Tespit Edilen Tablo", "Tespit Edilen Formül", "Tespit Edilen Görüntü", "Çıktı Uzunluğu (karakter)"],
        "Docling": [
            f"{docling_result.parse_time_seconds:.2f}s",
            str(len(docling_result.tables)),
            str(len(docling_result.formulas)),
            str(len(docling_result.images)),
            str(len(docling_result.markdown_content)),
        ],
        "LlamaParse": [
            f"{llama_result.parse_time_seconds:.2f}s",
            str(len(llama_result.tables)),
            str(len(llama_result.formulas)),
            str(len(llama_result.images)),
            str(len(llama_result.markdown_content)),
        ],
    }
    st.dataframe(pd.DataFrame(perf_data), use_container_width=True, hide_index=True)

    # Sonuçları kaydet
    st.markdown("---")
    if st.button("💾 Sonuçları Kaydet", use_container_width=True):
        results = {
            "timestamp": datetime.now().isoformat(),
            "file_name": docling_result.metadata.get("file_name", "unknown"),
            "docling": {
                "parse_time": docling_result.parse_time_seconds,
                "tables_count": len(docling_result.tables),
                "formulas_count": len(docling_result.formulas),
                "output_length": len(docling_result.markdown_content),
            },
            "llamaparse": {
                "parse_time": llama_result.parse_time_seconds,
                "tables_count": len(llama_result.tables),
                "formulas_count": len(llama_result.formulas),
                "output_length": len(llama_result.markdown_content),
            },
            "cross_metrics": cross_metrics,
        }
        filepath = save_results(results, f"comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        st.success(f"✅ Sonuçlar kaydedildi: {filepath.name}")


def page_detailed_analysis():
    """🔬 Detaylı Analiz sayfası."""

    docling_result = st.session_state.get("docling_result")
    llama_result = st.session_state.get("llamaparse_result")

    if not docling_result or not llama_result:
        st.markdown("""
        <div class="status-info">
            ⚠️ Detaylı analiz için her iki parser'ın da çalıştırılması gerekiyor.
        </div>
        """, unsafe_allow_html=True)
        return

    if not docling_result.success or not llama_result.success:
        st.error("Her iki parser'ın da başarılı olması gerekiyor!")
        return

    analysis_type = st.selectbox(
        "Analiz Türü",
        ["Yan Yana Metin Karşılaştırma", "Formül Detay Analizi", "Tablo Detay Analizi", "İstatistiksel Özet"],
    )

    if analysis_type == "Yan Yana Metin Karşılaştırma":
        st.markdown("### 📝 Yan Yana Metin Karşılaştırma")

        d_lines = docling_result.markdown_content.split('\n')
        l_lines = llama_result.markdown_content.split('\n')

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**🟢 Docling Çıktısı**")
            st.text_area("Docling Çıktısı", docling_result.markdown_content, height=600, key="detail_docling", label_visibility="collapsed")
        with col2:
            st.markdown("**🟠 LlamaParse Çıktısı**")
            st.text_area("LlamaParse Çıktısı", llama_result.markdown_content, height=600, key="detail_llama", label_visibility="collapsed")

        # Satır bazlı benzerlik
        st.markdown("#### 📈 Satır Bazlı Benzerlik")
        max_lines = min(len(d_lines), len(l_lines), 100)
        if max_lines > 0:
            similarities = []
            for i in range(max_lines):
                from evaluation.metrics import levenshtein_similarity
                sim = levenshtein_similarity(d_lines[i], l_lines[i])
                similarities.append({"Satır": i+1, "Benzerlik": sim})

            df = pd.DataFrame(similarities)
            fig = px.line(
                df, x="Satır", y="Benzerlik",
                title="Satır Bazlı Levenshtein Benzerliği",
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(15, 12, 41, 0.5)',
                font=dict(color='#A5B4FC', family='Inter'),
                yaxis=dict(range=[0, 1], gridcolor='rgba(99,102,241,0.15)'),
                xaxis=dict(gridcolor='rgba(99,102,241,0.1)'),
            )
            fig.update_traces(line_color='#8B5CF6')
            st.plotly_chart(fig, use_container_width=True)

    elif analysis_type == "Formül Detay Analizi":
        st.markdown("### 📐 Formül Detay Analizi")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**🟢 Docling — {len(docling_result.formulas)} formül**")
            for i, f in enumerate(docling_result.formulas):
                if "latex" in f:
                    st.markdown(f"**{i+1}.** ({f.get('type', '?')})")
                    st.code(f["latex"], language="latex")
                    try:
                        st.latex(f["latex"])
                    except:
                        pass

        with col2:
            st.markdown(f"**🟠 LlamaParse — {len(llama_result.formulas)} formül**")
            for i, f in enumerate(llama_result.formulas):
                if "latex" in f:
                    st.markdown(f"**{i+1}.** ({f.get('type', '?')})")
                    st.code(f["latex"], language="latex")
                    try:
                        st.latex(f["latex"])
                    except:
                        pass

    elif analysis_type == "Tablo Detay Analizi":
        st.markdown("### 📊 Tablo Detay Analizi")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**🟢 Docling — {len(docling_result.tables)} tablo**")
            for i, t in enumerate(docling_result.tables):
                md = t.get("markdown", "")
                if md:
                    st.markdown(f"**Tablo {i+1}** ({t.get('rows', '?')}x{t.get('cols', '?')})")
                    st.markdown(md)
                elif "error" in t:
                    st.warning(f"Hata: {t['error']}")

        with col2:
            st.markdown(f"**🟠 LlamaParse — {len(llama_result.tables)} tablo**")
            for i, t in enumerate(llama_result.tables):
                md = t.get("markdown", "")
                if md:
                    st.markdown(f"**Tablo {i+1}** ({t.get('rows', '?')}x{t.get('cols', '?')})")
                    st.markdown(md)

    elif analysis_type == "İstatistiksel Özet":
        st.markdown("### 📈 İstatistiksel Özet")

        summary = {
            "Metrik": [
                "Toplam karakter",
                "Toplam kelime",
                "Toplam satır",
                "Tablo sayısı",
                "Formül sayısı",
                "Görüntü sayısı",
                "Parse süresi (s)",
            ],
            "Docling": [
                len(docling_result.markdown_content),
                len(docling_result.markdown_content.split()),
                len(docling_result.markdown_content.split('\n')),
                len(docling_result.tables),
                len(docling_result.formulas),
                len(docling_result.images),
                f"{docling_result.parse_time_seconds:.2f}",
            ],
            "LlamaParse": [
                len(llama_result.markdown_content),
                len(llama_result.markdown_content.split()),
                len(llama_result.markdown_content.split('\n')),
                len(llama_result.tables),
                len(llama_result.formulas),
                len(llama_result.images),
                f"{llama_result.parse_time_seconds:.2f}",
            ],
        }

        df = pd.DataFrame(summary)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Görsel karşılaştırma
        categories = ["Karakter", "Kelime", "Satır", "Tablo", "Formül", "Görüntü"]
        d_vals = [
            len(docling_result.markdown_content),
            len(docling_result.markdown_content.split()),
            len(docling_result.markdown_content.split('\n')),
            len(docling_result.tables),
            len(docling_result.formulas),
            len(docling_result.images),
        ]
        l_vals = [
            len(llama_result.markdown_content),
            len(llama_result.markdown_content.split()),
            len(llama_result.markdown_content.split('\n')),
            len(llama_result.tables),
            len(llama_result.formulas),
            len(llama_result.images),
        ]

        fig = go.Figure(data=[
            go.Bar(name='Docling', x=categories, y=d_vals, marker_color='#10B981'),
            go.Bar(name='LlamaParse', x=categories, y=l_vals, marker_color='#F97316'),
        ])
        fig.update_layout(
            barmode='group',
            title="İçerik Miktarı Karşılaştırması",
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(15, 12, 41, 0.5)',
            font=dict(color='#A5B4FC', family='Inter'),
            yaxis=dict(gridcolor='rgba(99,102,241,0.15)'),
            height=400,
        )
        st.plotly_chart(fig, use_container_width=True)


# ─── Ana Uygulama ───────────────────────────────────────────────────────

def main():
    render_header()
    render_sidebar()

    # Tab navigasyonu
    tab1, tab2, tab3 = st.tabs([
        "📄 PDF Yükle & Parse Et",
        "📊 Karşılaştırma Raporu",
        "🔬 Detaylı Analiz",
    ])

    with tab1:
        page_upload_parse()

    with tab2:
        page_comparison()

    with tab3:
        page_detailed_analysis()


if __name__ == "__main__":
    main()
