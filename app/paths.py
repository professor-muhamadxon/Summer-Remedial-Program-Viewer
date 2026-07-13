"""PyInstaller bilan ishlaydigan yoʻl aniqlash yordamchisi."""
import os
import sys


def is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def resource_path(*parts: str) -> str:
    """Faqat oʻqish uchun resurslar (templates, static, fonts)."""
    if is_frozen():
        base = sys._MEIPASS  # type: ignore[attr-defined]
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, *parts)


def app_dir() -> str:
    """.exe (yoki skript) joylashgan papka — yoziladigan maʼlumotlar shu yerda."""
    if is_frozen():
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data_path(filename: str) -> str:
    return os.path.join(app_dir(), filename)
