"""RAG retriever — semantic search over clinical knowledge base.

Drop-in replacement for the old get_relevant_knowledge() function.
Same signature, but retrieves only relevant documents instead of
dumping everything.
"""

import json
import logging

logger = logging.getLogger("auscultai.rag")


def _build_query(findings: dict, patient_context: dict) -> str:
    """Construct a search query from analyst findings and patient context.

    Combines spectrogram observations with patient demographics to find
    the most relevant clinical knowledge.
    """
    parts = []

    # Extract analyst findings
    if findings:
        summary = findings.get("summary", "")
        if summary:
            parts.append(summary)

        for finding in findings.get("spectrogram_findings", []):
            desc = finding.get("finding", "")
            sig = finding.get("significance", "")
            label = finding.get("label", "")
            if desc:
                parts.append(f"{label}: {desc} ({sig})" if label else desc)

        rhythm = findings.get("heart_rhythm", "")
        if rhythm:
            parts.append(f"Heart rhythm: {rhythm}")

        quality = findings.get("sound_quality", "")
        if quality:
            parts.append(f"Sound quality: {quality}")

    # Add patient context
    ctx = patient_context or {}
    age = ctx.get("age")
    sex = ctx.get("sex")
    location = ctx.get("auscultation_location", "")
    symptoms = ctx.get("symptoms", [])

    if age or sex:
        parts.append(f"Patient: {age or '?'}yo {sex or '?'}")
    if location:
        parts.append(f"Auscultation location: {location}")
    if symptoms:
        parts.append(f"Symptoms: {', '.join(symptoms)}")

    return " | ".join(parts) if parts else "heart sound auscultation analysis"


def get_relevant_knowledge(
    findings: dict,
    patient_context: dict,
    top_k: int = 8,
) -> str:
    """Retrieve relevant clinical knowledge for the reasoner agent.

    Uses FAISS semantic search to find the most relevant clinical
    documents based on the analyst's spectrogram findings and patient
    context. Falls back to the static knowledge base if the FAISS
    index is not available.

    Args:
        findings: analyst_findings dict from analyst_node
        patient_context: patient demographics and symptoms
        top_k: number of documents to retrieve

    Returns:
        formatted text block with retrieved knowledge and citations
    """
    try:
        from knowledge.embeddings import search

        query = _build_query(findings, patient_context)
        logger.info("RAG query: %s", query[:200])

        results = search(query, top_k=top_k)
        logger.info("RAG retrieved %d documents (top score: %.3f)",
                     len(results), results[0]["score"] if results else 0)

        if not results:
            logger.warning("RAG returned no results, falling back to static knowledge")
            return _static_fallback(findings, patient_context)

        return _format_results(results)

    except FileNotFoundError:
        logger.warning("FAISS index not found, using static knowledge base")
        return _static_fallback(findings, patient_context)
    except Exception as e:
        logger.error("RAG search failed: %s, falling back to static", e)
        return _static_fallback(findings, patient_context)


def _format_results(results: list[dict]) -> str:
    """Format retrieved documents into a text block for the reasoner prompt."""
    sections = ["## Retrieved Clinical Knowledge (RAG)\n"]

    for i, doc in enumerate(results, 1):
        sections.append(f"### [{i}] {doc['title']} (relevance: {doc['score']:.2f})")
        sections.append(f"Source: {doc['source']}")
        sections.append(doc["content"])
        sections.append("")

    sections.append(
        "NOTE: The above knowledge was retrieved based on the analyst's spectrogram "
        "findings. CITE specific entries by number when making diagnostic claims."
    )

    return "\n".join(sections)


def _static_fallback(findings: dict, patient_context: dict) -> str:
    """Fall back to the original static knowledge dump."""
    from knowledge.cardiology import get_relevant_knowledge as static_get
    return static_get(findings, patient_context)
