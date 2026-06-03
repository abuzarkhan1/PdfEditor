from __future__ import annotations

import base64
import binascii
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.exceptions import AppError, NotFoundError
from app.core.storage import LocalStorage
from app.models.audit_log import AuditLog
from app.models.edit_operation import EditOperation
from app.models.user import User
from app.pdf_engine.edit_planner import EditPlanner
from app.pdf_engine.hit_tester import HitTester
from app.pdf_engine.quality_checker import QualityChecker
from app.repositories.audit_repository import AuditRepository
from app.repositories.document_repository import DocumentRepository
from app.repositories.operation_repository import OperationRepository
from app.repositories.page_repository import PageRepository
from app.utils.serializers import operation_to_dict


class EditorService:
    def __init__(self, storage: LocalStorage, db: Session) -> None:
        self.storage = storage
        self.documents = DocumentRepository(db)
        self.pages = PageRepository(db)
        self.operations = OperationRepository(db)
        self.audit_logs = AuditRepository(db)
        self.hit_tester = HitTester()
        self.edit_planner = EditPlanner()
        self.quality_checker = QualityChecker()

    def hit_test(self, payload: Dict, user: User) -> Dict:
        page = self._page_for_user(payload["document_id"], payload["page_number"], user)
        page_structure = page.structure_json
        return self.hit_tester.hit_test(
            page_structure,
            payload["x"],
            payload["y"],
            payload.get("zoom", 1),
            payload.get("coordinates", "page"),
            payload.get("selection_mode", "span"),
        )

    def replace_text(self, payload: Dict, user: User) -> Dict:
        page, span = self._span_for_payload(payload, user)
        plan = self.edit_planner.plan_replace_text(span, payload["replacement_text"])
        return self._create_text_operation(
            user=user,
            document_id=payload["document_id"],
            page=page,
            operation_type="replace_text",
            target=self._target_for_span(span),
            replacement={
                "text": payload["replacement_text"],
                "font": span["font"].get("normalized_name", "Unknown fallback"),
                "font_size": span["font"].get("size", 12),
                "color": span.get("color", "#000000"),
                "alignment": "left",
            },
            strategy=plan["strategy"],
            strategy_label=plan["label"],
            audit_action="operation.replace_text",
        )

    def add_text(self, payload: Dict, user: User) -> Dict:
        page = self._page_for_user(payload["document_id"], payload["page_number"], user)
        font_size = float(payload.get("font_size") or 12)
        bbox = self._bbox_for_text(payload["x"], payload["y"], payload["text"], font_size)
        baseline = float(payload["y"]) + font_size
        target = {
            "span_id": f"new:{uuid4()}",
            "bbox": bbox,
            "old_text": "",
            "baseline": baseline,
            "font": {
                "normalized_name": payload.get("font", "Helvetica"),
                "size": font_size,
                "weight": "regular",
                "style": "normal",
                "is_subset": False,
            },
            "source": "user",
            "confidence": 1,
            "ocr": None,
        }
        return self._create_text_operation(
            user=user,
            document_id=payload["document_id"],
            page=page,
            operation_type="add_text",
            target=target,
            replacement={
                "text": payload["text"],
                "font": payload.get("font", "Helvetica"),
                "font_size": font_size,
                "color": payload.get("color", "#000000"),
                "alignment": "left",
                "x": float(payload["x"]),
                "y": float(payload["y"]),
                "bbox": bbox,
                "baseline": baseline,
            },
            strategy="intelligent_replacement_layer",
            strategy_label="Smart edit",
            audit_action="operation.add_text",
        )

    def add_image(self, payload: Dict, user: User) -> Dict:
        page = self._page_for_user(payload["document_id"], payload["page_number"], user)
        image = self._decode_image_data_url(payload["data_url"])
        asset_name = f"{uuid4()}{image['extension']}"
        self.storage.save_asset(payload["document_id"], asset_name, image["data"])
        bbox = self._bbox_from_dimensions(payload["x"], payload["y"], payload["width"], payload["height"])
        target = {
            "span_id": f"image:{uuid4()}",
            "bbox": bbox,
            "old_text": "",
            "baseline": bbox[3],
            "font": {},
            "source": "user",
            "confidence": 1,
            "ocr": None,
        }
        return self._create_text_operation(
            user=user,
            document_id=payload["document_id"],
            page=page,
            operation_type="add_image",
            target=target,
            replacement={
                "text": "",
                "font": "",
                "font_size": 0,
                "color": "#000000",
                "alignment": "left",
                "x": float(payload["x"]),
                "y": float(payload["y"]),
                "width": float(payload["width"]),
                "height": float(payload["height"]),
                "bbox": bbox,
                "asset_key": f"assets/{asset_name}",
                "asset_url": f"/api/editor/assets/{payload['document_id']}/{asset_name}",
                "mime_type": image["mime_type"],
                "file_name": payload.get("file_name") or asset_name,
            },
            strategy="image_overlay",
            strategy_label="Image",
            audit_action="operation.add_image",
        )

    def add_signature(self, payload: Dict, user: User) -> Dict:
        page = self._page_for_user(payload["document_id"], payload["page_number"], user)
        font_size = float(payload.get("font_size") or 24)
        bbox = self._bbox_for_text(payload["x"], payload["y"], payload["text"], font_size)
        target = {
            "span_id": f"signature:{uuid4()}",
            "bbox": bbox,
            "old_text": "",
            "baseline": float(payload["y"]) + font_size,
            "font": {
                "normalized_name": "Times Serif Italic",
                "size": font_size,
                "weight": "regular",
                "style": "italic",
                "is_subset": False,
            },
            "source": "user",
            "confidence": 1,
            "ocr": None,
        }
        return self._create_text_operation(
            user=user,
            document_id=payload["document_id"],
            page=page,
            operation_type="signature",
            target=target,
            replacement={
                "text": payload["text"],
                "font": "Times Serif Italic",
                "font_size": font_size,
                "color": payload.get("color", "#111111"),
                "alignment": "left",
                "x": float(payload["x"]),
                "y": float(payload["y"]),
                "bbox": bbox,
                "baseline": float(payload["y"]) + font_size,
            },
            strategy="signature_layer",
            strategy_label="Signature",
            audit_action="operation.add_signature",
        )

    def delete_text(self, payload: Dict, user: User) -> Dict:
        page, span = self._span_for_payload(payload, user)
        target = self._target_for_span(span)
        strategy, strategy_label = self._visual_strategy_for_target(target)
        return self._create_text_operation(
            user=user,
            document_id=payload["document_id"],
            page=page,
            operation_type="delete_text",
            target=target,
            replacement={
                "text": "",
                "font": span["font"].get("normalized_name", "Unknown fallback"),
                "font_size": span["font"].get("size", 12),
                "color": span.get("color", "#000000"),
                "alignment": "left",
            },
            strategy=strategy,
            strategy_label=strategy_label,
            audit_action="operation.delete_text",
        )

    def move_text(self, payload: Dict, user: User) -> Dict:
        page, span = self._span_for_payload(payload, user)
        target = self._target_for_span(span)
        strategy, strategy_label = self._visual_strategy_for_target(target)
        return self._create_text_operation(
            user=user,
            document_id=payload["document_id"],
            page=page,
            operation_type="move_text",
            target=target,
            replacement=self._replacement_from_span_at(span, payload["x"], payload["y"]),
            strategy=strategy,
            strategy_label=strategy_label,
            audit_action="operation.move_text",
        )

    def update_style(self, payload: Dict, user: User) -> Dict:
        page, span = self._span_for_payload(payload, user)
        target = self._target_for_span(span)
        strategy, strategy_label = self._visual_strategy_for_target(target)
        return self._create_text_operation(
            user=user,
            document_id=payload["document_id"],
            page=page,
            operation_type="change_style",
            target=target,
            replacement={
                "text": span.get("text", ""),
                "font": span["font"].get("normalized_name", "Unknown fallback"),
                "font_size": payload.get("font_size") or span["font"].get("size", 12),
                "color": payload.get("color") or span.get("color", "#000000"),
                "alignment": "left",
                "x": float(span["bbox"][0]),
                "y": float(span["bbox"][1]),
                "bbox": span["bbox"],
                "baseline": span.get("baseline", span["bbox"][3]),
            },
            strategy=strategy,
            strategy_label=strategy_label,
            audit_action="operation.change_style",
        )

    def highlight_text(self, payload: Dict, user: User) -> Dict:
        page, span = self._span_for_payload(payload, user)
        return self._create_text_operation(
            user=user,
            document_id=payload["document_id"],
            page=page,
            operation_type="highlight",
            target=self._target_for_span(span),
            replacement={
                "text": "",
                "font": span["font"].get("normalized_name", "Unknown fallback"),
                "font_size": span["font"].get("size", 12),
                "color": payload.get("color", "#facc15"),
                "opacity": payload.get("opacity", 0.35),
                "alignment": "left",
            },
            strategy="visual_markup",
            strategy_label="Smart markup",
            audit_action="operation.highlight",
        )

    def redact_text(self, payload: Dict, user: User) -> Dict:
        page, span = self._span_for_payload(payload, user)
        return self._create_text_operation(
            user=user,
            document_id=payload["document_id"],
            page=page,
            operation_type="redact",
            target=self._target_for_span(span),
            replacement={
                "text": "",
                "font": span["font"].get("normalized_name", "Unknown fallback"),
                "font_size": span["font"].get("size", 12),
                "color": payload.get("color", "#000000"),
                "alignment": "left",
            },
            strategy="pdf_native_redaction",
            strategy_label="Redaction",
            audit_action="operation.redact",
        )

    def list_operations(self, document_id: str, user: User) -> List[Dict]:
        self._document_for_user(document_id, user)
        return [operation_to_dict(operation) for operation in self.operations.list_for_document(document_id)]

    def get_asset_path(self, document_id: str, asset_name: str, user: User) -> Path:
        self._document_for_user(document_id, user)
        return self.storage.asset_path(document_id, f"assets/{Path(asset_name).name}")

    def active_operations(self, document_id: str, user: User) -> List[Dict]:
        return [operation for operation in self.list_operations(document_id, user) if operation["status"] == "active"]

    def undo(self, document_id: str, user: User) -> Dict:
        self._document_for_user(document_id, user)
        operations = self.operations.list_for_document(document_id)
        for operation in reversed(operations):
            if operation.status == "active":
                payload = dict(operation.payload_json)
                payload["status"] = "undone"
                payload["updated_at"] = self._now().isoformat()
                operation = self.operations.update(operation, status="undone", payload_json=payload, updated_at=self._now())
                self._audit(user, document_id, "operation.undo", {"operation_id": operation.id})
                return operation_to_dict(operation)
        raise AppError("NOTHING_TO_UNDO", "There is nothing to undo.", "edit_error")

    def redo(self, document_id: str, user: User) -> Dict:
        self._document_for_user(document_id, user)
        operations = self.operations.list_for_document(document_id)
        for operation in operations:
            if operation.status == "undone":
                payload = dict(operation.payload_json)
                payload["status"] = "active"
                payload["updated_at"] = self._now().isoformat()
                operation = self.operations.update(operation, status="active", payload_json=payload, updated_at=self._now())
                self._audit(user, document_id, "operation.redo", {"operation_id": operation.id})
                return operation_to_dict(operation)
        raise AppError("NOTHING_TO_REDO", "There is nothing to redo.", "edit_error")

    def update_operation(self, operation_id: str, payload: Dict, user: User) -> Dict:
        operation = self.operations.get(operation_id)
        if not operation:
            raise NotFoundError("The edit operation could not be found.")
        self._document_for_user(operation.document_id, user)

        operation_payload = dict(operation.payload_json)
        replacement = dict(operation_payload.get("replacement", {}))
        operation_payload["replacement"] = replacement

        if payload.get("replacement_text") is not None and operation.operation_type != "delete_text":
            replacement["text"] = payload["replacement_text"]
        if payload.get("font_size") is not None:
            replacement["font_size"] = payload["font_size"]
        if payload.get("color") is not None:
            replacement["color"] = payload["color"]
        if payload.get("x") is not None or payload.get("y") is not None:
            self._move_replacement(operation_payload, payload.get("x"), payload.get("y"))

        if operation.operation_type == "add_text":
            replacement["bbox"] = self._bbox_for_text(
                replacement.get("x", operation_payload["target"]["bbox"][0]),
                replacement.get("y", operation_payload["target"]["bbox"][1]),
                replacement.get("text", ""),
                float(replacement.get("font_size", 12) or 12),
            )
            replacement["baseline"] = float(replacement["bbox"][1]) + float(replacement.get("font_size", 12) or 12)
            operation_payload["target"]["bbox"] = replacement["bbox"]
            operation_payload["target"]["baseline"] = replacement["baseline"]

        if operation.operation_type == "replace_text":
            plan = self.edit_planner.plan_replace_text(
                {
                    "bbox": operation_payload["target"]["bbox"],
                    "old_text": operation_payload["target"].get("old_text", ""),
                    "source": operation_payload["target"].get("source", "pdf"),
                    "confidence": operation_payload["target"].get("confidence", 1),
                    "font": operation_payload["target"].get("font", {}),
                },
                replacement.get("text", ""),
            )
            operation_payload["strategy"] = plan["strategy"]
            operation_payload["strategy_label"] = plan["label"]
        operation_payload["quality"] = self.quality_checker.check_operation(operation_payload)
        operation_payload["updated_at"] = self._now().isoformat()

        operation = self.operations.update(operation, payload_json=operation_payload, updated_at=self._now())
        self._audit(user, operation.document_id, "operation.updated", {"operation_id": operation.id})
        return operation_to_dict(operation)

    def delete_operation(self, operation_id: str, user: User) -> Dict:
        operation = self.operations.get(operation_id)
        if not operation:
            raise NotFoundError("The edit operation could not be found.")
        self._document_for_user(operation.document_id, user)
        payload = dict(operation.payload_json)
        payload["status"] = "deleted"
        payload["updated_at"] = self._now().isoformat()
        operation = self.operations.update(operation, status="deleted", payload_json=payload, updated_at=self._now())
        self._audit(user, operation.document_id, "operation.deleted", {"operation_id": operation.id})
        return operation_to_dict(operation)

    def _touch_document(self, document_id: str, user: User, status: str) -> None:
        document = self._document_for_user(document_id, user)
        self.documents.update(document, status=status, updated_at=self._now())

    def _span_for_payload(self, payload: Dict[str, Any], user: User):
        page = self._page_for_user(payload["document_id"], payload["page_number"], user)
        span = self.hit_tester.find_span(page.structure_json, payload["span_id"])
        if span is None:
            raise NotFoundError("The selected text could not be found.")
        return page, span

    def _create_text_operation(
        self,
        *,
        user: User,
        document_id: str,
        page,
        operation_type: str,
        target: Dict[str, Any],
        replacement: Dict[str, Any],
        strategy: str,
        strategy_label: str,
        audit_action: str,
    ) -> Dict:
        existing_operations = self.list_operations(document_id, user)
        now = self._now()
        operation_id = str(uuid4())
        operation_payload = {
            "id": operation_id,
            "document_id": document_id,
            "page_number": page.page_number,
            "operation_type": operation_type,
            "target": target,
            "replacement": replacement,
            "strategy": strategy,
            "strategy_label": strategy_label,
            "quality": {},
            "order_index": len(existing_operations),
            "status": "active",
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
        }
        operation_payload["quality"] = self.quality_checker.check_operation(operation_payload)
        operation = self.operations.create(
            EditOperation(
                id=operation_id,
                document_id=document_id,
                page_id=page.id,
                page_number=page.page_number,
                operation_type=operation_type,
                payload_json=operation_payload,
                order_index=len(existing_operations),
                status="active",
            )
        )
        self._touch_document(document_id, user, "editing")
        self._audit(user, document_id, audit_action, {"operation_id": operation.id})
        return operation_to_dict(operation)

    @staticmethod
    def _target_for_span(span: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "span_id": span["id"],
            "bbox": span["bbox"],
            "old_text": span.get("text", ""),
            "baseline": span.get("baseline", span["bbox"][3]),
            "font": span.get("font", {}),
            "source": span.get("source", "pdf"),
            "confidence": span.get("confidence", 1),
            "ocr": span.get("ocr"),
        }

    @staticmethod
    def _visual_strategy_for_target(target: Dict[str, Any]) -> tuple[str, str]:
        if target.get("source") == "ocr":
            confidence = float(target.get("confidence") or 0)
            return "ocr_image_reconstruction", "Review recommended" if confidence < 0.65 else "Smart edit"
        return "intelligent_replacement_layer", "Smart edit"

    @staticmethod
    def _bbox_for_text(x: float, y: float, text: str, font_size: float) -> List[float]:
        width = max(len(text) * font_size * 0.52, font_size * 0.75)
        height = max(font_size * 1.2, 1)
        x0 = float(x)
        y0 = float(y)
        return [round(x0, 3), round(y0, 3), round(x0 + width, 3), round(y0 + height, 3)]

    @staticmethod
    def _bbox_from_dimensions(x: float, y: float, width: float, height: float) -> List[float]:
        x0 = float(x)
        y0 = float(y)
        return [round(x0, 3), round(y0, 3), round(x0 + float(width), 3), round(y0 + float(height), 3)]

    @staticmethod
    def _decode_image_data_url(data_url: str) -> Dict[str, Any]:
        header, separator, encoded = data_url.partition(",")
        if not separator or ";base64" not in header:
            raise AppError("INVALID_IMAGE", "Please choose a valid PNG or JPEG image.", "edit_error", 400)
        mime_type = header.removeprefix("data:").split(";", 1)[0].lower()
        extensions = {"image/png": ".png", "image/jpeg": ".jpg", "image/jpg": ".jpg"}
        if mime_type not in extensions:
            raise AppError("UNSUPPORTED_IMAGE", "Please choose a PNG or JPEG image.", "edit_error", 400)
        try:
            data = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise AppError("INVALID_IMAGE", "Please choose a valid PNG or JPEG image.", "edit_error", 400) from exc
        if not data or len(data) > 5 * 1024 * 1024:
            raise AppError("IMAGE_TOO_LARGE", "Please choose an image smaller than 5 MB.", "edit_error", 400)
        try:
            from PIL import Image

            with Image.open(BytesIO(data)) as image:
                image.verify()
        except Exception as exc:
            raise AppError("INVALID_IMAGE", "Please choose a valid PNG or JPEG image.", "edit_error", 400) from exc
        return {"data": data, "mime_type": "image/jpeg" if mime_type == "image/jpg" else mime_type, "extension": extensions[mime_type]}

    @staticmethod
    def _replacement_from_span_at(span: Dict[str, Any], x: float, y: float) -> Dict[str, Any]:
        bbox = span["bbox"]
        width = float(bbox[2]) - float(bbox[0])
        height = float(bbox[3]) - float(bbox[1])
        baseline_offset = float(span.get("baseline", bbox[3])) - float(bbox[1])
        x0 = float(x)
        y0 = float(y)
        moved_bbox = [round(x0, 3), round(y0, 3), round(x0 + width, 3), round(y0 + height, 3)]
        return {
            "text": span.get("text", ""),
            "font": span["font"].get("normalized_name", "Unknown fallback"),
            "font_size": span["font"].get("size", 12),
            "color": span.get("color", "#000000"),
            "alignment": "left",
            "x": x0,
            "y": y0,
            "bbox": moved_bbox,
            "baseline": round(y0 + baseline_offset, 3),
        }

    @staticmethod
    def _move_replacement(operation_payload: Dict[str, Any], x: float | None, y: float | None) -> None:
        replacement = operation_payload["replacement"]
        bbox = replacement.get("bbox") or operation_payload["target"]["bbox"]
        old_x = float(bbox[0])
        old_y = float(bbox[1])
        new_x = float(x) if x is not None else float(replacement.get("x", old_x))
        new_y = float(y) if y is not None else float(replacement.get("y", old_y))
        width = float(bbox[2]) - float(bbox[0])
        height = float(bbox[3]) - float(bbox[1])
        baseline = replacement.get("baseline", operation_payload["target"].get("baseline", bbox[3]))
        baseline_offset = float(baseline) - old_y
        replacement["x"] = new_x
        replacement["y"] = new_y
        replacement["bbox"] = [round(new_x, 3), round(new_y, 3), round(new_x + width, 3), round(new_y + height, 3)]
        replacement["baseline"] = round(new_y + baseline_offset, 3)

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    def _document_for_user(self, document_id: str, user: User):
        document = self.documents.get_for_user(document_id, user.id)
        if not document:
            raise NotFoundError("The requested document could not be found.")
        return document

    def _page_for_user(self, document_id: str, page_number: int, user: User):
        self._document_for_user(document_id, user)
        page = self.pages.get_by_number(document_id, page_number)
        if not page:
            raise NotFoundError("The requested page could not be found.")
        return page

    def _audit(self, user: User, document_id: str, action: str, metadata: Dict) -> None:
        self.audit_logs.add(
            AuditLog(
                id=str(uuid4()),
                user_id=user.id,
                document_id=document_id,
                action=action,
                metadata_json=metadata,
            )
        )
