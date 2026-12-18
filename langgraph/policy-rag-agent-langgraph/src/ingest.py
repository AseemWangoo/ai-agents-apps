from pathlib import Path
import pymupdf4llm
import pymupdf

"""
PyMuPDF4LLM is a lightweight Python extension for PyMuPDF that turns PDFs (and other supported documents) into clean, 
structured data—mainly Markdown, JSON, and plain text—tailored for LLM and RAG pipelines
"""

from langchain_core.documents import Document

MIN_TEXT_CHARS = 30

"""
Faster Startup Time
Importing heavy libraries like PIL (Pillow) at the top of a file 
slows down the initial startup of your script, 
even if you end up processing 100 standard PDFs that never trigger

"""


def _ocr_page(pdf_path: Path, page_index: int) -> str:
    """Optional Tesseract OCR fallback for scanned PDF pages."""
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        return ""

    """
    • Converts the raw pixel bytes (pix.samples) from PyMuPDF into a standard RGB image 
    object using Pillow (PIL.Image), matching the exact width and height of the rendered page.
    
    Passes the Pillow image to Tesseract OCR (pytesseract) to read the text inside the image. 
    .strip() removes any leading or trailing whitespace/newlines before returning the final string.

    """

    try:
        with pymupdf.open(pdf_path) as doc:
            pix = doc[page_index].get_pixmap(dpi=300)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            return pytesseract.image_to_string(img).strip()
    except Exception as exc:
        print(f"[warn] OCR failed on {pdf_path.name} p.{page_index + 1}: {exc}")
        return ""


def load_policy_pdfs(data_dir: Path | str = "data") -> list[Document]:
    """Parse all PDFs in data_dir into page-level Markdown Documents."""
    data_path = Path(data_dir)
    pdf_files = sorted(data_path.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(f"No PDFs found in {data_path.resolve()}")

    docs: list[Document] = []

    for pdf_path in pdf_files:
        """
        Calls the to_markdown() function from the PyMuPDF4LLM library—a tool specifically
        designed to extract PDF content into clean Markdown (preserving headers,
        tables, lists, and bold/italic text) so that LLMs can easily read it.

        Because page_chunks=True is set,
        pages will be a list of dictionaries (one dictionary per page).

        • Each dictionary contains:
            • "text": The Markdown-formatted content of that specific page.
            • "metadata": Information about the page (such as the page number, file path, and total page count).
            • "tables" / "images": Structural details about tables or graphics found on that page.

        """

        pages = pymupdf4llm.to_markdown(
            str(pdf_path),
            page_chunks=True,
        )
        for idx, page in enumerate(pages):
            text = (page.get("text") or "").strip()
            ocr_used = False

            if len(text) <= MIN_TEXT_CHARS:
                ocr_text = _ocr_page(pdf_path, idx)
                if ocr_text:
                    text = ocr_text
                    ocr_used = True

            page_num = page.get("metadata", {}).get("page", idx + 1)
            docs.append(
                Document(
                    page_content=text,
                    metadata={
                        "source": pdf_path.name,
                        "page": page_num,
                        "ocr_used": ocr_used,
                    },
                )
            )

    return docs


if __name__ == "__main__":
    documents = load_policy_pdfs()
    print(
        f"Loaded {len(documents)} pages across {len({d.metadata['source'] for d in documents})} PDFs.\n"
    )

    for d in documents:
        print(
            f"=== {d.metadata['source']} (page {d.metadata['page']}, ocr={d.metadata['ocr_used']}) ==="
        )
        print(d.page_content[:350])
        print()
