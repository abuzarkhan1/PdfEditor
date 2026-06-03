from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

import fitz

from app.pdf_engine.content_stream_editor import ContentStreamEditor


@dataclass(frozen=True)
class TextRewriteResult:
    rewritten: bool
    reason: str
    stream_xref: int | None = None


class TextRewriter:
    def __init__(self) -> None:
        self.content_stream_editor = ContentStreamEditor()

    def can_rewrite(self, operation: Dict[str, Any]) -> bool:
        if operation.get("strategy") != "true_content_stream_rewrite":
            return False
        if operation.get("operation_type") != "replace_text":
            return False

        old_text = operation.get("target", {}).get("old_text", "")
        replacement_text = operation.get("replacement", {}).get("text", "")
        quality = operation.get("quality", {})
        return bool(old_text and replacement_text and not quality.get("text_overflow"))

    def rewrite_operation(self, document: fitz.Document, operation: Dict[str, Any]) -> TextRewriteResult:
        if not self.can_rewrite(operation):
            return TextRewriteResult(False, "operation_not_rewriteable")

        page_index = int(operation["page_number"]) - 1
        old_text = operation["target"]["old_text"]
        replacement_text = operation["replacement"]["text"]
        before = document[page_index].get_text()
        if before.count(old_text) != 1:
            return TextRewriteResult(False, "ambiguous_page_text")

        page = document[page_index]
        original_streams = {xref: document.xref_stream(xref) for xref in page.get_contents()}
        result = self.content_stream_editor.replace_text(document, page_index, old_text, replacement_text)
        if not result.rewritten:
            return TextRewriteResult(False, result.reason, result.stream_xref)

        after = document[page_index].get_text()
        if replacement_text not in after:
            self._restore_streams(document, original_streams)
            return TextRewriteResult(False, "rewrite_verification_failed", result.stream_xref)
        if old_text != replacement_text and old_text in after:
            self._restore_streams(document, original_streams)
            return TextRewriteResult(False, "rewrite_left_source_text", result.stream_xref)

        return TextRewriteResult(True, result.reason, result.stream_xref)

    @staticmethod
    def _restore_streams(document: fitz.Document, streams: Dict[int, bytes]) -> None:
        for xref, stream in streams.items():
            document.update_stream(xref, stream)
