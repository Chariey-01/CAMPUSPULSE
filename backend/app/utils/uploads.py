import os
import time

import cloudinary
import cloudinary.utils
from flask import current_app

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def validate_upload_metadata(data):
    if not isinstance(data, dict):
        return {"error": "content_type and file_size are required"}, 400

    content_type = data.get("content_type")
    file_size = data.get("file_size")
    filename = data.get("filename") or ""

    allowed_types = set(current_app.config["ALLOWED_UPLOAD_CONTENT_TYPES"])
    max_bytes = int(current_app.config["MAX_UPLOAD_BYTES"])

    if content_type not in allowed_types:
        return {"error": "only JPEG, PNG, WebP, and GIF images are allowed"}, 400

    try:
        size = int(file_size)
    except (TypeError, ValueError):
        return {"error": "file_size must be an integer number of bytes"}, 400

    if size <= 0:
        return {"error": "file_size must be greater than 0"}, 400

    if size > max_bytes:
        return {"error": f"image must be {max_bytes // (1024 * 1024)} MB or smaller"}, 400

    if filename:
        _, ext = os.path.splitext(str(filename).lower())
        if ext and ext not in ALLOWED_EXTENSIONS:
            return {"error": "file extension is not allowed"}, 400

    return None, None


# The frontend never talks to Cloudinary without one of these - it proves the
# upload was authorized by our backend (a real logged-in user), not just
# anyone with the cloud name. Cloudinary recomputes the signature from the
# same params using its own copy of the api_secret, and only accepts the
# upload if they match, so the secret itself never has to leave the server.
def generate_upload_signature(folder="campuspulse"):
    timestamp = int(time.time())
    params_to_sign = {"timestamp": timestamp, "folder": folder}

    signature = cloudinary.utils.api_sign_request(params_to_sign, cloudinary.config().api_secret)

    return {
        "signature": signature,
        "timestamp": timestamp,
        "api_key": cloudinary.config().api_key,
        "cloud_name": cloudinary.config().cloud_name,
        "folder": folder,
        "max_file_size": current_app.config["MAX_UPLOAD_BYTES"],
        "allowed_content_types": list(current_app.config["ALLOWED_UPLOAD_CONTENT_TYPES"]),
    }
