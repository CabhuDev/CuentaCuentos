"""Utilidades para normalizar y construir cuentos visuales para 2-4 años."""

from __future__ import annotations

from typing import Any, Dict, List

MAX_WORDS_PER_PAGE = 30
STORY_PAGES = 9  # 1 portada + 9 páginas de historia = 10 páginas totales


def _truncate_words(text: str, max_words: int = MAX_WORDS_PER_PAGE) -> str:
    words = (text or "").strip().split()
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words]).strip()


def _safe_page(page_number: int, title: str) -> Dict[str, Any]:
    return {
        "pageNumber": page_number,
        "text": f"{title} continúa con una aventura suave y alegre.",
        "imageDescription": (
            "Ilustración infantil cálida y colorida, con personajes expresivos, "
            "ambiente seguro, luz suave, sin texto en imagen."
        ),
        "goal": "continuidad",
    }


def normalize_storybook_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Normaliza el JSON del libro para formato fijo: 1 portada + 9 páginas.

    Reglas:
    - title y coverDescription siempre presentes
    - exactamente 9 páginas de historia
    - cada texto de página con máximo 30 palabras
    - imageDescription siempre no vacío
    """
    title = (payload.get("title") or "Un cuento mágico").strip()
    cover_description = (payload.get("coverDescription") or "Portada infantil colorida y amable.").strip()

    raw_pages: List[Dict[str, Any]] = payload.get("pages") or []

    normalized_pages: List[Dict[str, Any]] = []
    for idx in range(STORY_PAGES):
        page_number = idx + 1

        if idx < len(raw_pages) and isinstance(raw_pages[idx], dict):
            raw_page = raw_pages[idx]
            text = _truncate_words(str(raw_page.get("text") or raw_page.get("content") or "").strip())
            image_description = str(raw_page.get("imageDescription") or "").strip()
            goal = str(raw_page.get("goal") or "").strip() or "avance"

            if not text:
                text = _safe_page(page_number, title)["text"]
            if not image_description:
                image_description = _safe_page(page_number, title)["imageDescription"]

            normalized_pages.append(
                {
                    "pageNumber": page_number,
                    "text": text,
                    "imageDescription": image_description,
                    "goal": goal,
                }
            )
        else:
            normalized_pages.append(_safe_page(page_number, title))

    return {
        "title": title,
        "coverDescription": cover_description,
        "pages": normalized_pages,
        "bookSpec": {
            "targetAge": "2-4",
            "totalPages": 10,
            "storyPages": STORY_PAGES,
            "maxWordsPerPage": MAX_WORDS_PER_PAGE,
        },
    }


def build_story_content_from_pages(pages: List[Dict[str, Any]]) -> str:
    """Genera un contenido lineal legible para almacenamiento, búsqueda y audio."""
    chunks = []
    for page in pages:
        number = page.get("pageNumber")
        text = (page.get("text") or "").strip()
        chunks.append(f"Página {number}: {text}")
    return "\n\n".join(chunks)


def build_visual_template(storybook: Dict[str, Any], main_character: str) -> Dict[str, Any]:
    """Construye plantilla visual estilo libro para front y generación de imágenes."""
    cover_prompt = (
        f"Children picture book cover, toddler friendly, character {main_character}, "
        f"scene: {storybook['coverDescription']}, warm palette, soft lighting, no text"
    )

    pages = []
    for page in storybook["pages"]:
        pages.append(
            {
                "pageNumber": page["pageNumber"],
                "text": page["text"],
                "imageDescription": page["imageDescription"],
                "imagePrompt": (
                    "Children picture book illustration for toddlers (2-4), "
                    f"character consistency for {main_character}, scene: {page['imageDescription']}, "
                    "soft shapes, high contrast focal elements, no text"
                ),
            }
        )

    return {
        "format": "storybook_v1",
        "target_age": "2-4",
        "cover": {
            "title": storybook["title"],
            "description": storybook["coverDescription"],
            "imagePrompt": cover_prompt,
        },
        "pages": pages,
        "bookSpec": storybook.get("bookSpec", {}),
    }
