from dataclasses import dataclass

from app.rag.loader import LoadedDocument


@dataclass
class TextChunk:
    chunk_id: str
    text: str
    title: str
    source_file: str
    category: str
    source_url: str | None


def chunk_text(text: str, chunk_size: int = 420, chunk_overlap: int = 0) -> list[str]:
    """Splits text cleanly on paragraph and line boundaries so words/lines are never cut mid-word.

    Each logical section stays compact and focused so retrieval returns exact facts
    rather than mixing unrelated topics into one giant chunk.
    """
    if not text.strip():
        return []
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []

    def split_long_paragraph(para: str) -> list[str]:
        """Splits an oversized paragraph by lines (preserving heading on continuation chunks)."""
        lines = [ln.rstrip() for ln in para.split("\n") if ln.strip()]
        if len(lines) <= 1:
            # Single ultra-long line: split on sentence boundaries cleanly
            sentences = para.replace(". ", ".\n").split("\n")
            lines = [s.strip() for s in sentences if s.strip()]

        sub_chunks: list[str] = []
        heading = ""
        if lines and lines[0].endswith(":") and len(lines) > 1:
            heading = lines[0]

        current = ""
        for idx, line in enumerate(lines):
            if len(line) > chunk_size:
                if current.strip():
                    sub_chunks.append(current.strip())
                    current = ""
                # Word-boundary fallback (never cuts inside a word)
                words = line.split()
                buf = ""
                for w in words:
                    if len(w) > chunk_size:
                        if buf:
                            sub_chunks.append(buf)
                            buf = ""
                        step = max(1, chunk_size - chunk_overlap)
                        for pos in range(0, len(w), step):
                            sub_chunks.append(w[pos : pos + chunk_size])
                            if pos + chunk_size >= len(w):
                                break
                        continue
                    cand = f"{buf} {w}".strip()
                    if len(cand) <= chunk_size:
                        buf = cand
                    else:
                        if buf:
                            sub_chunks.append(buf)
                        buf = w
                if buf:
                    sub_chunks.append(buf)
                continue

            cand = f"{current}\n{line}".strip() if current else line
            if len(cand) <= chunk_size:
                current = cand
            else:
                if current.strip():
                    sub_chunks.append(current.strip())
                if heading and idx > 0 and line != heading and len(heading) + len(line) + 1 <= chunk_size:
                    current = f"{heading}\n{line}"
                else:
                    current = line

        if current.strip():
            sub_chunks.append(current.strip())
        return sub_chunks

    for paragraph in paragraphs:
        if len(paragraph) <= chunk_size:
            chunks.append(paragraph)
        else:
            chunks.extend(split_long_paragraph(paragraph))

    return chunks


def chunk_document(
    document: LoadedDocument, chunk_size: int = 420, chunk_overlap: int = 0
) -> list[TextChunk]:
    raw_chunks = chunk_text(document.text, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return [
        TextChunk(
            chunk_id=f"{document.filename}::chunk-{idx}",
            text=chunk,
            title=document.title,
            source_file=document.filename,
            category=document.category,
            source_url=document.source_url,
        )
        for idx, chunk in enumerate(raw_chunks)
    ]
