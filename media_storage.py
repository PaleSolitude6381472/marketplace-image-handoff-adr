from infrai_client import InfraiClient


class MarketplaceStorage:
    def __init__(self, bucket: str, infrai: InfraiClient) -> None:
        self.bucket = bucket
        self.infrai = infrai

    def ensure_bucket(self) -> None:
        self.infrai.storage.bucket.create({"name": self.bucket})

    def put_bytes(self, key: str, data: bytes, content_type: str) -> None:
        self.infrai.storage.object.put(self.bucket, key, data, content_type)

    def list_keys(self) -> list[str]:
        data = self.infrai.storage.object.list(self.bucket)
        return [item["key"] for item in data.get("items", [])]
