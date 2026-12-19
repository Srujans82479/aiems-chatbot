import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


@dataclass
class LoadedDocument:
    filename: str
    title: str
    category: str
    source_url: str | None
    text: str


def clean_text(raw: str) -> str:
    """Normalizes whitespace, removes null bytes and noisy repeated line breaks."""
    cleaned = raw.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def _parse_metadata_header(text: str, default_title: str) -> tuple[str, str, str | None, str]:
    """Reads optional TITLE:, CATEGORY:, SOURCE_URL: header lines at the top of TXT files."""
    title = default_title
    category = "General"
    source_url: str | None = None

    lines = text.split("\n")
    body_start = 0
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            body_start = idx + 1
            break
        upper = stripped.upper()
        if upper.startswith("TITLE:"):
            title = stripped.split(":", 1)[1].strip() or title
            body_start = idx + 1
        elif upper.startswith("CATEGORY:"):
            category = stripped.split(":", 1)[1].strip() or category
            body_start = idx + 1
        elif upper.startswith("SOURCE_URL:"):
            val = stripped.split(":", 1)[1].strip()
            source_url = val or None
            body_start = idx + 1
        else:
            # First line is not a header key
            break

    body = "\n".join(lines[body_start:]).strip()
    return title, category, source_url, body or text


def load_txt(path: Path) -> LoadedDocument:
    raw = path.read_text(encoding="utf-8", errors="replace")
    cleaned = clean_text(raw)
    default_title = path.stem.replace("_", " ").replace("-", " ").title()
    title, category, source_url, body = _parse_metadata_header(cleaned, default_title)
    return LoadedDocument(
        filename=path.name,
        title=title,
        category=category,
        source_url=source_url,
        text=body,
    )


def load_pdf(path: Path) -> LoadedDocument:
    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    cleaned = clean_text("\n\n".join(pages))
    default_title = path.stem.replace("_", " ").replace("-", " ").title()
    return LoadedDocument(
        filename=path.name,
        title=default_title,
        category="Uploaded PDF",
        source_url=None,
        text=cleaned,
    )


def load_document(path: Path) -> LoadedDocument:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return load_txt(path)
    if suffix == ".pdf":
        return load_pdf(path)
    raise ValueError(f"Unsupported document format: {suffix}. Only .txt and .pdf are supported.")


def load_directory(directory: Path) -> list[LoadedDocument]:
    if not directory.exists():
        return []
    docs: list[LoadedDocument] = []
    for path in sorted(directory.iterdir()):
        if path.is_file() and path.suffix.lower() in {".txt", ".pdf"}:
            doc = load_document(path)
            if doc.text:
                docs.append(doc)
    return docs
