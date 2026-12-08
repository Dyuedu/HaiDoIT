"""Create-only object stores. Retry accepts identical bytes, never overwrites."""

import hashlib
import os
import tempfile
from pathlib import Path


def checksum(data):
    return hashlib.sha256(data).hexdigest()


class LocalStore:
    def __init__(self, root):
        self.root = Path(root).resolve()

    def path(self, key):
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root) or path == self.root:
            raise ValueError("Object path escaped store")
        return path

    def put(self, key, data):
        path = self.path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Link a fully fsynced temporary file into place atomically. A killed writer
        # can leave an unreferenced temp file, never a truncated committed object.
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as fh:
            temporary = Path(fh.name)
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        try:
            try:
                os.link(temporary, path)
            except FileExistsError:
                if path.read_bytes() != data:
                    raise ValueError(f"Immutable object conflict: {key}") from None
        finally:
            temporary.unlink()
        return {
            "key": key,
            "uri": path.as_uri(),
            "generation": checksum(data),
            "checksum": checksum(data),
        }

    def get(self, key, generation=None):
        data = self.path(key).read_bytes()
        if generation is not None and checksum(data) != str(generation):
            raise ValueError(f"Object generation changed: {key}")
        return data

    def list(self, prefix):
        return sorted(
            p.relative_to(self.root).as_posix()
            for p in self.path(prefix).rglob("manifest.json")
        )


class GCSStore:
    def __init__(self, bucket, client=None):
        from google.cloud import storage

        self.bucket = (client or storage.Client()).bucket(bucket)

    def put(self, key, data):
        from google.api_core.exceptions import PreconditionFailed

        blob = self.bucket.blob(key)
        try:
            blob.upload_from_string(data, if_generation_match=0)
        except PreconditionFailed:
            blob.reload()
            if blob.download_as_bytes(if_generation_match=int(blob.generation)) != data:
                raise ValueError(f"Immutable object conflict: {key}") from None
        blob.reload()
        return {
            "key": key,
            "uri": f"gs://{self.bucket.name}/{key}",
            "generation": str(blob.generation),
            "checksum": checksum(data),
        }

    def get(self, key, generation=None):
        blob = self.bucket.blob(key, generation=int(generation) if generation else None)
        return blob.download_as_bytes()

    def list(self, prefix):
        return sorted(
            b.name
            for b in self.bucket.list_blobs(prefix=prefix)
            if b.name.endswith("/manifest.json")
        )
