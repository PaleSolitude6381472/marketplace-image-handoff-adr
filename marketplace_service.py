import os
from fastapi import FastAPI, File, Form, UploadFile

from infrai_client import InfraiClient
from marketplace_models import ListingAssetState, SellerAssetUpload
from media_storage import MarketplaceStorage
from seller_asset_pipeline import build_listing_asset_state


app = FastAPI(title="Marketplace image handoff")
_bucket_name = os.environ.get("MARKETPLACE_BUCKET", "creator-market-assets")
_storage = MarketplaceStorage(bucket=_bucket_name, infrai=InfraiClient())
_storage.ensure_bucket()


@app.post("/seller-assets", response_model=ListingAssetState)
async def seller_assets(
    seller_id: str = Form(...),
    listing_id: str = Form(...),
    filename: str = Form(...),
    content_type: str = Form(...),
    image: UploadFile = File(...),
) -> ListingAssetState:
    upload = SellerAssetUpload(
        seller_id=seller_id,
        listing_id=listing_id,
        filename=filename,
        content_type=content_type,
        image_bytes=await image.read(),
    )
    return build_listing_asset_state(upload, _storage)
