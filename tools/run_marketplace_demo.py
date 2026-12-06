import io
import json
import os
from PIL import Image

from infrai_client import InfraiClient
from marketplace_models import SellerAssetUpload
from media_storage import MarketplaceStorage
from seller_asset_pipeline import build_listing_asset_state


def make_demo_image() -> bytes:
    image = Image.new("RGB", (1800, 1200), color=(220, 90, 120))
    output = io.BytesIO()
    image.save(output, format="JPEG", quality=90)
    return output.getvalue()


def main() -> None:
    bucket = os.environ.get("MARKETPLACE_BUCKET", "creator-market-assets")
    storage = MarketplaceStorage(bucket=bucket, infrai=InfraiClient())
    storage.ensure_bucket()

    upload = SellerAssetUpload(
        seller_id="seller-17",
        listing_id="listing-summer-cover",
        filename="cover.jpg",
        content_type="image/jpeg",
        image_bytes=make_demo_image(),
    )
    state = build_listing_asset_state(upload, storage)
    print(json.dumps(state.model_dump(), indent=2))
    print(json.dumps({"stored_keys": storage.list_keys()}, indent=2))


if __name__ == "__main__":
    main()
