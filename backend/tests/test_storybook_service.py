import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from services.storybook_service import (
    normalize_storybook_payload,
    build_story_content_from_pages,
)


def test_normalize_storybook_payload_enforces_nine_pages_and_short_text():
    raw_payload = {
        "title": "Luna y la nube amiga",
        "coverDescription": "Luna sonríe mirando una nube de algodón en un parque al atardecer.",
        "pages": [
            {
                "pageNumber": i + 1,
                "text": "Luna salta feliz con su nube amiga en el parque mientras canta muy contenta y se ríe sin parar con su mamá.",
                "imageDescription": "Ilustración infantil colorida de Luna y su nube amiga en un parque.",
            }
            for i in range(12)
        ],
    }

    normalized = normalize_storybook_payload(raw_payload)

    assert normalized["title"] == "Luna y la nube amiga"
    assert len(normalized["pages"]) == 9
    assert normalized["pages"][0]["pageNumber"] == 1
    assert normalized["pages"][-1]["pageNumber"] == 9

    # Cada página queda limitada a máximo 30 palabras
    for page in normalized["pages"]:
        assert len(page["text"].split()) <= 30


def test_normalize_storybook_payload_fills_missing_pages_with_safe_defaults():
    raw_payload = {
        "title": "Tom y el pez azul",
        "coverDescription": "Tom junto al río con un pez azul brillante.",
        "pages": [
            {
                "pageNumber": 1,
                "text": "Tom mira el río.",
                "imageDescription": "Tom junto al río en un día soleado.",
            }
        ],
    }

    normalized = normalize_storybook_payload(raw_payload)

    assert len(normalized["pages"]) == 9
    assert normalized["pages"][1]["text"] != ""
    assert "Ilustración infantil" in normalized["pages"][1]["imageDescription"]


def test_build_story_content_from_pages_returns_readable_full_story_text():
    pages = [
        {"pageNumber": 1, "text": "Hola."},
        {"pageNumber": 2, "text": "Adiós."},
    ]

    content = build_story_content_from_pages(pages)

    assert "Página 1" in content
    assert "Hola." in content
    assert "Página 2" in content
    assert "Adiós." in content
