"""A single bounded inference call. No retries, tool use, logging or hosted fallback."""

from kit_adapters.ollama import generate


def reply(model, question, *, transport=None):
    if not isinstance(question, str) or not question.strip() or len(question) > 1000:
        raise ValueError("Expected 1 to 1000 characters")
    answer = generate(model, "Answer briefly in plain text.\n" + question, transport=transport)
    return {"answer": answer, "model": model}
