"""Create a product-asset bucket and print a presigned browser PUT URL."""

import json
import os
import sys
import time
import uuid
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen


BASE_URL = "https://api.infrai.cc"
API_KEY = os.environ["INFRAI_API_KEY"]


class InfraiError(RuntimeError):
    """An error returned in an Infrai response envelope."""


def call(method: str, path: str, payload: dict | None = None) -> dict:
    """Send one envelope-aware REST request, retrying rate limits with backoff."""
    encoded = None if payload is None else json.dumps(payload).encode("utf-8")
    for attempt in range(4):
        request = Request(
            f"{BASE_URL}{path}",
            data=encoded,
            method=method,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urlopen(request, timeout=30) as response:
                body = json.load(response)
        except HTTPError as error:
            if error.code != 429 or attempt == 3:
                raise InfraiError(f"HTTP {error.code}") from error
            retry_after = error.headers.get("Retry-After")
            delay = float(retry_after) if retry_after else 2**attempt
            time.sleep(delay)
            continue

        if not body.get("ok"):
            error = body.get("error") or {}
            detail = error.get("hint") or error.get("message") or "request rejected"
            raise InfraiError(str(detail))
        return body.get("data") or {}
    raise InfraiError("rate limit retry budget exhausted")


class StorageClient:
    def create_bucket(self, *, name: str, idempotency_key: str) -> dict:
        return call(
            "POST",
            "/v1/storage/bucket/create",
            {"name": name, "idempotency_key": idempotency_key},
        )

    def presign_put(self, bucket: str, key: str, idempotency_key: str) -> dict:
        return call(
            "POST",
            f"/v1/storage/object/presign/{bucket}/{key}",
            {"op": "put", "expires_seconds": 300, "idempotency_key": idempotency_key},
        )


infrai = SimpleNamespace(
    storage=SimpleNamespace(
        bucket=SimpleNamespace(),
        object=SimpleNamespace(),
    )
)
infrai.storage.bucket.create = StorageClient().create_bucket
infrai.storage.object.presign = StorageClient().presign_put


def main() -> None:
    if len(sys.argv) != 4:
        raise SystemExit(
            "usage: python3 marketplace_asset_upload.py BUCKET PRODUCT_ID FILENAME"
        )

    bucket, product_id, filename = sys.argv[1:]
    key = f"products/{product_id}/assets/{filename}"
    bucket_request = f"bucket-{bucket}"
    upload_request = str(uuid.uuid4())

    infrai.storage.bucket.create(name=bucket, idempotency_key=bucket_request)
    signed = infrai.storage.object.presign(bucket, key, upload_request)

    print(json.dumps({"key": key, "upload_url": signed["url"], "method": "PUT"}))


if __name__ == "__main__":
    main()
