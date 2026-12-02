from pathlib import Path
import pymupdf


def extract_text_from_pdf(file_path: str | Path) -> str:
    """Extrai o texto bruto de todas as páginas do PDF preservando quebras de linha."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Invoice PDF not found at: {path}")

    pages: list[str] = []
    with pymupdf.open(path) as doc:
        for page in doc:
            text = page.get_text("text").strip()
            if text:
                pages.append(text)

    return "\n\n".join(pages)
