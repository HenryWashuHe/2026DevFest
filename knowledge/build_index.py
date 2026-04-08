"""Build the FAISS index from clinical knowledge documents.

Usage:
    python -m knowledge.build_index
"""

import logging
import time

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")
logger = logging.getLogger("auscultai.rag")


def main():
    from knowledge.documents_cardiac import CARDIAC_CONDITIONS
    from knowledge.documents_differential import DIFFERENTIAL_DOCUMENTS
    from knowledge.documents_pulmonary import PULMONARY_CONDITIONS
    from knowledge.embeddings import build_index, save_index

    # Combine all documents
    all_docs = CARDIAC_CONDITIONS + PULMONARY_CONDITIONS + DIFFERENTIAL_DOCUMENTS

    # Validate
    ids = set()
    for doc in all_docs:
        assert "id" in doc, f"Document missing 'id': {doc.get('title', '?')}"
        assert "content" in doc, f"Document missing 'content': {doc['id']}"
        assert "title" in doc, f"Document missing 'title': {doc['id']}"
        assert "source" in doc, f"Document missing 'source': {doc['id']}"
        assert doc["id"] not in ids, f"Duplicate document ID: {doc['id']}"
        ids.add(doc["id"])

    logger.info("Validated %d documents (%d cardiac, %d pulmonary, %d differential)",
                len(all_docs), len(CARDIAC_CONDITIONS), len(PULMONARY_CONDITIONS),
                len(DIFFERENTIAL_DOCUMENTS))

    # Build and save
    t0 = time.time()
    index, docs = build_index(all_docs)
    save_index(index, docs)
    elapsed = time.time() - t0

    logger.info("Done in %.1fs — %d documents indexed", elapsed, len(docs))

    # Print stats
    print(f"\n{'='*50}")
    print(f"FAISS Index Built Successfully")
    print(f"{'='*50}")
    print(f"Documents:  {len(docs)}")
    print(f"  Cardiac:      {len(CARDIAC_CONDITIONS)}")
    print(f"  Pulmonary:    {len(PULMONARY_CONDITIONS)}")
    print(f"  Differential: {len(DIFFERENTIAL_DOCUMENTS)}")
    print(f"Dimensions: {index.d}")
    print(f"Index size: {index.ntotal} vectors")
    print(f"Build time: {elapsed:.1f}s")
    print(f"Saved to:   {index}")


if __name__ == "__main__":
    main()
