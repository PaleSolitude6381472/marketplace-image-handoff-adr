import io
from PIL import Image

from marketplace_models import SellerAssetUpload
from seller_asset_pipeline import build_listing_asset_state


class MemoryStorage:
    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}

    def put_bytes(self, key: str, data: bytes, content_type: str) -> None:
        self.objects[key] = (data, content_type)


def make_image(width: int, height: int) -> bytes:
    image = Image.new("RGB", (width, height), color=(10, 120, 180))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=90)
    return buffer.getvalue()


def read_size(data: bytes) -> tuple[int, int]:
    image = Image.open(io.BytesIO(data))
    return image.width, image.height


def test_upload_builds_ready_state_and_expected_variants() -> None:
    storage = MemoryStorage()
    upload = SellerAssetUpload(
        seller_id="seller-9",
        listing_id="listing-42",
        filename="poster.jpg",
        content_type="image/jpeg",
        image_bytes=make_image(1800, 1200),
    )

    state = build_listing_asset_state(upload, storage)

    assert state.status == "ready_for_buyer"
    assert state.buyer_update.hero_key == "sellers/seller-9/listings/listing-42/card-poster.jpg"
    assert state.buyer_update.thumbnail_key == "sellers/seller-9/listings/listing-42/thumb-poster.jpg"
    assert state.order_handoff.deliverable_keys == [
        "sellers/seller-9/listings/listing-42/original-poster.jpg",
        "sellers/seller-9/listings/listing-42/card-poster.jpg",
        "sellers/seller-9/listings/listing-42/thumb-poster.jpg",
    ]
    assert sorted(storage.objects.keys()) == sorted(state.order_handoff.deliverable_keys)

    thumb_width, thumb_height = read_size(storage.objects["sellers/seller-9/listings/listing-42/thumb-poster.jpg"][0])
    assert thumb_width <= 480
    assert thumb_height <= 480
