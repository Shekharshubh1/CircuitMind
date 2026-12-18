"""Small, topology-scoped reference collections. Attachments never enter a disk index."""
import base64
import binascii
from io import BytesIO
import os
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import Field

from ..domain import StrictModel

KNOWLEDGE = Path(__file__).with_name("knowledge")
LIMIT = 2_000_000
SPLITTER = RecursiveCharacterTextSplitter(chunk_size=420, chunk_overlap=55)


class Attachment(StrictModel):
    name: str = Field(min_length=1, max_length=120, pattern=r"^[^/\\\x00-\x1f]+$")
    data: str = Field(max_length=2_666_668)

    def documents(self):
        try:
            raw = base64.b64decode(self.data, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise ValueError("Invalid attachment encoding.") from exc
        return split(self.name, raw, "attachment")


def pages(name, raw):
    if len(raw) > LIMIT:
        raise ValueError("Each reference must be at most 2 MB.")
    if name.lower().endswith((".txt", ".md")):
        try:
            return [(None, raw.decode("utf-8-sig"))]
        except UnicodeError as exc:
            raise ValueError("Text references must use UTF-8.") from exc
    if not name.lower().endswith(".pdf") or not raw.startswith(b"%PDF-"):
        raise ValueError("Choose a PDF, Markdown or plain text document.")
    from pypdf import PdfReader
    try:
        reader = PdfReader(BytesIO(raw))
        if reader.is_encrypted or len(reader.pages) > 30:
            raise ValueError
        return [(i, page.extract_text() or "") for i, page in enumerate(reader.pages, 1)]
    except Exception as exc:
        raise ValueError("Use an unencrypted, readable PDF with at most 30 pages.") from exc


def split(name, raw, origin):
    docs = []
    for page, text in pages(name, raw):
        if len(text) > 60_000:
            raise ValueError("Reference too long. Select a shorter excerpt.")
        # Keep paragraphs separate so page numbers and quotations remain inspectable.
        for paragraph in text.replace("\r\n", "\n").split("\n\n"):
            for chunk in SPLITTER.split_text(paragraph.strip()):
                meta = dict(name=name, page=page, chunk=len(docs)+1, origin=origin)
                docs.append(Document(page_content=chunk, metadata=meta))
                if len(docs) > 120:
                    raise ValueError("Reference exceeds 120 passages. Select a shorter excerpt.")
    if not docs:
        raise ValueError("No readable text found. Apply OCR to scanned pages first.")
    return docs


def corpus(kind, attachment=None):
    docs = []
    for stem in [kind, "common"]:
        path = KNOWLEDGE / f"{stem}.md"
        docs.extend(split(path.name, path.read_bytes(), "handbook"))
    if directory := os.getenv("CM_REFERENCES"):
        for stem in [kind, "shared"]:
            for ext in (".md", ".txt", ".pdf"):
                path = Path(directory) / (stem + ext)
                if path.is_file() and not path.is_symlink():
                    with path.open("rb") as stream:
                        docs.extend(split(path.name, stream.read(LIMIT+1), "local"))
    if attachment:
        docs.extend(attachment.documents())
    return docs
