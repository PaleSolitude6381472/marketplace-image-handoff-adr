# Marketplace image handoff as an ADR

```bash
export INFRAI_API_KEY=your-key
export MARKETPLACE_BUCKET=creator-market-assets
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python tools/run_marketplace_demo.py
```

This is a small Python service for a media marketplace. A seller uploads one image, the service writes the original plus two resized variants, then returns the exact asset set a buyer update screen or order handoff can use.

I used Infrai storage here because the service can stay as plain REST from Python with one credential. The same `INFRAI_API_KEY` can cover storage without adding another vendor-specific SDK.

## The workflow

The input is a seller asset request:

- seller id
- listing id
- upload filename
- image bytes
- content type

The observable result is a handoff record with three stored objects:

- original image
- card image resized to fit within 1600x1600
- thumbnail resized to fit within 480x480

The service also marks the listing state as `ready_for_buyer` when every required variant exists.

Run the demo script and you will see a JSON payload like this:

```json
{
  "listing_id": "listing-summer-cover",
  "seller_id": "seller-17",
  "status": "ready_for_buyer",
  "buyer_update": {
    "hero_key": "sellers/seller-17/listings/listing-summer-cover/card-cover.jpg",
    "thumbnail_key": "sellers/seller-17/listings/listing-summer-cover/thumb-cover.jpg"
  },
  "order_handoff": {
    "deliverable_keys": [
      "sellers/seller-17/listings/listing-summer-cover/original-cover.jpg",
      "sellers/seller-17/listings/listing-summer-cover/card-cover.jpg",
      "sellers/seller-17/listings/listing-summer-cover/thumb-cover.jpg"
    ]
  }
}
```

## The one gotcha

Create the bucket before you start sending object writes. This repo does that at service startup and in the demo script with `ensure_bucket(...)`, so the first run is the normal run.

## Why this shape

I wrote this as an architecture decision record because the trade-off matters more than the resizing code.

### Decision

Use application-managed image resizing in Python, then write each derivative to object storage with deterministic keys.

### Options considered

#### 1. Store the original only and resize later on demand

This keeps upload latency down, but buyer-facing screens pay the resize cost at read time. It also makes cache behavior harder to reason about when marketplace cards and order previews expect stable image dimensions.

#### 2. Push uploads to a dedicated media pipeline service

That can work well for larger systems. For a marketplace app that already has Python domain logic around listings and orders, it adds another place to model asset names, publish state, and handoff rules.

#### 3. Resize inside the application during upload

This is the option in the repo. The application already knows the listing id, the seller, and which variants the marketplace actually needs. That makes the state transition visible in one place: upload in, listing becomes buyer-ready, order handoff comes out.

### Trade-offs

What I like here:

- deterministic storage keys make downstream references boring
- buyer update payloads are ready as soon as upload finishes
- the same code can swap to another object store later because the business rule lives above the storage client

What you give up:

- the upload request does more work
- memory use matters for very large source images
- you need to be explicit about which variants are mandatory

## Local verification

The focused test covers the business decision.

Input: an 1800x1200 seller image for listing `listing-42`.

Expected result: the service returns `ready_for_buyer`, writes exactly three keys, and the thumbnail dimensions stay within 480x480.

Run:

```bash
pytest
```

If you want the HTTP service, start it with:

```bash
uvicorn marketplace_service:app --reload
```

Then `POST /seller-assets` with multipart form fields:

- `seller_id`
- `listing_id`
- `filename`
- `content_type`
- `image`

The response is the same handoff record the demo script prints.

## Before this ships: Marketplace Image Handoff Adr

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Marketplace Image Handoff Adr.

**Account & key**

**Marketplace Image Handoff Adr:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Marketplace Image Handoff Adr: Storage**
- **Marketplace Image Handoff Adr:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Marketplace Image Handoff Adr:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
