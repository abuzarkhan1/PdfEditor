from __future__ import annotations

import hashlib
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

import fitz
from PIL import Image, ImageColor, ImageSequence, UnidentifiedImageError

from app.core.exceptions import AppError
from app.converters.registry import normalize_format


@dataclass(frozen=True)
class ConversionOutput:
    path: Path
    file_name: str
    mime_type: str
    extension: str
    warnings: List[str]


MIME_TYPES = {
    "jpg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "tiff": "image/tiff",
    "bmp": "image/bmp",
    "pdf": "application/pdf",
    "zip": "application/zip",
}


class ImageConversionEngine:
    def convert(self, source_path: Path, output_dir: Path, source_name: str, source_format: str, target_format: str, settings: Dict) -> List[ConversionOutput]:
        source_format = normalize_format(source_format)
        target_format = normalize_format(target_format)
        output_dir.mkdir(parents=True, exist_ok=True)

        if source_format == "pdf":
            return self._pdf_to_images(source_path, output_dir, source_name, target_format, settings)
        if target_format == "pdf":
            return [self._image_to_pdf(source_path, output_dir, source_name, settings)]
        return [self._image_to_image(source_path, output_dir, source_name, target_format, settings)]

    def _image_to_image(self, source_path: Path, output_dir: Path, source_name: str, target_format: str, settings: Dict) -> ConversionOutput:
        try:
            with Image.open(source_path) as source:
                save_kwargs = self._save_kwargs(target_format, settings)
                frame_paths: List[Path] = []
                frame_count = getattr(source, "n_frames", 1)
                for index, frame in enumerate(ImageSequence.Iterator(source), start=1):
                    image = self._prepare_image(frame, target_format, settings)
                    suffix = "" if frame_count == 1 else f"-page-{index}"
                    output_path = output_dir / f"{source_name}{suffix}.{self._extension(target_format)}"
                    image.save(output_path, self._pillow_format(target_format), **save_kwargs)
                    frame_paths.append(output_path)
        except UnidentifiedImageError as exc:
            raise AppError("CORRUPTED_FILE", "We could not read this image. It may be damaged.", "conversion_error", 400) from exc
        except OSError as exc:
            raise AppError("CONVERSION_FAILED", "The image conversion failed.", "conversion_error", 500) from exc

        if len(frame_paths) > 1:
            zip_path = output_dir / f"{source_name}-{target_format}-frames.zip"
            with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                for image_path in frame_paths:
                    archive.write(image_path, image_path.name)
            return ConversionOutput(
                path=zip_path,
                file_name=zip_path.name,
                mime_type=MIME_TYPES["zip"],
                extension="zip",
                warnings=["Multi-frame image output was packaged as a ZIP file."],
            )

        output_path = frame_paths[0]
        return ConversionOutput(
            path=output_path,
            file_name=output_path.name,
            mime_type=MIME_TYPES[target_format],
            extension=self._extension(target_format),
            warnings=[],
        )

    def _image_to_pdf(self, source_path: Path, output_dir: Path, source_name: str, settings: Dict) -> ConversionOutput:
        output_path = output_dir / f"{source_name}.pdf"
        try:
            with Image.open(source_path) as source:
                frames = [self._prepare_pdf_frame(frame, settings) for frame in ImageSequence.Iterator(source)]
                if not frames:
                    raise AppError("CORRUPTED_FILE", "We could not read this image. It may be damaged.", "conversion_error", 400)
                if self._has_pdf_layout_settings(settings):
                    frames = [self._layout_pdf_frame(frame, settings) for frame in frames]
                first, rest = frames[0], frames[1:]
                first.save(output_path, "PDF", save_all=bool(rest), append_images=rest, resolution=int(settings.get("dpi") or 144))
        except UnidentifiedImageError as exc:
            raise AppError("CORRUPTED_FILE", "We could not read this image. It may be damaged.", "conversion_error", 400) from exc
        except OSError as exc:
            raise AppError("CONVERSION_FAILED", "The PDF conversion failed.", "conversion_error", 500) from exc

        return ConversionOutput(path=output_path, file_name=output_path.name, mime_type=MIME_TYPES["pdf"], extension="pdf", warnings=[])

    def _pdf_to_images(self, source_path: Path, output_dir: Path, source_name: str, target_format: str, settings: Dict) -> List[ConversionOutput]:
        try:
            document = self._open_pdf(source_path, settings)
        except AppError:
            raise
        except Exception as exc:
            raise AppError("CORRUPTED_FILE", "We could not read this PDF. It may be damaged.", "conversion_error", 400) from exc

        try:
            page_numbers = self._page_numbers(document.page_count, settings.get("page_range"))
            dpi = int(settings.get("dpi") or 144)
            zoom = max(dpi, 72) / 72
            matrix = fitz.Matrix(zoom, zoom)
            image_paths: List[Path] = []
            for page_number in page_numbers:
                page = document.load_page(page_number - 1)
                pixmap = page.get_pixmap(matrix=matrix, alpha=False)
                image_path = output_dir / f"{source_name}-page-{page_number}.{self._extension(target_format)}"
                self._write_pixmap(pixmap, image_path, target_format, settings)
                image_paths.append(image_path)
        finally:
            document.close()

        if len(image_paths) == 1:
            image_path = image_paths[0]
            return [
                ConversionOutput(
                    path=image_path,
                    file_name=image_path.name,
                    mime_type=MIME_TYPES[target_format],
                    extension=self._extension(target_format),
                    warnings=[],
                )
            ]

        zip_path = output_dir / f"{source_name}-{target_format}-pages.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for image_path in image_paths:
                archive.write(image_path, image_path.name)
        return [
            ConversionOutput(
                path=zip_path,
                file_name=zip_path.name,
                mime_type=MIME_TYPES["zip"],
                extension="zip",
                warnings=["Multi-page PDF output was packaged as a ZIP file."],
            )
        ]

    def _write_pixmap(self, pixmap: fitz.Pixmap, image_path: Path, target_format: str, settings: Dict) -> None:
        if target_format == "png":
            pixmap.save(image_path)
            return

        image = Image.frombytes("RGB", [pixmap.width, pixmap.height], pixmap.samples)
        save_kwargs = self._save_kwargs(target_format, settings)
        image.save(image_path, self._pillow_format(target_format), **save_kwargs)

    def _prepare_image(self, image: Image.Image, target_format: str, settings: Dict) -> Image.Image:
        working = image.copy()
        working = self._resize(working, settings)
        if target_format in {"jpg", "pdf"}:
            return self._flatten_transparency(working, settings)
        if target_format == "png":
            return working.convert("RGBA") if "A" in working.getbands() else working.convert("RGB")
        return working.convert("RGB")

    def _prepare_pdf_frame(self, image: Image.Image, settings: Dict) -> Image.Image:
        return self._flatten_transparency(self._resize(image.copy(), settings), settings)

    def _layout_pdf_frame(self, image: Image.Image, settings: Dict) -> Image.Image:
        dpi = int(settings.get("dpi") or 144)
        page_width_pt, page_height_pt = self._page_size_points(str(settings.get("page_size") or "auto"), image.size)
        if str(settings.get("orientation") or "auto").lower() == "landscape" and page_height_pt > page_width_pt:
            page_width_pt, page_height_pt = page_height_pt, page_width_pt
        if str(settings.get("orientation") or "auto").lower() == "portrait" and page_width_pt > page_height_pt:
            page_width_pt, page_height_pt = page_height_pt, page_width_pt

        page_size = (max(int(page_width_pt / 72 * dpi), 1), max(int(page_height_pt / 72 * dpi), 1))
        margin_px = max(int(float(settings.get("margin") or 0) / 72 * dpi), 0)
        available = (max(page_size[0] - margin_px * 2, 1), max(page_size[1] - margin_px * 2, 1))
        background = ImageColor.getrgb(str(settings.get("background_color") or "#ffffff"))
        canvas = Image.new("RGB", page_size, background)
        working = image.convert("RGB")
        fit_mode = str(settings.get("fit") or "contain").lower()

        if fit_mode == "stretch":
            fitted = working.resize(available, Image.Resampling.LANCZOS)
        else:
            ratio = max(available[0] / working.width, available[1] / working.height) if fit_mode == "cover" else min(
                available[0] / working.width,
                available[1] / working.height,
            )
            size = (max(int(working.width * ratio), 1), max(int(working.height * ratio), 1))
            fitted = working.resize(size, Image.Resampling.LANCZOS)
            if fit_mode == "cover":
                left = max((fitted.width - available[0]) // 2, 0)
                top = max((fitted.height - available[1]) // 2, 0)
                fitted = fitted.crop((left, top, left + available[0], top + available[1]))

        left = margin_px + max((available[0] - fitted.width) // 2, 0)
        top = margin_px + max((available[1] - fitted.height) // 2, 0)
        canvas.paste(fitted, (left, top))
        return canvas

    def _resize(self, image: Image.Image, settings: Dict) -> Image.Image:
        width = settings.get("width")
        height = settings.get("height")
        if not width and not height:
            return image
        current_width, current_height = image.size
        width = int(width or round(current_width * int(height) / current_height))
        height = int(height or round(current_height * int(width) / current_width))
        if width <= 0 or height <= 0:
            raise AppError("INVALID_SETTINGS", "Image dimensions must be greater than zero.", "conversion_error", 400)
        return image.resize((width, height), Image.Resampling.LANCZOS)

    def _flatten_transparency(self, image: Image.Image, settings: Dict) -> Image.Image:
        background = ImageColor.getrgb(str(settings.get("background_color") or "#ffffff"))
        if image.mode in {"RGBA", "LA"} or "transparency" in image.info:
            base = Image.new("RGB", image.size, background)
            alpha = image.convert("RGBA").split()[-1]
            base.paste(image.convert("RGBA"), mask=alpha)
            return base
        return image.convert("RGB")

    def _save_kwargs(self, target_format: str, settings: Dict) -> Dict:
        quality = int(settings.get("quality") or 90)
        quality = min(max(quality, 1), 100)
        if target_format == "jpg":
            return {"quality": quality, "optimize": True}
        if target_format == "webp":
            return {"quality": quality, "method": 6}
        if target_format == "tiff":
            return {"compression": "tiff_lzw"}
        return {}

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

    def _open_pdf(self, source_path: Path, settings: Dict) -> fitz.Document:
        document = fitz.open(source_path)
        if document.is_encrypted:
            password = str(settings.get("password") or "")
            if not password or not document.authenticate(password):
                document.close()
                raise AppError("PASSWORD_REQUIRED", "This PDF is password-protected. Enter the password to continue.", "conversion_error", 400)
        return document

    @staticmethod
    def _has_pdf_layout_settings(settings: Dict) -> bool:
        return any(key in settings for key in {"page_size", "orientation", "fit", "margin"})

    @staticmethod
    def _page_size_points(page_size: str, image_size: tuple[int, int]) -> tuple[float, float]:
        normalized = page_size.lower()
        if normalized == "letter":
            return 612, 792
        if normalized == "legal":
            return 612, 1008
        if normalized == "a4":
            return 595, 842
        width, height = image_size
        return max(width, 1), max(height, 1)

    @staticmethod
    def _extension(target_format: str) -> str:
        return "jpg" if target_format == "jpeg" else target_format

    @staticmethod
    def _pillow_format(target_format: str) -> str:
        if target_format == "jpg":
            return "JPEG"
        if target_format == "tiff":
            return "TIFF"
        return target_format.upper()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
