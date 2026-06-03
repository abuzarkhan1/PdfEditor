from __future__ import annotations

import json
import mimetypes
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.exceptions import NotFoundError


class LocalStorage:
    """Filesystem-backed storage with S3-like document key boundaries."""

    backend = "local"

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.documents_root = self.root / "documents"
        self.converter_root = self.root / "converter"
        self.documents_root.mkdir(parents=True, exist_ok=True)
        self.converter_root.mkdir(parents=True, exist_ok=True)

    def document_dir(self, document_id: str) -> Path:
        return self.documents_root / document_id

    def ensure_document_dir(self, document_id: str) -> Path:
        document_dir = self.document_dir(document_id)
        for child in ("original", "pages", "thumbnails", "exports", "assets"):
            (document_dir / child).mkdir(parents=True, exist_ok=True)
        return document_dir

    def save_original(self, document_id: str, data: bytes) -> Path:
        path = self.ensure_document_dir(document_id) / "original" / "original.pdf"
        path.write_bytes(data)
        return path

    def original_path(self, document_id: str) -> Path:
        path = self.document_dir(document_id) / "original" / "original.pdf"
        if not path.exists():
            raise NotFoundError("The original PDF could not be found.")
        return path

    def render_path(self, document_id: str, page_number: int) -> Path:
        return self.ensure_document_dir(document_id) / "pages" / f"page-{page_number}.png"

    def thumbnail_path(self, document_id: str, page_number: int) -> Path:
        return self.ensure_document_dir(document_id) / "thumbnails" / f"page-{page_number}.png"

    def export_path(self, document_id: str, job_id: str) -> Path:
        return self.ensure_document_dir(document_id) / "exports" / f"export-{job_id}.pdf"

    def asset_path(self, document_id: str, asset_key: str) -> Path:
        safe_key = self._safe_asset_key(asset_key)
        path = self.ensure_document_dir(document_id) / safe_key
        if not path.exists():
            raise NotFoundError("The image asset could not be found.")
        return path

    def save_asset(self, document_id: str, asset_name: str, data: bytes) -> Path:
        safe_name = Path(asset_name).name
        path = self.ensure_document_dir(document_id) / "assets" / safe_name
        path.write_bytes(data)
        return path

    def metadata_path(self, document_id: str) -> Path:
        return self.ensure_document_dir(document_id) / "metadata.json"

    def operations_path(self, document_id: str) -> Path:
        return self.ensure_document_dir(document_id) / "operations.json"

    def export_jobs_path(self, document_id: str) -> Path:
        return self.ensure_document_dir(document_id) / "export_jobs.json"

    def page_structure_path(self, document_id: str, page_number: int) -> Path:
        return self.ensure_document_dir(document_id) / "pages" / f"page-{page_number}.json"

    @staticmethod
    def _safe_asset_key(asset_key: str) -> Path:
        path = Path(asset_key)
        if path.is_absolute() or ".." in path.parts or not path.parts or path.parts[0] != "assets":
            raise NotFoundError("The image asset could not be found.")
        return path

    def write_json(self, path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")

    def read_json(self, path: Path, default: Optional[Any] = None) -> Any:
        if not path.exists():
            if default is not None:
                return default
            raise NotFoundError()
        return json.loads(path.read_text(encoding="utf-8"))

    def save_metadata(self, document_id: str, metadata: Dict[str, Any]) -> None:
        self.write_json(self.metadata_path(document_id), metadata)

    def load_metadata(self, document_id: str) -> Dict[str, Any]:
        return self.read_json(self.metadata_path(document_id))

    def list_metadata(self) -> List[Dict[str, Any]]:
        documents: List[Dict[str, Any]] = []
        for metadata_path in sorted(self.documents_root.glob("*/metadata.json")):
            try:
                documents.append(self.read_json(metadata_path))
            except json.JSONDecodeError:
                continue
        return sorted(documents, key=lambda item: item.get("created_at", ""), reverse=True)

    def save_page_structure(self, document_id: str, page_number: int, structure: Dict[str, Any]) -> None:
        self.write_json(self.page_structure_path(document_id, page_number), structure)

    def load_page_structure(self, document_id: str, page_number: int) -> Dict[str, Any]:
        return self.read_json(self.page_structure_path(document_id, page_number))

    def sync_generated_document_assets(self, document_id: str) -> None:
        return None

    def sync_export(self, document_id: str, job_id: str) -> None:
        return None

    def delete_document(self, document_id: str) -> None:
        document_dir = self.document_dir(document_id)
        if not document_dir.exists():
            raise NotFoundError()
        shutil.rmtree(document_dir)

    def converter_upload_dir(self, upload_id: str) -> Path:
        return self.converter_root / "uploads" / upload_id

    def converter_job_dir(self, job_id: str) -> Path:
        return self.converter_root / "jobs" / job_id

    def save_converter_upload(self, upload_id: str, safe_name: str, data: bytes) -> Path:
        path = self.converter_upload_dir(upload_id) / Path(safe_name).name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def converter_output_path(self, job_id: str, file_name: str) -> Path:
        path = self.converter_job_dir(job_id) / "outputs" / Path(file_name).name
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def sync_converter_file(self, path: Path, content_type: Optional[str] = None) -> None:
        return None

    def storage_key(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def path_for_key(self, key: str) -> Path:
        path = (self.root / key).resolve()
        root = self.root.resolve()
        if root != path and root not in path.parents:
            raise NotFoundError("The requested file could not be found.")
        if not path.exists():
            raise NotFoundError("The requested file could not be found.")
        return path

    def delete_converter_upload(self, upload_id: str) -> None:
        upload_dir = self.converter_upload_dir(upload_id)
        if upload_dir.exists():
            shutil.rmtree(upload_dir)

    def delete_converter_job(self, job_id: str) -> None:
        job_dir = self.converter_job_dir(job_id)
        if job_dir.exists():
            shutil.rmtree(job_dir)

    def health(self) -> Dict[str, str]:
        self.documents_root.mkdir(parents=True, exist_ok=True)
        self.converter_root.mkdir(parents=True, exist_ok=True)
        return {"status": "ok", "backend": self.backend, "root": str(self.root)}


class S3CompatibleStorage(LocalStorage):
    """S3/MinIO-backed object storage with local path caching for PDF engines."""

    backend = "s3"

    def __init__(
        self,
        root: Path,
        endpoint: str,
        bucket: str,
        access_key: str,
        secret_key: str,
        region: str = "us-east-1",
        client: Optional[Any] = None,
    ) -> None:
        super().__init__(root)
        self.endpoint = endpoint
        self.bucket = bucket
        self.access_key = access_key
        self.secret_key = secret_key
        self.region = region
        self._client = client
        self._bucket_ready = False

    def save_original(self, document_id: str, data: bytes) -> Path:
        path = super().save_original(document_id, data)
        self._put_file(path, "application/pdf")
        return path

    def original_path(self, document_id: str) -> Path:
        path = self.document_dir(document_id) / "original" / "original.pdf"
        if not path.exists() and not self._download_if_available(self._key_for_path(path), path):
            raise NotFoundError("The original PDF could not be found.")
        return path

    def render_path(self, document_id: str, page_number: int) -> Path:
        return self._cached(super().render_path(document_id, page_number))

    def thumbnail_path(self, document_id: str, page_number: int) -> Path:
        return self._cached(super().thumbnail_path(document_id, page_number))

    def export_path(self, document_id: str, job_id: str) -> Path:
        return self._cached(super().export_path(document_id, job_id))

    def asset_path(self, document_id: str, asset_key: str) -> Path:
        path = self._cached(super().ensure_document_dir(document_id) / self._safe_asset_key(asset_key))
        if not path.exists():
            raise NotFoundError("The image asset could not be found.")
        return path

    def save_asset(self, document_id: str, asset_name: str, data: bytes) -> Path:
        path = super().save_asset(document_id, asset_name, data)
        self._put_file(path)
        return path

    def page_structure_path(self, document_id: str, page_number: int) -> Path:
        return self._cached(super().page_structure_path(document_id, page_number))

    def metadata_path(self, document_id: str) -> Path:
        return self._cached(super().metadata_path(document_id))

    def write_json(self, path: Path, data: Any) -> None:
        super().write_json(path, data)
        self._put_file(path, "application/json")

    def sync_generated_document_assets(self, document_id: str) -> None:
        document_dir = self.document_dir(document_id)
        for path in [*document_dir.glob("pages/*.png"), *document_dir.glob("thumbnails/*.png")]:
            self._put_file(path)

    def sync_export(self, document_id: str, job_id: str) -> None:
        self._put_file(super().export_path(document_id, job_id), "application/pdf")

    def delete_document(self, document_id: str) -> None:
        self._delete_prefix(f"documents/{document_id}/")
        document_dir = self.document_dir(document_id)
        if document_dir.exists():
            shutil.rmtree(document_dir)

    def save_converter_upload(self, upload_id: str, safe_name: str, data: bytes) -> Path:
        path = super().save_converter_upload(upload_id, safe_name, data)
        self._put_file(path)
        return path

    def converter_output_path(self, job_id: str, file_name: str) -> Path:
        return self._cached(super().converter_output_path(job_id, file_name))

    def sync_converter_file(self, path: Path, content_type: Optional[str] = None) -> None:
        self._put_file(path, content_type)

    def path_for_key(self, key: str) -> Path:
        path = (self.root / key).resolve()
        root = self.root.resolve()
        if root != path and root not in path.parents:
            raise NotFoundError("The requested file could not be found.")
        path = self._cached(path)
        if not path.exists():
            raise NotFoundError("The requested file could not be found.")
        return path

    def delete_converter_upload(self, upload_id: str) -> None:
        self._delete_prefix(f"converter/uploads/{upload_id}/")
        super().delete_converter_upload(upload_id)

    def delete_converter_job(self, job_id: str) -> None:
        self._delete_prefix(f"converter/jobs/{job_id}/")
        super().delete_converter_job(job_id)

    def health(self) -> Dict[str, str]:
        self._ensure_bucket()
        return {
            "status": "ok",
            "backend": self.backend,
            "bucket": self.bucket,
            "endpoint": self._endpoint_url(),
            "root": str(self.root),
        }

    def _client_instance(self):
        if self._client is None:
            import boto3

            self._client = boto3.client(
                "s3",
                endpoint_url=self._endpoint_url(),
                aws_access_key_id=self.access_key,
                aws_secret_access_key=self.secret_key,
                region_name=self.region,
            )
        return self._client

    def _endpoint_url(self) -> str:
        if self.endpoint.startswith(("http://", "https://")):
            return self.endpoint
        return f"http://{self.endpoint}"

    def _ensure_bucket(self) -> None:
        if self._bucket_ready:
            return
        client = self._client_instance()
        try:
            client.head_bucket(Bucket=self.bucket)
        except Exception as exc:
            if not self._is_missing_error(exc):
                raise
            create_args: Dict[str, Any] = {"Bucket": self.bucket}
            if self.region and self.region != "us-east-1":
                create_args["CreateBucketConfiguration"] = {"LocationConstraint": self.region}
            client.create_bucket(**create_args)
        self._bucket_ready = True

    def _cached(self, path: Path) -> Path:
        if not path.exists():
            self._download_if_available(self._key_for_path(path), path)
        return path

    def _put_file(self, path: Path, content_type: Optional[str] = None) -> None:
        if not path.exists():
            return
        self._ensure_bucket()
        extra_args = {"ContentType": content_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream"}
        self._client_instance().upload_file(str(path), self.bucket, self._key_for_path(path), ExtraArgs=extra_args)

    def _download_if_available(self, key: str, path: Path) -> bool:
        self._ensure_bucket()
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._client_instance().download_file(self.bucket, key, str(path))
        except Exception as exc:
            if self._is_missing_error(exc):
                return False
            raise
        return True

    def _delete_prefix(self, prefix: str) -> None:
        self._ensure_bucket()
        client = self._client_instance()
        token: Optional[str] = None
        while True:
            kwargs: Dict[str, Any] = {"Bucket": self.bucket, "Prefix": prefix}
            if token:
                kwargs["ContinuationToken"] = token
            response = client.list_objects_v2(**kwargs)
            objects = [{"Key": item["Key"]} for item in response.get("Contents", [])]
            if objects:
                client.delete_objects(Bucket=self.bucket, Delete={"Objects": objects})
            if not response.get("IsTruncated"):
                break
            token = response.get("NextContinuationToken")

    def _key_for_path(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    @staticmethod
    def _is_missing_error(exc: Exception) -> bool:
        response = getattr(exc, "response", {})
        code = str(response.get("Error", {}).get("Code", ""))
        return code in {"NoSuchBucket", "NoSuchKey", "404", "NotFound"}


def create_storage(settings: Any) -> LocalStorage:
    if settings.storage_backend in {"s3", "minio"}:
        storage = S3CompatibleStorage(
            root=settings.storage_dir,
            endpoint=settings.minio_endpoint,
            bucket=settings.object_storage_bucket,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            region=settings.object_storage_region,
        )
        if settings.storage_backend == "minio":
            storage.backend = "minio"
        return storage
    return LocalStorage(settings.storage_dir)
