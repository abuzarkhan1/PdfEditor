from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, List, Optional

import fitz


@dataclass(frozen=True)
class StreamRewriteResult:
    rewritten: bool
    reason: str
    stream_xref: Optional[int] = None


@dataclass(frozen=True)
class _Candidate:
    start: int
    end: int
    replacement: bytes


class ContentStreamEditor:
    """Conservative text replacement for simple PDF content streams.

    This intentionally handles only text-showing operators whose decoded text
    exactly matches the selected span. More complex encodings and fragmented
    streams should fall back to the visual replacement layer.
    """

    _LITERAL = rb"\((?:\\.|[^\\()])*\)"
    _HEX = rb"(?<!<)<[0-9A-Fa-f\s]+>(?!>)"
    _STRING = rb"(?:" + _LITERAL + rb"|" + _HEX + rb")"

    _TJ_LITERAL = re.compile(rb"(?P<string>" + _STRING + rb")(?P<space>\s*)Tj\b", re.DOTALL)
    _TJ_ARRAY = re.compile(rb"(?P<array>\[(?:[^\[\]]|\\.)*?\])(?P<space>\s*)TJ\b", re.DOTALL)
    _SINGLE_QUOTE = re.compile(rb"(?P<string>" + _STRING + rb")(?P<space>\s*)'", re.DOTALL)
    _DOUBLE_QUOTE = re.compile(
        rb"(?P<prefix>[+-]?(?:\d+\.?\d*|\.\d+)\s+[+-]?(?:\d+\.?\d*|\.\d+)\s+)"
        rb"(?P<string>" + _STRING + rb")(?P<space>\s*)\"",
        re.DOTALL,
    )
    _ARRAY_STRING = re.compile(rb"(?P<string>" + _STRING + rb")", re.DOTALL)

    def replace_text(self, document: fitz.Document, page_index: int, old_text: str, replacement_text: str) -> StreamRewriteResult:
        if not old_text:
            return StreamRewriteResult(False, "empty_source_text")

        page = document[page_index]
        matches: List[tuple[int, _Candidate]] = []
        for xref in page.get_contents():
            stream = document.xref_stream(xref)
            if not stream:
                continue
            for candidate in self._candidates(stream, old_text, replacement_text):
                matches.append((xref, candidate))

        if not matches:
            return StreamRewriteResult(False, "source_text_not_found")
        if len(matches) > 1:
            return StreamRewriteResult(False, "ambiguous_source_text")

        xref, candidate = matches[0]
        stream = document.xref_stream(xref)
        updated = stream[: candidate.start] + candidate.replacement + stream[candidate.end :]
        document.update_stream(xref, updated)
        return StreamRewriteResult(True, "rewritten", xref)

    def _candidates(self, stream: bytes, old_text: str, replacement_text: str) -> List[_Candidate]:
        candidates: List[_Candidate] = []
        candidates.extend(self._string_operator_candidates(stream, old_text, replacement_text, self._TJ_LITERAL, self._tj_replacement))
        candidates.extend(self._array_operator_candidates(stream, old_text, replacement_text))
        candidates.extend(
            self._string_operator_candidates(stream, old_text, replacement_text, self._SINGLE_QUOTE, self._single_quote_replacement)
        )
        candidates.extend(
            self._string_operator_candidates(stream, old_text, replacement_text, self._DOUBLE_QUOTE, self._double_quote_replacement)
        )
        return sorted(candidates, key=lambda candidate: candidate.start)

    def _string_operator_candidates(
        self,
        stream: bytes,
        old_text: str,
        replacement_text: str,
        pattern: re.Pattern[bytes],
        replacement_builder: Callable[[re.Match[bytes], str], bytes],
    ) -> List[_Candidate]:
        candidates: List[_Candidate] = []
        for match in pattern.finditer(stream):
            if self._decode_pdf_string(match.group("string")) != old_text:
                continue
            candidates.append(_Candidate(match.start(), match.end(), replacement_builder(match, replacement_text)))
        return candidates

    def _array_operator_candidates(self, stream: bytes, old_text: str, replacement_text: str) -> List[_Candidate]:
        candidates: List[_Candidate] = []
        for match in self._TJ_ARRAY.finditer(stream):
            array = match.group("array")
            decoded = "".join(self._decode_pdf_string(item.group("string")) for item in self._ARRAY_STRING.finditer(array))
            if decoded != old_text:
                continue
            replacement = b"[" + self._pdf_hex_string(replacement_text) + b"]" + match.group("space") + b"TJ"
            candidates.append(_Candidate(match.start(), match.end(), replacement))
        return candidates

    def _tj_replacement(self, match: re.Match[bytes], replacement_text: str) -> bytes:
        return self._pdf_hex_string(replacement_text) + match.group("space") + b"Tj"

    def _single_quote_replacement(self, match: re.Match[bytes], replacement_text: str) -> bytes:
        return self._pdf_hex_string(replacement_text) + match.group("space") + b"'"

    def _double_quote_replacement(self, match: re.Match[bytes], replacement_text: str) -> bytes:
        return match.group("prefix") + self._pdf_hex_string(replacement_text) + match.group("space") + b'"'

    def _decode_pdf_string(self, value: bytes) -> str:
        if value.startswith(b"<"):
            return self._decode_pdf_bytes(self._hex_bytes(value))
        return self._decode_pdf_bytes(self._literal_bytes(value))

    @staticmethod
    def _pdf_hex_string(value: str) -> bytes:
        return b"<" + value.encode("latin-1", errors="replace").hex().encode("ascii") + b">"

    @staticmethod
    def _decode_pdf_bytes(value: bytes) -> str:
        if value.startswith(b"\xfe\xff"):
            return value[2:].decode("utf-16-be", errors="replace")
        if value.startswith(b"\xff\xfe"):
            return value[2:].decode("utf-16-le", errors="replace")
        return value.decode("latin-1", errors="replace")

    @staticmethod
    def _hex_bytes(value: bytes) -> bytes:
        cleaned = re.sub(rb"\s+", b"", value[1:-1])
        if len(cleaned) % 2:
            cleaned += b"0"
        return bytes.fromhex(cleaned.decode("ascii"))

    @staticmethod
    def _literal_bytes(value: bytes) -> bytes:
        body = value[1:-1]
        output = bytearray()
        index = 0
        while index < len(body):
            char = body[index]
            if char != 0x5C:
                output.append(char)
                index += 1
                continue

            index += 1
            if index >= len(body):
                break

            escaped = body[index]
            index += 1
            simple = {
                ord("n"): b"\n",
                ord("r"): b"\r",
                ord("t"): b"\t",
                ord("b"): b"\b",
                ord("f"): b"\f",
                ord("("): b"(",
                ord(")"): b")",
                ord("\\"): b"\\",
            }
            if escaped in simple:
                output.extend(simple[escaped])
                continue

            if escaped in (ord("\n"), ord("\r")):
                if escaped == ord("\r") and index < len(body) and body[index] == ord("\n"):
                    index += 1
                continue

            if ord("0") <= escaped <= ord("7"):
                octal = bytes([escaped])
                for _ in range(2):
                    if index < len(body) and ord("0") <= body[index] <= ord("7"):
                        octal += bytes([body[index]])
                        index += 1
                output.append(int(octal, 8))
                continue

            output.append(escaped)

        return bytes(output)
