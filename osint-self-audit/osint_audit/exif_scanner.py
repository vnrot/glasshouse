"""
Local EXIF / metadata scanner.

Everything here runs on-device. No file, path, or pixel ever leaves your
machine. Point it at a photo or a directory of photos before you post them
somewhere, and it tells you what's hiding in the metadata -- most commonly
GPS coordinates, device serial-adjacent identifiers, and timestamps.
"""

from __future__ import annotations
import os
from dataclasses import dataclass, field
from typing import Optional

from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".tiff", ".tif", ".heic", ".webp"}


@dataclass
class PhotoFinding:
    path: str
    has_gps: bool = False
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    camera_make: Optional[str] = None
    camera_model: Optional[str] = None
    datetime_original: Optional[str] = None
    other_flags: list = field(default_factory=list)


def _convert_to_degrees(value):
    d, m, s = value
    return d + (m / 60.0) + (s / 3600.0)


def _extract_gps(gps_info: dict):
    try:
        lat = _convert_to_degrees(gps_info["GPSLatitude"])
        if gps_info.get("GPSLatitudeRef") in ("S", "s"):
            lat = -lat
        lon = _convert_to_degrees(gps_info["GPSLongitude"])
        if gps_info.get("GPSLongitudeRef") in ("W", "w"):
            lon = -lon
        return lat, lon
    except (KeyError, TypeError, ZeroDivisionError):
        return None, None


def scan_file(path: str) -> Optional[PhotoFinding]:
    try:
        img = Image.open(path)
        exif_raw = img.getexif()
    except Exception:
        return None

    if not exif_raw:
        return PhotoFinding(path=path)

    finding = PhotoFinding(path=path)
    tags = {TAGS.get(k, k): v for k, v in exif_raw.items()}

    finding.camera_make = tags.get("Make")
    finding.camera_model = tags.get("Model")
    finding.datetime_original = tags.get("DateTimeOriginal") or tags.get("DateTime")

    # GPS lives in its own IFD
    gps_ifd = exif_raw.get_ifd(0x8825) if hasattr(exif_raw, "get_ifd") else None
    if gps_ifd:
        gps_info = {GPSTAGS.get(k, k): v for k, v in gps_ifd.items()}
        lat, lon = _extract_gps(gps_info)
        if lat is not None and lon is not None:
            finding.has_gps = True
            finding.latitude = lat
            finding.longitude = lon

    if tags.get("Software"):
        finding.other_flags.append(f"Software tag present: {tags.get('Software')}")
    if tags.get("OwnerName") or tags.get("CameraOwnerName"):
        finding.other_flags.append("Owner name embedded in metadata")

    return finding


def scan_path(path: str) -> list[PhotoFinding]:
    """Scan a single file or every image in a directory (recursively)."""
    results = []
    if os.path.isfile(path):
        f = scan_file(path)
        if f:
            results.append(f)
        return results

    for root, _dirs, files in os.walk(path):
        for name in files:
            if os.path.splitext(name)[1].lower() in IMAGE_EXTS:
                full = os.path.join(root, name)
                f = scan_file(full)
                if f:
                    results.append(f)
    return results


def summarize(findings: list[PhotoFinding]) -> dict:
    total = len(findings)
    with_gps = sum(1 for f in findings if f.has_gps)
    with_camera_info = sum(1 for f in findings if f.camera_make or f.camera_model)
    return {
        "total_images": total,
        "images_with_gps": with_gps,
        "images_with_camera_info": with_camera_info,
    }
