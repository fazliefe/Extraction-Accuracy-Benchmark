"""Docling ile PDF belge ayrıştırma modülü."""
import time
import traceback
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

from docling.document_converter import DocumentConverter
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import (
    PdfPipelineOptions,
    TableFormerMode,
)
from docling.document_converter import PdfFormatOption


@dataclass
class ParseResult:
    """Parse sonucu veri yapısı."""
    parser_name: str
    markdown_content: str = ""
    tables: list = field(default_factory=list)
    formulas: list = field(default_factory=list)
    images: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    parse_time_seconds: float = 0.0
    success: bool = True
    error_message: str = ""


class DoclingParser:
    """IBM Docling kütüphanesi ile PDF parse işlemi."""

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self._setup_converter()

    def _setup_converter(self):
        """Docling converter'ı yapılandır."""
        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_ocr = self.config.get("ocr_enabled", True)
        pipeline_options.do_table_structure = self.config.get("table_structure", True)
        pipeline_options.table_structure_options.mode = TableFormerMode.ACCURATE

        self.converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(
                    pipeline_options=pipeline_options
                )
            }
        )

    def parse_pdf(self, pdf_path: str | Path) -> ParseResult:
        """
        PDF dosyasını Docling ile parse et.

        Args:
            pdf_path: PDF dosyasının yolu

        Returns:
            ParseResult: Parse sonucu
        """
        pdf_path = Path(pdf_path)
        result = ParseResult(parser_name="Docling")

        if not pdf_path.exists():
            result.success = False
            result.error_message = f"Dosya bulunamadı: {pdf_path}"
            return result

        try:
            start_time = time.time()

            # Docling ile dönüştür
            doc_result = self.converter.convert(str(pdf_path))

            # Markdown çıktısı
            result.markdown_content = doc_result.document.export_to_markdown()

            # Tabloları çıkar
            result.tables = self._extract_tables(doc_result)

            # Formülleri çıkar
            result.formulas = self._extract_formulas(doc_result)

            # Görüntüleri çıkar
            result.images = self._extract_images(doc_result)

            # Metadata
            result.metadata = {
                "page_count": len(doc_result.document.pages) if hasattr(doc_result.document, 'pages') else 0,
                "file_name": pdf_path.name,
                "file_size_kb": pdf_path.stat().st_size / 1024,
            }

            result.parse_time_seconds = time.time() - start_time

        except Exception as e:
            result.success = False
            result.error_message = f"Docling parse hatası: {str(e)}\n{traceback.format_exc()}"

        return result

    def _extract_tables(self, doc_result) -> list:
        """Docling sonucundan tabloları çıkar."""
        tables = []
        try:
            document = doc_result.document
            # Docling'de tablo elemanlarını bul
            for item in document.iterate_items():
                element = item
                # Tuple ise ilk elemanı al
                if isinstance(item, tuple):
                    element = item[1] if len(item) > 1 else item[0]

                type_name = type(element).__name__
                if "Table" in type_name:
                    table_data = {
                        "type": "table",
                        "markdown": "",
                        "rows": 0,
                        "cols": 0,
                    }

                    # Markdown export
                    if hasattr(element, 'export_to_markdown'):
                        table_data["markdown"] = element.export_to_markdown()

                    # Tablo boyutları
                    if hasattr(element, 'data') and hasattr(element.data, 'grid'):
                        grid = element.data.grid
                        table_data["rows"] = len(grid)
                        if grid:
                            table_data["cols"] = len(grid[0])

                    tables.append(table_data)
        except Exception as e:
            tables.append({"error": str(e)})

        return tables

    def _extract_formulas(self, doc_result) -> list:
        """Docling sonucundan matematiksel formülleri çıkar."""
        formulas = []
        try:
            document = doc_result.document
            md_content = document.export_to_markdown()

            # Markdown'dan LaTeX formülleri çıkar
            import re

            # Display math: $$ ... $$
            display_formulas = re.findall(r'\$\$(.+?)\$\$', md_content, re.DOTALL)
            for f in display_formulas:
                formulas.append({
                    "type": "display",
                    "latex": f.strip(),
                })

            # Inline math: $ ... $
            inline_formulas = re.findall(r'(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)', md_content)
            for f in inline_formulas:
                formulas.append({
                    "type": "inline",
                    "latex": f.strip(),
                })

        except Exception as e:
            formulas.append({"error": str(e)})

        return formulas

    def _extract_images(self, doc_result) -> list:
        """Docling sonucundan görüntüleri çıkar."""
        images = []
        try:
            document = doc_result.document
            for item in document.iterate_items():
                element = item
                if isinstance(item, tuple):
                    element = item[1] if len(item) > 1 else item[0]

                type_name = type(element).__name__
                if "Picture" in type_name or "Image" in type_name:
                    img_data = {
                        "type": "image",
                        "caption": "",
                    }
                    if hasattr(element, 'caption'):
                        img_data["caption"] = str(element.caption) if element.caption else ""
                    images.append(img_data)
        except Exception as e:
            images.append({"error": str(e)})

        return images
