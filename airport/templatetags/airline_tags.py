from pathlib import Path

from django import template
from django.conf import settings
from django.templatetags.static import static

register = template.Library()

# Расширения локальных логотипов в порядке приоритета
LOCAL_EXTS = ("svg", "png", "jpg", "webp")


@register.simple_tag
def airline_logo_url(code):
    """Возвращает локальный логотип из static/img/airlines/, иначе API Soaring Symbols."""
    clean_code = str(code or "").strip().upper()
    airlines_dir = Path(settings.BASE_DIR) / "airport" / "static" / "img" / "airlines"
    for ext in LOCAL_EXTS:
        filename = f"{clean_code}.{ext}"
        if (airlines_dir / filename).is_file():
            return static(f"img/airlines/{filename}")
    return f"https://soaringsymbols.org/api/airlines/{clean_code}/icon.svg"
