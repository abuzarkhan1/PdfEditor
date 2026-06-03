from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app.api.dependencies import get_current_user, get_editor_service
from app.models.user import User
from app.schemas.editor_schema import (
    AddTextRequest,
    AddImageRequest,
    AddSignatureRequest,
    DeleteTextRequest,
    HighlightTextRequest,
    HitTestRequest,
    HitTestResponse,
    MoveTextRequest,
    OperationListRead,
    OperationRead,
    RedactTextRequest,
    ReplaceTextRequest,
    UndoRedoRequest,
    UpdateOperationRequest,
    UpdateStyleRequest,
)
from app.services.editor_service import EditorService

router = APIRouter(prefix="/editor", tags=["editor"])


def _payload(model):
    if hasattr(model, "model_dump"):
        return model.model_dump()
    return model.dict()


@router.post("/hit-test", response_model=HitTestResponse)
def hit_test(
    payload: HitTestRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.hit_test(_payload(payload), current_user)


@router.post("/replace-text", response_model=OperationRead)
def replace_text(
    payload: ReplaceTextRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.replace_text(_payload(payload), current_user)


@router.post("/add-text", response_model=OperationRead)
def add_text(
    payload: AddTextRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.add_text(_payload(payload), current_user)


@router.post("/add-image", response_model=OperationRead)
def add_image(
    payload: AddImageRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.add_image(_payload(payload), current_user)


@router.post("/add-signature", response_model=OperationRead)
def add_signature(
    payload: AddSignatureRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.add_signature(_payload(payload), current_user)


@router.get("/assets/{document_id}/{asset_name}")
def get_editor_asset(
    document_id: str,
    asset_name: str,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return FileResponse(service.get_asset_path(document_id, asset_name, current_user))


@router.post("/delete-text", response_model=OperationRead)
def delete_text(
    payload: DeleteTextRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.delete_text(_payload(payload), current_user)


@router.post("/move-text", response_model=OperationRead)
def move_text(
    payload: MoveTextRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.move_text(_payload(payload), current_user)


@router.post("/update-style", response_model=OperationRead)
def update_style(
    payload: UpdateStyleRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.update_style(_payload(payload), current_user)


@router.post("/highlight", response_model=OperationRead)
def highlight_text(
    payload: HighlightTextRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.highlight_text(_payload(payload), current_user)


@router.post("/redact", response_model=OperationRead)
def redact_text(
    payload: RedactTextRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.redact_text(_payload(payload), current_user)


@router.post("/operations", response_model=OperationRead)
def create_operation(
    payload: ReplaceTextRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.replace_text(_payload(payload), current_user)


@router.get("/operations/{document_id}", response_model=OperationListRead)
def list_operations(
    document_id: str,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return {"operations": service.list_operations(document_id, current_user)}


@router.put("/operations/{operation_id}", response_model=OperationRead)
def update_operation(
    operation_id: str,
    payload: UpdateOperationRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.update_operation(operation_id, _payload(payload), current_user)


@router.delete("/operations/{operation_id}", response_model=OperationRead)
def delete_operation(
    operation_id: str,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.delete_operation(operation_id, current_user)


@router.post("/undo", response_model=OperationRead)
def undo(
    payload: UndoRedoRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.undo(payload.document_id, current_user)


@router.post("/redo", response_model=OperationRead)
def redo(
    payload: UndoRedoRequest,
    service: EditorService = Depends(get_editor_service),
    current_user: User = Depends(get_current_user),
):
    return service.redo(payload.document_id, current_user)
