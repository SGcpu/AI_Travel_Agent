import os
import pickle
import re
from typing import Any
from langchain_core.documents import Document
import chromadb
import pdfplumber
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
from langchain_huggingface import HuggingFaceEmbeddings
import shutil
from langchain_chroma import Chroma

from app.core.config import settings

PDF_DOC_TYPE_MAP: dict[str, str] = {
    "air-india-coc.pdf": "conditions_of_carriage",
    "air-india-general-booking-policies.pdf": "booking_fare_rules",
    "air-india-hand-baggage-policy.pdf": "hand_baggage",
}
# this maps the pdf names to the context understanding of each pdf when the llm has to pickup a chunk


def _table_to_markdown(table: list[list[str | None]]) -> str:
    """Convert a pdfplumber table (list of rows) into a clean Markdown table."""
    cleaned_rows = [
        [re.sub(r"\s+", " ", (cell or "").strip()) for cell in row]
        for row in table
        if any(cell and cell.strip() for cell in row)
    ]
    if not cleaned_rows:
        return ""

    header = cleaned_rows[0]
    separator = ["---"] * len(header)
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(separator) + " |",
    ]
    for row in cleaned_rows[1:]:
        # Pad short rows so column counts always match
        padded = row + [""] * (len(header) - len(row))
        lines.append("| " + " | ".join(padded[: len(header)]) + " |")
    return "\n".join(lines)

def _guess_section_title(text: str) -> str | None:
    """Heuristic: pick the first short, title-like line on the page."""
    for line in text.splitlines():
        line = line.strip()
        if 4 <= len(line) <= 80 and not line.endswith("."):
            return line
    return None

def extract_pages_from_pdf(pdf_path: str, doc_type: str)->list[dict[str, Any]]:
    """Extract text + Markdown tables per page with rich metadata."""
    source_file = os.path.basename(pdf_path)
    pages_data: list[dict[str, Any]] = []

    with pdfplumber.open(pdf_path) as pdf:
        for page_idx, page in enumerate(pdf.pages, start=1):
            raw_text = (page.extract_text() or "").strip()
            tables = page.extract_tables() or []
            md_tables = [t for t in (_table_to_markdown(tb1) for tb1 in tables)]

            combined_parts = [raw_text] if raw_text else []
            if md_tables:
                combined_parts.append("\n\n".join(md_tables))

            full_page_text = "\n\n".join(combined_parts).strip()
            if not full_page_text:
                continue

            pages_data.append(
                {
                    "text": full_page_text,
                    "doc_type": doc_type,
                    "source_file": source_file,
                    "page_number": page_idx,
                    "section_title": _guess_section_title(raw_text),
                    "has_table": bool(md_tables),
                }
            )

    return pages_data


def chunk_page_records(
    pages: list[dict[str, Any]], chunk_size: int = 800, overlap: int = 150
) -> list[Document]:
    """Convert extracted pages into LangChain Documents with overlapping chunks."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", " ", ""],
    )

    docs: list[Document] = []
    for page in pages:
        base_metadata = {
            "doc_type": page["doc_type"],
            "source_file": page["source_file"],
            "page_number": page["page_number"],
            "section_title": page["section_title"] or "",
            "has_table": page["has_table"],
        }

        # Keep table-heavy pages intact when reasonably sized
        if page["has_table"] and len(page["text"]) <= 1500:
            chunk_id = f"{page['source_file']}_p{page['page_number']}_c0"
            docs.append(
                Document(
                    page_content=page["text"],
                    metadata={**base_metadata, "chunk_id": chunk_id},
                )
            )
            continue

        for idx, chunk_text in enumerate(splitter.split_text(page["text"])):
            chunk_id = f"{page['source_file']}_p{page['page_number']}_c{idx}"
            docs.append(
                Document(
                    page_content=chunk_text,
                    metadata={**base_metadata, "chunk_id": chunk_id},
                )
            )

    return docs

def _tokenize_for_bm25(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def build_indexes() -> None:
    os.makedirs(settings.RAG_STORAGE_DIR, exist_ok=True)

    all_docs: list[Document] = []
    for filename, doc_type in PDF_DOC_TYPE_MAP.items():
        pdf_path = os.path.join(settings.RAG_DATA_DIR, filename)
        if not os.path.exists(pdf_path):
            print(f"[WARN] Missing PDF, skipping: {pdf_path}")
            continue
        pages = extract_pages_from_pdf(pdf_path, doc_type)
        docs = chunk_page_records(pages)
        print(f"Extracted {len(pages)} pages -> {len(docs)} chunks from {filename}")
        all_docs.extend(docs)

    if not all_docs:
        raise RuntimeError("No chunks extracted. Check RAG_DATA_DIR and PDF filenames.")

    # 1. Dense Index via LangChain Chroma + HuggingFaceEmbeddings
    print(f"Loading embedding model: {settings.RAG_EMBEDDING_MODEL}...")
    embeddings = HuggingFaceEmbeddings(
        model_name=settings.RAG_EMBEDDING_MODEL,
        encode_kwargs={"normalize_embeddings": True},
    )

    # Clear previous Chroma directory for a clean, idempotent re-ingest
    if os.path.exists(settings.RAG_CHROMA_DIR):
        shutil.rmtree(settings.RAG_CHROMA_DIR)

    Chroma.from_documents(
        documents=all_docs,
        embedding=embeddings,
        ids=[doc.metadata["chunk_id"] for doc in all_docs],
        collection_name="air_india_policies",
        persist_directory=settings.RAG_CHROMA_DIR,
        collection_metadata={"hnsw:space": "cosine"},
    )

    # 2. Sparse Index (BM25) storing the exact same LangChain Documents
    tokenized_corpus = [_tokenize_for_bm25(doc.page_content) for doc in all_docs]
    bm25 = BM25Okapi(tokenized_corpus)
    with open(settings.RAG_BM25_PATH, "wb") as f:
        pickle.dump({"bm25": bm25, "docs": all_docs}, f)

    print(f"Ingestion complete! {len(all_docs)} chunks indexed in Chroma + BM25.")


if __name__ == "__main__":
    build_indexes()