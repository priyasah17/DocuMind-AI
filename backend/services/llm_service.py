import os

from dotenv import load_dotenv
from groq import Groq


PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

ENV_FILE = os.environ.get(
    "DOCUMIND_ENV_FILE",
    os.path.join(PROJECT_ROOT, ".env")
)

load_dotenv(ENV_FILE, override=False)

# Strip surrounding whitespace: a key pasted into a hosting dashboard with
# a leading space or trailing newline otherwise produces an illegal
# Authorization header and every answer request fails with a 500.
api_key = (os.getenv("GROQ_API_KEY") or "").strip()

if not api_key:
    raise ValueError(
        "GROQ_API_KEY is missing. Check your project's .env file."
    )

client = Groq(
    api_key=api_key,
    timeout=30.0,
    max_retries=1,
)


class AnswerGenerationError(RuntimeError):
    """Raised when the LLM provider cannot generate an answer.

    The message is deliberately generic: provider exceptions can contain
    request headers (including the API key), which must never reach logs
    or API responses.
    """


def generate_answer(question: str, context: str) -> str:
    """Generate an answer based only on retrieved document passages."""

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are DocuMind AI, a document question-answering "
                        "assistant. Answer using only the supplied context. "
                        "If the answer is missing, say the documents do not "
                        "provide enough information. Do not invent facts. "
                        "Be concise and accurate."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Context:\n{context[:12000]}\n\n"
                        f"Question: {question}"
                    ),
                },
            ],
            temperature=0.2,
            max_completion_tokens=400,
        )
    except Exception:
        # Do not log or re-raise the provider exception: it may embed the
        # Authorization header. A generic error is enough for the caller.
        raise AnswerGenerationError(
            "The AI service could not generate an answer. "
            "Please try again in a moment."
        ) from None

    answer = response.choices[0].message.content
    return answer or "I could not generate an answer."
