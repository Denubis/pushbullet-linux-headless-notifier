# File Upload

Upload files to share via Pushbullet.

## Upload Flow

File upload is a two-step process:

1. Request upload authorization → get `upload_url`
2. Upload file to `upload_url` → get `file_url`
3. (Optional) Create file push with `file_url`

## Step 1: Request Upload

```text
POST /v2/upload-request
Content-Type: application/json
```

```json
{
  "file_name": "photo.jpg",
  "file_type": "image/jpeg"
}
```

### Response

```json
{
  "file_name": "photo.jpg",
  "file_type": "image/jpeg",
  "file_url": "https://dl.pushbulletusercontent.com/abc123/photo.jpg",
  "upload_url": "https://upload.pushbullet.com/upload-legacy/xyz789"
}
```

| Field | Description |
| --- | --- |
| `file_url` | Final URL where file will be accessible |
| `upload_url` | URL to upload the file to |

## Step 2: Upload File

Upload to `upload_url` using multipart/form-data:

```text
POST {upload_url}
Content-Type: multipart/form-data

file=<binary data>
```

### Python Implementation

```python
import httpx
from pathlib import Path

async def upload_file(file_path: Path) -> str:
    """Upload a file and return the file_url."""
    file_name = file_path.name

    # Guess MIME type
    import mimetypes
    file_type, _ = mimetypes.guess_type(file_name)
    file_type = file_type or "application/octet-stream"

    # Step 1: Get upload URL
    resp = await api_request(
        "POST",
        "/upload-request",
        json={"file_name": file_name, "file_type": file_type},
    )

    upload_url = resp["upload_url"]
    file_url = resp["file_url"]

    # Step 2: Upload file
    async with httpx.AsyncClient() as client:
        with open(file_path, "rb") as f:
            files = {"file": (file_name, f, file_type)}
            upload_resp = await client.post(upload_url, files=files)
            upload_resp.raise_for_status()

    return file_url
```

## Step 3: Send File Push

After uploading, create a push to share the file:

```text
POST /v2/pushes
Content-Type: application/json
```

```json
{
  "type": "file",
  "file_name": "photo.jpg",
  "file_type": "image/jpeg",
  "file_url": "https://dl.pushbulletusercontent.com/abc123/photo.jpg",
  "body": "Check out this photo!"
}
```

### Complete Upload and Share

```python
async def share_file(
    file_path: Path,
    body: str | None = None,
    device_iden: str | None = None,
) -> dict:
    """Upload a file and send it as a push."""
    file_name = file_path.name

    import mimetypes
    file_type, _ = mimetypes.guess_type(file_name)
    file_type = file_type or "application/octet-stream"

    # Upload
    file_url = await upload_file(file_path)

    # Create push
    payload = {
        "type": "file",
        "file_name": file_name,
        "file_type": file_type,
        "file_url": file_url,
    }
    if body:
        payload["body"] = body
    if device_iden:
        payload["device_iden"] = device_iden

    return await api_request("POST", "/pushes", json=payload)
```

## Receiving Files

File pushes arrive via tickle → REST fetch (see [pushes.md](pushes.md)):

```json
{
  "type": "file",
  "iden": "ujpah72o0sjAoRtnM0jc",
  "file_name": "document.pdf",
  "file_type": "application/pdf",
  "file_url": "https://dl.pushbulletusercontent.com/abc123/document.pdf",
  "image_url": "https://...",
  "image_width": 100,
  "image_height": 100,
  "created": 1441054560.741007,
  "...": "..."
}
```

### Downloading Files

```python
async def download_file(file_url: str, dest_dir: Path) -> Path:
    """Download a file from Pushbullet."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(file_url, follow_redirects=True)
        resp.raise_for_status()

        # Extract filename from URL or Content-Disposition
        file_name = file_url.split("/")[-1]
        dest_path = dest_dir / file_name

        with open(dest_path, "wb") as f:
            f.write(resp.content)

        return dest_path
```

### Handling File Notifications

```python
import subprocess
from pathlib import Path

DOWNLOADS_DIR = Path.home() / "Downloads" / "Pushbullet"

async def handle_file_push(push: dict):
    file_name = push.get("file_name", "file")
    file_url = push.get("file_url")

    # Show notification
    subprocess.run([
        "notify-send",
        "File Received",
        f"{file_name}\nClick to download",
    ])

    # Optionally auto-download
    DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)
    dest = await download_file(file_url, DOWNLOADS_DIR)

    # Open file manager or the file itself
    subprocess.run(["xdg-open", str(dest.parent)])
```

## Upload Limits

From `/v2/users/me`:

```json
{
  "max_upload_size": 26214400
}
```

Default: 25 MB for free accounts.

## Related Documentation

- [pushes.md](pushes.md) - File push format and handling
- [api-overview.md](api-overview.md) - User info including upload limits
