from pathlib import Path

from app.core.storage import S3CompatibleStorage


class FakeS3Error(Exception):
    def __init__(self, code: str) -> None:
        self.response = {"Error": {"Code": code}}


class FakeS3Client:
    def __init__(self) -> None:
        self.buckets = set()
        self.objects = {}

    def head_bucket(self, Bucket: str) -> None:
        if Bucket not in self.buckets:
            raise FakeS3Error("NoSuchBucket")

    def create_bucket(self, **kwargs) -> None:
        self.buckets.add(kwargs["Bucket"])

    def upload_file(self, filename: str, bucket: str, key: str, ExtraArgs=None) -> None:
        self.objects[(bucket, key)] = {
            "body": Path(filename).read_bytes(),
            "content_type": (ExtraArgs or {}).get("ContentType"),
        }

    def download_file(self, bucket: str, key: str, filename: str) -> None:
        try:
            item = self.objects[(bucket, key)]
        except KeyError as exc:
            raise FakeS3Error("NoSuchKey") from exc
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        Path(filename).write_bytes(item["body"])

    def list_objects_v2(self, Bucket: str, Prefix: str, **_kwargs):
        contents = [
            {"Key": key}
            for bucket, key in sorted(self.objects)
            if bucket == Bucket and key.startswith(Prefix)
        ]
        return {"Contents": contents, "IsTruncated": False}

    def delete_objects(self, Bucket: str, Delete):
        for item in Delete["Objects"]:
            self.objects.pop((Bucket, item["Key"]), None)


def test_s3_storage_mirrors_and_caches_document_assets(tmp_path):
    client = FakeS3Client()
    storage = S3CompatibleStorage(
        root=tmp_path / "cache",
        endpoint="minio:9000",
        bucket="exactpdf",
        access_key="access",
        secret_key="secret",
        client=client,
    )

    document_id = "doc-1"
    storage.save_original(document_id, b"%PDF-1.7")
    assert client.objects[("exactpdf", "documents/doc-1/original/original.pdf")]["content_type"] == "application/pdf"

    storage.save_page_structure(document_id, 1, {"page_number": 1})
    render_path = storage.render_path(document_id, 1)
    render_path.write_bytes(b"png-bytes")
    storage.sync_generated_document_assets(document_id)
    assert client.objects[("exactpdf", "documents/doc-1/pages/page-1.png")]["body"] == b"png-bytes"

    render_path.unlink()
    assert storage.render_path(document_id, 1).read_bytes() == b"png-bytes"

    export_path = storage.export_path(document_id, "job-1")
    export_path.write_bytes(b"%PDF-export")
    storage.sync_export(document_id, "job-1")
    assert client.objects[("exactpdf", "documents/doc-1/exports/export-job-1.pdf")]["content_type"] == "application/pdf"

    storage.delete_document(document_id)
    assert not storage.document_dir(document_id).exists()
    assert not client.objects
