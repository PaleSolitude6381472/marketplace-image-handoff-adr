import base64
import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional
from urllib import request, error as urlerror


BASE_URL = "https://api.infrai.cc"


@dataclass
class InfraiError(Exception):
    code: str
    detail: Dict[str, Any]
    status_code: int

    def __str__(self) -> str:
        message = self.detail.get("message") or self.detail.get("hint") or self.code
        return f"{self.code}: {message}"


class InfraiClient:
    def __init__(self, api_key: Optional[str] = None, base_url: str = BASE_URL) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")
        self.storage = _StorageNamespace(self)

    def _call(self, method: str, path: str, body: Optional[Dict[str, Any]] = None, raw_body: Optional[bytes] = None, content_type: Optional[str] = None) -> Any:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = None
        if body is not None:
            payload = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif raw_body is not None:
            payload = raw_body
            headers["Content-Type"] = content_type or "application/octet-stream"

        attempts = 0
        while True:
            req = request.Request(
                url=f"{self.base_url}{path}",
                data=payload,
                headers=headers,
                method=method,
            )
            try:
                with request.urlopen(req) as response:
                    status = response.status
                    response_headers = response.headers
                    response_body = response.read()
                    env = json.loads(response_body.decode("utf-8"))
            except urlerror.HTTPError as exc:
                status = exc.code
                response_headers = exc.headers
                response_body = exc.read()
                env = json.loads(response_body.decode("utf-8"))
            except urlerror.URLError:
                raise

            if not env.get("ok"):
                if status == 429 and attempts < 3:
                    retry_after = 0.5
                    if response_headers is not None and response_headers.get("Retry-After"):
                        retry_after = float(response_headers["Retry-After"])
                    else:
                        retry_after = 0.5 * (2 ** attempts)
                    time.sleep(retry_after)
                    attempts += 1
                    continue
                raise InfraiError(env["error"]["code"], env["error"], status)
            return env.get("data")


class _StorageBucketNamespace:
    def __init__(self, client: InfraiClient) -> None:
        self.client = client

    def create(self, body: Dict[str, Any]) -> Any:
        return self.client._call("POST", "/v1/storage/bucket/create", body=body)


class _StorageObjectNamespace:
    def __init__(self, client: InfraiClient) -> None:
        self.client = client

    def put(self, bucket: str, key: str, data: bytes, content_type: str) -> Any:
        return self.client._call(
            "PUT",
            f"/v1/storage/object/put/{bucket}/{key}",
            body={
                "data_base64": base64.b64encode(data).decode("ascii"),
                "content_type": content_type,
            },
        )

    def list(self, bucket: str) -> Any:
        return self.client._call("GET", f"/v1/storage/object/list/{bucket}")


class _StorageNamespace:
    def __init__(self, client: InfraiClient) -> None:
        self.bucket = _StorageBucketNamespace(client)
        self.object = _StorageObjectNamespace(client)
