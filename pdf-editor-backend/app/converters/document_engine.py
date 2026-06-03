from __future__ import annotations

import csv
import textwrap
from io import StringIO
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

import fitz

from app.converters.image_engine import ConversionOutput
from app.converters.registry import normalize_format
from app.core.exceptions import AppError


TEXT_FORMATS = {"txt", "md", "csv"}
DOCUMENT_MIME_TYPES = {
    "txt": "text/plain; charset=utf-8",
    "md": "text/markdown; charset=utf-8",
    "csv": "text/csv; charset=utf-8",
    "pdf": "application/pdf",
}
PDF_UTILITY_TARGETS = {"compressed_pdf", "pdfa"}


class DocumentConversionEngine:
    def convert(
        self,
        source_path: Path,
        output_dir: Path,
        source_name: str,
        source_format: str,
        target_format: str,
        settings: Dict,
    ) -> List[ConversionOutput]:
        source_format = normalize_format(source_format)
        target_format = normalize_format(target_format)
        output_dir.mkdir(parents=True, exist_ok=True)

        if source_format == "pdf" and target_format in PDF_UTILITY_TARGETS:
            return [self._pdf_utility(source_path, output_dir, source_name, target_format, settings)]
        if source_format == "pdf":
            return [self._pdf_to_text_format(source_path, output_dir, source_name, target_format, settings)]
        if source_format in {"txt", "md"}:
            text = self._read_utf8(source_path)
            return [self._text_to_format(text, output_dir, source_name, source_format, target_format)]
        if source_format == "csv":
            rows = self._read_csv(source_path)
            return [self._csv_to_format(rows, output_dir, source_name, target_format)]

        raise AppError("UNSUPPORTED_CONVERSION", "This document conversion is not supported yet.", "conversion_error", 400)

    def _pdf_to_text_format(
        self,
        source_path: Path,
        output_dir: Path,
        source_name: str,
        target_format: str,
        settings: Dict,
    ) -> ConversionOutput:
        pages = self._extract_pdf_pages(source_path, settings)
        warnings = ["PDF text extraction may not preserve complex layout, columns, or tables."]
        if not any(page["text"].strip() for page in pages):
            warnings.append("No selectable text was found. OCR conversion is required for scanned PDFs.")

        if target_format == "txt":
            output_path = output_dir / f"{source_name}.txt"
            self._write_text(output_path, self._pages_to_text(pages))
            return self._output(output_path, "txt", warnings)

        if target_format == "md":
            output_path = output_dir / f"{source_name}.md"
            self._write_text(output_path, self._pages_to_markdown(source_name, pages))
            return self._output(output_path, "md", warnings)

        if target_format == "csv":
            output_path = output_dir / f"{source_name}.csv"
            self._write_pdf_lines_csv(output_path, pages)
            return self._output(output_path, "csv", warnings)

        raise AppError("UNSUPPORTED_CONVERSION", "This PDF output format is not supported yet.", "conversion_error", 400)

    def _text_to_format(
        self,
        text: str,
        output_dir: Path,
        source_name: str,
        source_format: str,
        target_format: str,
    ) -> ConversionOutput:
        warnings: List[str] = []
        if target_format == "pdf":
            output_path = output_dir / f"{source_name}.pdf"
            self._write_text_pdf(output_path, source_name, text)
            warnings.append("Text was rendered into a simple paginated PDF layout.")
            return self._output(output_path, "pdf", warnings)

        if target_format == "csv":
            output_path = output_dir / f"{source_name}.csv"
            self._write_text_lines_csv(output_path, text)
            return self._output(output_path, "csv", warnings)

        if target_format == "md":
            output_path = output_dir / f"{source_name}.md"
            markdown = text if source_format == "md" else self._plain_text_to_markdown(source_name, text)
            self._write_text(output_path, markdown)
            return self._output(output_path, "md", warnings)

        if target_format == "txt":
            output_path = output_dir / f"{source_name}.txt"
            self._write_text(output_path, text)
            if source_format == "md":
                warnings.append("Markdown syntax was kept as plain text.")
            return self._output(output_path, "txt", warnings)

        raise AppError("UNSUPPORTED_CONVERSION", "This text output format is not supported yet.", "conversion_error", 400)

    def _csv_to_format(self, rows: List[List[str]], output_dir: Path, source_name: str, target_format: str) -> ConversionOutput:
        warnings: List[str] = []
        if target_format == "txt":
            output_path = output_dir / f"{source_name}.txt"
            self._write_text(output_path, self._csv_rows_to_text(rows))
            return self._output(output_path, "txt", warnings)

        if target_format == "md":
            output_path = output_dir / f"{source_name}.md"
            self._write_text(output_path, self._csv_rows_to_markdown(rows))
            return self._output(output_path, "md", warnings)

        if target_format == "pdf":
            output_path = output_dir / f"{source_name}.pdf"
            self._write_csv_pdf(output_path, source_name, rows)
            warnings.append("CSV data was rendered into a paginated table PDF layout.")
            return self._output(output_path, "pdf", warnings)

        raise AppError("UNSUPPORTED_CONVERSION", "This CSV output format is not supported yet.", "conversion_error", 400)

    def _extract_pdf_pages(self, source_path: Path, settings: Dict) -> List[Dict[str, object]]:
        document = self._open_pdf(source_path, settings)
        try:
            pages: List[Dict[str, object]] = []
            for page_number in self._page_numbers(document.page_count, settings.get("page_range")):
                page = document.load_page(page_number - 1)
                pages.append({"page": page_number, "text": page.get_text("text") or ""})
            return pages
        finally:
            document.close()

    def _pdf_utility(
        self,
        source_path: Path,
        output_dir: Path,
        source_name: str,
        target_format: str,
        settings: Dict,
    ) -> ConversionOutput:
        document = self._open_pdf(source_path, settings)
        warnings: List[str] = []
        try:
            if settings.get("remove_metadata") or target_format in {"compressed_pdf", "pdfa"}:
                document.set_metadata({})
            if target_format == "pdfa":
                document.set_metadata({"title": source_name, "producer": "ExactPDF best-effort PDF/A export"})
                warnings.append("PDF/A export is best-effort; validate externally before archival or compliance use.")
            if target_format == "compressed_pdf":
                warnings.append("PDF was optimized with deflate, garbage collection, and stream cleanup.")
            output_path = output_dir / f"{source_name}.pdf"
            document.save(output_path, garbage=4, deflate=True, clean=True)
        finally:
            document.close()
        return self._output(output_path, "pdf", warnings)

    def _open_pdf(self, source_path: Path, settings: Dict) -> fitz.Document:
        try:
            document = fitz.open(source_path)
        except Exception as exc:
            raise AppError("CORRUPTED_FILE", "We could not read this PDF. It may be damaged.", "conversion_error", 400) from exc

        if document.is_encrypted:
            password = str(settings.get("password") or "")
            if not password or not document.authenticate(password):
                document.close()
                raise AppError("PASSWORD_REQUIRED", "This PDF is password-protected. Enter the password to continue.", "conversion_error", 400)
        return document

    def _write_text_pdf(self, output_path: Path, title: str, text: str) -> None:
        document = fitz.open()
        margin = 54
        page_width = 612
        page_height = 792
        bottom = page_height - margin
        font_size = 10.5
        line_height = 14
        max_chars = 92
        page = document.new_page(width=page_width, height=page_height)
        y = margin

        heading = self._title_from_name(title)
        page.insert_text((margin, y), heading, fontsize=14, fontname="helv")
        y += line_height * 2

        for line in self._wrapped_lines(text, max_chars):
            if y > bottom:
                page = document.new_page(width=page_width, height=page_height)
                y = margin
            if line:
                page.insert_text((margin, y), line, fontsize=font_size, fontname="cour")
            y += line_height

        if document.page_count == 0:
            document.new_page(width=page_width, height=page_height)
        document.save(output_path)
        document.close()

    def _write_csv_pdf(self, output_path: Path, title: str, rows: List[List[str]]) -> None:
        document = fitz.open()
        margin = 36
        page_width = 792
        page_height = 612
        if not rows:
            self._write_text_pdf(output_path, title, "No rows found.")
            return

        columns = max(len(row) for row in rows)
        visible_columns = min(columns, 8)
        col_width = (page_width - margin * 2) / max(visible_columns, 1)
        row_height = 18
        font_size = 7.8 if visible_columns > 5 else 8.6
        page = document.new_page(width=page_width, height=page_height)
        y = margin
        page.insert_text((margin, y), self._title_from_name(title), fontsize=13, fontname="helv")
        y += row_height * 1.5

        for row_index, row in enumerate(rows):
            if y + row_height > page_height - margin:
                page = document.new_page(width=page_width, height=page_height)
                y = margin
            fill = (0.94, 0.97, 1) if row_index == 0 else (1, 1, 1)
            for col_index in range(visible_columns):
                x = margin + col_index * col_width
                rect = fitz.Rect(x, y - 11, x + col_width, y + 5)
                page.draw_rect(rect, color=(0.82, 0.87, 0.92), fill=fill, width=0.4)
                value = str(row[col_index] if col_index < len(row) else "").replace("\n", " ")
                page.insert_text((x + 3, y), value[:42], fontsize=font_size, fontname="helv")
            y += row_height

        if columns > visible_columns:
            warnings_page = document[-1]
            warnings_page.insert_text(
                (margin, page_height - margin / 2),
                f"{columns - visible_columns} additional columns were omitted from this preview-style PDF.",
                fontsize=8,
                fontname="helv",
            )
        document.save(output_path)
        document.close()

    def _wrapped_lines(self, text: str, max_chars: int) -> Iterable[str]:
        for raw_line in text.splitlines() or [""]:
            if not raw_line:
                yield ""
                continue
            wrapped = textwrap.wrap(
                raw_line,
                width=max_chars,
                replace_whitespace=False,
                drop_whitespace=False,
                break_long_words=True,
            )
            yield from (wrapped or [""])

    def _pages_to_text(self, pages: List[Dict[str, object]]) -> str:
        chunks = []
        for page in pages:
            chunks.append(f"--- Page {page['page']} ---\n{str(page['text']).strip()}")
        return "\n\n".join(chunks).strip() + "\n"

    def _pages_to_markdown(self, source_name: str, pages: List[Dict[str, object]]) -> str:
        chunks = [f"# {self._title_from_name(source_name)}"]
        for page in pages:
            chunks.append(f"## Page {page['page']}\n\n{str(page['text']).strip()}")
        return "\n\n".join(chunks).strip() + "\n"

    def _plain_text_to_markdown(self, source_name: str, text: str) -> str:
        title = self._title_from_name(source_name)
        return f"# {title}\n\n{text.strip()}\n"

    def _write_pdf_lines_csv(self, output_path: Path, pages: List[Dict[str, object]]) -> None:
        with output_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["page", "line_number", "text"])
            for page in pages:
                lines = str(page["text"]).splitlines()
                for index, line in enumerate(lines, start=1):
                    if line.strip():
                        writer.writerow([page["page"], index, line.strip()])

    def _write_text_lines_csv(self, output_path: Path, text: str) -> None:
        with output_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["line_number", "text"])
            for index, line in enumerate(text.splitlines(), start=1):
                writer.writerow([index, line])

    def _csv_rows_to_text(self, rows: List[List[str]]) -> str:
        return "\n".join("\t".join(cell for cell in row) for row in rows).strip() + "\n"

    def _csv_rows_to_markdown(self, rows: List[List[str]]) -> str:
        if not rows:
            return "# CSV Export\n\nNo rows found.\n"

        width = max(len(row) for row in rows)
        normalized = [row + [""] * (width - len(row)) for row in rows]
        header = [cell.strip() or f"Column {index + 1}" for index, cell in enumerate(normalized[0])]
        body = normalized[1:]
        lines = [
            "| " + " | ".join(self._escape_markdown_cell(cell) for cell in header) + " |",
            "| " + " | ".join("---" for _ in header) + " |",
        ]
        for row in body:
            lines.append("| " + " | ".join(self._escape_markdown_cell(cell) for cell in row) + " |")
        return "\n".join(lines) + "\n"

    def _read_csv(self, path: Path) -> List[List[str]]:
        try:
            text = self._read_utf8(path)
            delimiter = self._detect_csv_delimiter(text)
            return [row for row in csv.reader(StringIO(text), delimiter=delimiter)]
        except csv.Error as exc:
            raise AppError("CORRUPTED_FILE", "We could not read this CSV file.", "conversion_error", 400) from exc

    def _read_utf8(self, path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as exc:
            raise AppError("UNSUPPORTED_FILE_TYPE", "Only UTF-8 text files are supported right now.", "conversion_error", 400) from exc

    def _write_text(self, output_path: Path, text: str) -> None:
        output_path.write_text(text, encoding="utf-8")

    def _output(self, output_path: Path, extension: str, warnings: List[str]) -> ConversionOutput:
        return ConversionOutput(
            path=output_path,
            file_name=output_path.name,
            mime_type=DOCUMENT_MIME_TYPES[extension],
            extension=extension,
            warnings=warnings,
        )

    @staticmethod
    def _detect_csv_delimiter(text: str) -> str:
        try:
            return csv.Sniffer().sniff(text[:8192], delimiters=[",", ";", "\t", "|"]).delimiter
        except csv.Error:
            return ","

    def _page_numbers(self, page_count: int, page_range: str | None) -> Sequence[int]:
        if not page_range:
            return list(range(1, page_count + 1))

        selected = set()
        try:
            for part in str(page_range).split(","):
                part = part.strip()
                if not part:
                    continue
                if "-" in part:
                    start_raw, end_raw = part.split("-", 1)
                    start, end = int(start_raw), int(end_raw)
                    if start > end:
                        start, end = end, start
                    selected.update(range(start, end + 1))
                else:
                    selected.add(int(part))
        except ValueError as exc:
            raise AppError("INVALID_PAGE_RANGE", "Enter a valid page range such as 1-3 or 1,3,5.", "conversion_error", 400) from exc

        page_numbers = [number for number in sorted(selected) if 1 <= number <= page_count]
        if not page_numbers:
            raise AppError("INVALID_PAGE_RANGE", "The selected page range is outside this PDF.", "conversion_error", 400)
        return page_numbers

    @staticmethod
    def _escape_markdown_cell(value: str) -> str:
        return str(value).replace("|", "\\|").replace("\n", " ").strip()

    @staticmethod
    def _title_from_name(value: str) -> str:
        return value.replace("-", " ").replace("_", " ").strip().title() or "Converted Document"
