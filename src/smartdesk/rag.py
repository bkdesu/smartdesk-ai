import re
from rank_bm25 import BM25Okapi
from langchain_chroma import Chroma
from smartdesk.llm import embeddings
from smartdesk.config import CHROMA_DIR, COLLECTION_NAME
from langchain_core.documents import Document
from smartdesk.knowledge_base import load_knowledge_base
from smartdesk.config import DENSE_TOP_K, SPARSE_TOP_K
from collections import defaultdict
from smartdesk.config import RRF_K, FINAL_TOP_K


def build_documents() -> list[Document]:
    articles = load_knowledge_base()

    documents = []

    for article in articles:
        document = Document(
            page_content=(
                f"Title: {article.title}\n"
                f"Content: {article.content}\n"
                f"Keywords: {', '.join(article.keywords)}"
            ),
            metadata={
                "id": article.id,
                "domain": article.domain,
                "title": article.title,
            },
        )

        documents.append(document)

    return documents

def build_vector_store(documents: list[Document]) -> Chroma:

    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DIR),
        collection_metadata={"hnsw:space": "cosine"},
    )

    existing_ids = set(vector_store.get()["ids"])

    new_documents = [
        doc for doc in documents
        if doc.metadata["id"] not in existing_ids
    ]

    if new_documents:
        vector_store.add_documents(
            documents=new_documents,
            ids=[doc.metadata["id"] for doc in new_documents],
        )

    return vector_store

def tokenize(text: str) -> list[str]:
    return re.findall(r"\b\w+\b", text.lower())


def build_bm25_index(documents: list[Document]) -> BM25Okapi:

    tokenized_corpus = [
        tokenize(doc.page_content)
        for doc in documents
    ]

    return BM25Okapi(tokenized_corpus)

def dense_search(
    vector_store: Chroma,
    query: str,
    domain: str | None = None
) -> list[Document]:

    return vector_store.similarity_search(
        query,
        k=DENSE_TOP_K,
        filter={"domain": domain} if domain else None
    )

def sparse_search(
    bm25: BM25Okapi,
    documents: list[Document],
    query: str,
    domain: str | None = None
) -> list[Document]:

    scores = bm25.get_scores(tokenize(query))

    ranked_results = sorted(
        [
            (doc, score)
            for doc, score in zip(documents, scores)
            if score > 0
            and (domain is None or doc.metadata["domain"] == domain)
        ],
        key=lambda x: x[1],
        reverse=True
    )

    return [
        doc for doc, score in ranked_results[:SPARSE_TOP_K]
    ]

def reciprocal_rank_fusion(
    dense_results: list[Document],
    sparse_results: list[Document]
) -> list[Document]:

    scores = defaultdict(float)
    documents = {}

    for results in [dense_results, sparse_results]:
        for rank, doc in enumerate(results, start=1):

            doc_id = doc.metadata["id"]

            scores[doc_id] += 1 / (RRF_K + rank)
            documents[doc_id] = doc

    ranked_ids = sorted(
        scores,
        key=scores.get,
        reverse=True
    )

    return [
        documents[doc_id]
        for doc_id in ranked_ids[:FINAL_TOP_K]
    ]

def hybrid_search(
    vector_store: Chroma,
    bm25: BM25Okapi,
    documents: list[Document],
    query: str,
    domain: str | None = None
) -> list[Document]:

    dense_results = dense_search(
        vector_store, query, domain
    )

    sparse_results = sparse_search(
        bm25, documents, query, domain
    )

    return reciprocal_rank_fusion(
        dense_results, sparse_results
    )