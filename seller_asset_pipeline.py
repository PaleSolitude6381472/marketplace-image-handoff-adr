import io
from typing import List, Protocol
from PIL import Image

from marketplace_models import BuyerUpdate, ListingAssetState, OrderHandoff, SellerAssetUpload, StoredVariant


class StorageWriter(Protocol):
    def put_bytes(self, key: str, data: bytes, content_type: str) -> None:
        ...


def _fit_variant(source_bytes: bytes, max_size: int, content_type: str) -> tuple[bytes, int, int]:
    image = Image.open(io.BytesIO(source_bytes))
    working = image.copy()
    working.thumbnail((max_size, max_size))
    output = io.BytesIO()
    save_format = "PNG" if content_type == "image/png" else "JPEG"
    save_kwargs = {"format": save_format}
    if save_format == "JPEG":
        save_kwargs["quality"] = 88
    working.save(output, **save_kwargs)
    return output.getvalue(), working.width, working.height


def build_listing_asset_state(upload: SellerAssetUpload, storage: StorageWriter) -> ListingAssetState:
    image = Image.open(io.BytesIO(upload.image_bytes))
    prefix = f"sellers/{upload.seller_id}/listings/{upload.listing_id}"
    original_key = f"{prefix}/original-{upload.filename}"
    card_key = f"{prefix}/card-{upload.filename}"
    thumb_key = f"{prefix}/thumb-{upload.filename}"

    storage.put_bytes(original_key, upload.image_bytes, upload.content_type)

    card_bytes, card_width, card_height = _fit_variant(upload.image_bytes, 1600, upload.content_type)
    storage.put_bytes(card_key, card_bytes, upload.content_type)

    thumb_bytes, thumb_width, thumb_height = _fit_variant(upload.image_bytes, 480, upload.content_type)
    storage.put_bytes(thumb_key, thumb_bytes, upload.content_type)

    variants: List[StoredVariant] = [
        StoredVariant(
            kind="original",
            key=original_key,
            width=image.width,
            height=image.height,
            content_type=upload.content_type,
        ),
        StoredVariant(
            kind="card",
            key=card_key,
            width=card_width,
            height=card_height,
            content_type=upload.content_type,
        ),
        StoredVariant(
            kind="thumb",
            key=thumb_key,
            width=thumb_width,
            height=thumb_height,
            content_type=upload.content_type,
        ),
    ]

    required = {variant.kind for variant in variants}
    status = "ready_for_buyer" if required == {"original", "card", "thumb"} else "draft"

    return ListingAssetState(
        listing_id=upload.listing_id,
        seller_id=upload.seller_id,
        status=status,
        variants=variants,
        buyer_update=BuyerUpdate(hero_key=card_key, thumbnail_key=thumb_key),
        order_handoff=OrderHandoff(deliverable_keys=[original_key, card_key, thumb_key]),
    )
