"""Make the files fit what the model accepts, right before a paid call (nothing is limited at upload).

A scanned PDF or a photo goes to the model as a file part. A huge photo costs tokens by its size in pixels and a big
request is refused, so llm.call passes its files through fit(): small files are sent untouched; a photo bigger than
needed is scaled down; if the files together are still over the budget, the pictures inside them are re-encoded a
step at a time (gentlest first) until they fit. Text layers, page count and page order never change. If nothing
helps it raises FileTooBig with a plain message, so no paid call is made that is sure to fail.
"""
import hashlib
import io
import os

from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter

# One call may carry 12 MB of file data unless GEMINI_MAX_SEND_MB in .env says otherwise. Google's request limit was
# 20 MB in total and base64 adds a third; this is unverified against today's limit, so it is a setting.
LADDER = [(2400, 85), (1800, 75), (1400, 65), (1000, 55)]  # (longest side in px, JPEG quality), gentlest first
IMAGE_KEEP = 2 * 1024 * 1024  # a picture at most this big, and at most LADDER[0] px wide, is sent as it is
_done = {}  # (sha1, mime, side, quality) -> bytes: the same big file is sent by several steps, shrink it once


class FileTooBig(RuntimeError):
    pass


def _jpeg(im, side, quality):
    im = ImageOps.exif_transpose(im)  # re-encoding drops the camera's rotation flag, so apply it first
    im.thumbnail((side, side))  # only ever makes it smaller
    flat = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im.convert("RGBA")).convert("RGB")
    out = io.BytesIO()
    flat.save(out, "JPEG", quality=quality, optimize=True)
    return out.getvalue()


def _pdf(data, side, quality):
    """The same PDF with each page picture re-encoded. Text, pages and order are untouched. Any picture that cannot be
    re-encoded (fax-style scans, masks) stays as it is."""
    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(data)))
    for page in writer.pages:
        for img in page.images:
            try:
                im = img.image
                if im.mode in ("RGB", "L"):
                    im.thumbnail((side, side))
                    img.replace(im, quality=quality)  # pypdf saves it through Pillow's PDF writer: RGB and L become JPEG
            except Exception:
                continue
    writer.compress_identical_objects()  # merge repeated objects, drop unused ones (the defaults, in every pypdf version)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def _shrink(data, mime, side, quality):
    """-> (bytes, mime), the smaller of the original and the re-encoded file. Unreadable or other types: unchanged."""
    key = (hashlib.sha1(data).digest(), mime, side, quality)
    if key not in _done:
        new, new_mime = data, mime
        try:
            if mime.startswith("image/"):
                new, new_mime = _jpeg(Image.open(io.BytesIO(data)), side, quality), "image/jpeg"
            elif mime == "application/pdf":
                new = _pdf(data, side, quality)
        except Exception:
            pass
        if len(_done) >= 8:
            _done.pop(next(iter(_done)))
        _done[key] = (new, new_mime) if len(new) < len(data) else (data, mime)
    return _done[key]


def _cap_image(data, mime):
    """A photo larger than a reader needs is scaled down even when the request would fit: it costs tokens by pixels."""
    if not mime.startswith("image/"):
        return data, mime
    try:
        biggest = max(Image.open(io.BytesIO(data)).size)
    except Exception:
        return data, mime
    if len(data) <= IMAGE_KEEP and biggest <= LADDER[0][0]:
        return data, mime
    return _shrink(data, mime, *LADDER[0])


def fit(files, budget=None):
    """[(bytes, mime)] -> [(bytes, mime)] whose total is within budget bytes (default 12 MB). Raises FileTooBig."""
    budget = budget or int(float(os.getenv("GEMINI_MAX_SEND_MB", "12")) * 1024 * 1024)
    files = [_cap_image(d, m) for d, m in files]
    out = files
    for rung in [None, *LADDER]:
        if rung:
            out = [_shrink(d, m, *rung) for d, m in files]
        if sum(len(d) for d, _ in out) <= budget:
            return out
    mb = lambda n: round(n / 2**20)  # noqa: E731
    raise FileTooBig(f"Too big to send even after compressing ({mb(sum(len(d) for d, _ in files))} MB to "
                     f"{mb(sum(len(d) for d, _ in out))} MB, limit {mb(budget)} MB). Split it into parts and upload those.")
