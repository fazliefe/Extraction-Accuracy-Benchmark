"""LlamaParse ile PDF belge ayrıştırma modülü."""
import time
import re
import traceback
from pathlib import Path
from typing import Optional

from llama_parse import LlamaParse

from parsers.docling_parser import ParseResult


class LlamaParseParser:
    """LlamaParse API ile PDF parse işlemi."""

    def __init__(self, api_key: str, config: Optional[dict] = None):
        self.api_key = api_key
        self.config = config or {}
        self._setup_parser()

    def _setup_parser(self):
        """LlamaParse parser'ı yapılandır."""
        self.parser = LlamaParse(
            api_key=self.api_key,
            result_type=self.config.get("result_type", "markdown"),
            num_workers=self.config.get("num_workers", 1),
            language=self.config.get("language", "tr"),
            system_prompt=self.config.get(
                "system_prompt",
                "Bu belge matematiksel formüller, tablolar ve teknik içerik barındırabilir. "
                "Formülleri LaTeX formatında çıkar. Tabloları markdown tablo formatında koru."
            ),
        )

    def parse_pdf(self, pdf_path: str | Path) -> ParseResult:
        """
        PDF dosyasını LlamaParse ile parse et.

        Args:
            pdf_path: PDF dosyasının yolu

        Returns:
            ParseResult: Parse sonucu
        """
        pdf_path = Path(pdf_path)
        result = ParseResult(parser_name="LlamaParse")

        if not pdf_path.exists():
            result.success = False
            result.error_message = f"Dosya bulunamadı: {pdf_path}"
            return result

        try:
            start_time = time.time()

            # LlamaParse ile parse et
            documents = self.parser.load_data(str(pdf_path))

            if not documents:
                result.success = False
                result.error_message = "LlamaParse boş sonuç döndürdü! Lütfen '⚙️ Ayarlar' bölümünden (sol menü) geçerli bir LlamaParse API Key girdiğinizden emin olun."
                return result

            # Tüm sayfaları birleştir
            full_content = "\n\n".join([doc.text for doc in documents])
            result.markdown_content = full_content

            # Tabloları çıkar
            result.tables = self._extract_tables(full_content)

            # Formülleri çıkar
            result.formulas = self._extract_formulas(full_content)

            # Görüntüleri çıkar
            result.images = self._extract_images(full_content, documents)

            # Metadata
            result.metadata = {
                "page_count": len(documents),
                "file_name": pdf_path.name,
                "file_size_kb": pdf_path.stat().st_size / 1024,
                "total_chars": len(full_content),
            }

            result.parse_time_seconds = time.time() - start_time

        except Exception as e:
            result.success = False
            result.error_message = f"LlamaParse hatası: {str(e)}\n{traceback.format_exc()}"

        return result

    def _extract_tables(self, content: str) -> list:
        """Markdown içeriğinden tabloları çıkar."""
        tables = []

        # Markdown tablosu pattern: |...|...|
        table_pattern = r'((?:\|[^\n]+\|\n)+)'
        matches = re.findall(table_pattern, content)

        for i, match in enumerate(matches):
            lines = match.strip().split('\n')
            # Başlık ayırıcı satırını kontrol et (|---|---|)
            has_header = any(
                all(c in '-| :' for c in line.strip())
                for line in lines
            )

            if has_header and len(lines) >= 3:
                # Satır ve sütun sayısını hesapla
                data_rows = [l for l in lines if not all(c in '-| :' for c in l.strip())]
                cols = len(lines[0].split('|')) - 2 if lines else 0  # Baş ve sondaki boş öğeleri çıkar

                tables.append({
                    "type": "table",
                    "markdown": match.strip(),
                    "rows": len(data_rows),
                    "cols": max(cols, 0),
                    "index": i,
                })

        return tables

    def _extract_formulas(self, content: str) -> list:
        """Markdown içeriğinden LaTeX formülleri çıkar."""
        formulas = []

        # Display math: $$ ... $$
        display_formulas = re.findall(r'\$\$(.+?)\$\$', content, re.DOTALL)
        for f in display_formulas:
            formulas.append({
                "type": "display",
                "latex": f.strip(),
            })

        # Inline math: $ ... $
        inline_formulas = re.findall(r'(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)', content)
        for f in inline_formulas:
            formulas.append({
                "type": "inline",
                "latex": f.strip(),
            })

        # \[ ... \] ve \( ... \) formatları
        bracket_display = re.findall(r'\\\[(.+?)\\\]', content, re.DOTALL)
        for f in bracket_display:
            formulas.append({
                "type": "display",
                "latex": f.strip(),
            })

        bracket_inline = re.findall(r'\\\((.+?)\\\)', content, re.DOTALL)
        for f in bracket_inline:
            formulas.append({
                "type": "inline",
                "latex": f.strip(),
            })

        return formulas

    def _extract_images(self, content: str, documents: list) -> list:
        """İçerikten görüntü referanslarını çıkar."""
        images = []

        # Markdown görüntü pattern: ![alt](url)
        img_pattern = r'!\[([^\]]*)\]\(([^\)]+)\)'
        matches = re.findall(img_pattern, content)

        for alt_text, url in matches:
            images.append({
                "type": "image",
                "caption": alt_text,
                "url": url,
            })

        return images
