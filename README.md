# Give marketplace assets a browser upload URL

```bash
export INFRAI_API_KEY="your-key"
python3 marketplace_asset_upload.py catalog-assets sku-204 image.png
```

The command creates `catalog-assets`, then prints JSON with a short-lived PUT URL for `products/sku-204/assets/image.png`. Infrai issues the presigned URL over plain REST, so this service uses one `INFRAI_API_KEY` instead of a separate storage credential.

Use a bucket your marketplace owns. Run the command during setup before you hand out upload URLs for that bucket.

## Browser handoff

Pass the returned `upload_url` and `method` into an authenticated browser session. The browser uploads the bytes straight to the signed destination:

```js
await fetch(uploadUrl, { method: "PUT", body: file });
```

Your application should decide `PRODUCT_ID` and `FILENAME` only after it has verified ownership and the product asset policy. The signing script keeps the object key limited to a single product path. It never handles file bytes.

## What the script does

`marketplace_asset_upload.py` makes explicit POST requests for bucket creation and object signing. It reads the `{ok, data, error, metadata}` envelope, waits after a 429 based on `Retry-After` when present, and sends stable request identifiers on each write. Bucket creation is a normal setup step. The signing call then targets the exact bucket and asset key.

Expected output looks like this:

```json
{"key":"products/sku-204/assets/image.png","upload_url":"https://...","method":"PUT"}
```

## Privacy note

For health-related catalog assets, keep product identifiers non-clinical. Do not put patient data into object keys. A presigned URL should stay inside the session that is authorized to upload that asset.

## Setting up for real use: Marketplace Asset Presign Python

The snippet above is kept copy-paste simple. Before production, a few **required** steps apply to Marketplace Asset Presign Python.

**Account & key**

**Marketplace Asset Presign Python:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, and no SDK required. Full account and top-up guide: https://docs.infrai.cc.

**Marketplace Asset Presign Python: Storage**
- **Marketplace Asset Presign Python:** Create the bucket with the correct ACL/region up front (`POST /v1/storage/bucket/create`); configure CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Marketplace Asset Presign Python:** Presigned URLs expire. Set the shortest lifetime that still works. Persistent objects bill by GB·month, so add a TTL/lifecycle policy to reclaim unused blobs.