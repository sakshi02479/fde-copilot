from pathlib import Path
from pypdf import PdfReader


def load_txt(file_path: str) -> str:
    """Load plain text or Markdown content from disk."""
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    return path.read_text(encoding="utf-8")


def load_markdown(file_path: str) -> str:
    """Load a Markdown document as UTF-8 text."""
    return load_txt(file_path)


def load_pdf(file_path: str) -> str:
    """Extract text per page from a PDF file."""
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    reader = PdfReader(str(path))

    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        if text.strip():
            pages.append(
                f"[Page {page_number}]\n{text}"
            )

    return "\n\n".join(pages)


def load_document(file_path: str) -> str:
    """Load a supported document (.txt, .md, .markdown, .pdf) into text."""
    extension = Path(file_path).suffix.lower()

    if extension == ".txt":
        return load_txt(file_path)

    if extension in (".md", ".markdown"):
        return load_markdown(file_path)

    if extension == ".pdf":
        return load_pdf(file_path)

    raise ValueError(
        f"Unsupported document format: {extension}. "
        "Only PDF, TXT, and Markdown (.md) are supported."
    )
