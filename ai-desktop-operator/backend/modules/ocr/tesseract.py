from typing import Optional

try:
    import pytesseract
    from PIL import ImageGrab
except Exception:  # pragma: no cover
    pytesseract = None
    ImageGrab = None

from config import TESSERACT_PATH


def grab_text_from_screen(region: Optional[tuple[int, int, int, int]] = None) -> str:
    if pytesseract is None or ImageGrab is None:
        return ""
    if TESSERACT_PATH:
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
    img = ImageGrab.grab(bbox=region)
    return pytesseract.image_to_string(img)
