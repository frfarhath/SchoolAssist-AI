# backend/app/ingestion/processors/text_cleaner.py
import re
import unicodedata


def clean_text(text: str) -> str:
    """Normalize extracted text without removing paragraph boundaries."""

    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    cleaned_lines = []

    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()

        if line:
            cleaned_lines.append(line)

    return "\n\n".join(cleaned_lines)


def clean_pages(pages: list[str]) -> list[str]:
    """Clean each extracted page independently."""

    return [clean_text(page) for page in pages]
