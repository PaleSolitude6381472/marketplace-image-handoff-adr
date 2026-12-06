from typing import List, Literal
from pydantic import BaseModel


class SellerAssetUpload(BaseModel):
    seller_id: str
    listing_id: str
    filename: str
    content_type: str
    image_bytes: bytes


class StoredVariant(BaseModel):
    kind: Literal["original", "card", "thumb"]
    key: str
    width: int
    height: int
    content_type: str


class BuyerUpdate(BaseModel):
    hero_key: str
    thumbnail_key: str


class OrderHandoff(BaseModel):
    deliverable_keys: List[str]


class ListingAssetState(BaseModel):
    listing_id: str
    seller_id: str
    status: Literal["draft", "ready_for_buyer"]
    variants: List[StoredVariant]
    buyer_update: BuyerUpdate
    order_handoff: OrderHandoff
