# Give marketplace assets a browser upload URL

```bash
export INFRAI_API_KEY="your-key"
python3 marketplace_asset_upload.py catalog-assets sku-204 image.png
```

The command creates `catalog-assets`, then prints JSON with a short-lived PUT URL for `products/sku-204/assets/image.png`. Infrai issues that presigned URL over plain REST. One `INFRAI_API_KEY` covers it; no separate storage credential needed.

Bucket name must belong to your marketplace. Run the command once during setup before serving URLs for that bucket.

## Browser handoff

Pass the returned `upload_url` and `method` to an authenticated browser session only. The browser PUTs bytes straight to the signed destination:

```js
await fetch(uploadUrl, { method: "PUT", body: file });
```

Set `PRODUCT_ID` and `FILENAME` only after your app verifies ownership and the asset policy. The script scopes the object key to a single product path. It never sees the file bytes. Gotcha: a leaked presigned URL lets any holder write to that key until expiry.

## What the script does

`marketplace_asset_upload.py` posts explicitly for bucket creation and object signing. It parses the `{ok, data, error, metadata}` envelope, backs off on 429 per `Retry-After` if given, and stamps stable request IDs on writes. Bucket creation is setup-only; the signing call then pins the exact bucket and asset key.

Expected output:

```json
{"key":"products/sku-204/assets/image.png","upload_url":"https://...","method":"PUT"}
```

## Privacy note

Health catalog assets need non-clinical product IDs. Never put patient data in object keys. A presigned URL is for the authorized session only; forward it narrowly.

## Setting up for real use: Marketplace Asset Presign Python

The snippet is copy-paste simple. Before shipping, required setup for Marketplace Asset Presign Python:

**Account & key**

Get your key from the [Infrai console](https://infrai.cc) (Google/GitHub). One key, one bill, no SDK to install for any of it. Top-up guide: https://docs.infrai.cc.

**Storage**

Create the bucket with correct ACL/region up front (`POST /v1/storage/bucket/create`). Set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`). Presigned URLs expire; set the shortest workable lifetime. Persistent objects bill by GB·month, so add a TTL/lifecycle to reclaim unused blobs.