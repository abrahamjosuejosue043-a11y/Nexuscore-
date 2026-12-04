"""Extração local e segura de texto de artefatos para recuperação documental."""
import csv
import io
import json
import re
from html.parser import HTMLParser


MAX_EXTRACTED_CHARS = 300_000


class _VisibleHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() in {"script", "style", "noscript", "svg"}:
            self.hidden_depth += 1

    def handle_endtag(self, tag):
        if tag.lower() in {"script", "style", "noscript", "svg"} and self.hidden_depth:
            self.hidden_depth -= 1

    def handle_data(self, data):
        if not self.hidden_depth and data.strip():
            self.parts.append(data.strip())


def extract_document_text(filename, fmt, mime_type, content):
    """Extrai texto sem executar macros, scripts ou conteúdo ativo."""
    name = str(filename or "").lower()
    fmt = str(fmt or "").lower().lstrip(".")
    mime = str(mime_type or "").lower()
    raw = bytes(content or b"")
    try:
        if fmt in {"txt", "md", "markdown", "csv", "json"} or mime.startswith("text/"):
            decoded = raw.decode("utf-8-sig", errors="replace")
            if fmt == "json" or "json" in mime:
                try:
                    decoded = json.dumps(json.loads(decoded), ensure_ascii=False, indent=2)
                except (ValueError, TypeError):
                    pass
            elif fmt == "csv" or "csv" in mime:
                rows = list(csv.reader(io.StringIO(decoded)))
                decoded = "\n".join(" | ".join(cell.strip() for cell in row) for row in rows)
            elif fmt == "html" or "html" in mime or name.endswith((".html", ".htm")):
                parser = _VisibleHTML()
                parser.feed(decoded)
                decoded = "\n".join(parser.parts)
            text = decoded
        elif fmt == "docx" or name.endswith(".docx") or "wordprocessingml" in mime:
            from docx import Document
            document = Document(io.BytesIO(raw))
            parts = [p.text for p in document.paragraphs if p.text.strip()]
            for table in document.tables:
                for row in table.rows:
                    parts.append(" | ".join(cell.text.strip() for cell in row.cells))
            text = "\n".join(parts)
        elif fmt == "pdf" or name.endswith(".pdf") or mime == "application/pdf":
            try:
                from pypdf import PdfReader
            except ImportError:
                return "", "unsupported"
            reader = PdfReader(io.BytesIO(raw))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        else:
            return "", "unsupported"
        normalized = re.sub(r"[\t\r\f]+", " ", str(text or ""))
        normalized = re.sub(r"\n{3,}", "\n\n", normalized).strip()
        if not normalized:
            return "", "empty"
        return normalized[:MAX_EXTRACTED_CHARS], "indexed"
    except Exception:
        return "", "error"
