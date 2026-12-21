
"""
Query Rewriting Module for ITResolve.

Converts employee questions and follow-up questions
into specific standalone search queries for RAG retrieval.
"""

import logging

from django.conf import settings
from groq import Groq

from ai_engine.config import LLM_MODEL


logger = logging.getLogger(__name__)


# Initialize Groq client.
client = Groq(
    api_key=settings.GROQ_API_KEY
)


def build_conversation_context(conversation_history=None):
    """
    Extract the latest three employee questions
    to provide context for query rewriting.
    """

    previous_questions = []

    if conversation_history:
        for message in conversation_history:

            if not isinstance(message, dict):
                continue

            if message.get("role") in ["EMPLOYEE", "user"]:

                content = message.get("content", "")

                if isinstance(content, str) and content.strip():
                    previous_questions.append(content.strip())

    previous_questions = previous_questions[-3:]

    if previous_questions:
        return "\n".join(previous_questions)

    return "No previous conversation."


def rewrite_query(question, conversation_history=None):
    """
    Rewrite an employee question into a specific,
    standalone search query using conversation context.

    If rewriting fails or returns an incomplete response,
    return the original question.
    """

    # Validate input.
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    question = question.strip()

    # Build conversation context.
    conversation_context = build_conversation_context(
        conversation_history
    )

    # Prepare rewriting prompt.
    prompt = f"""
Conversation history:
{conversation_context}

Latest employee question:
{question}

Task:
Rewrite the latest question into a specific IT support
knowledge-base search query.

Requirements:
1. Identify the actual technical problem from the history.
2. Include relevant technical details from previous messages.
3. Resolve pronouns and unclear references.
4. Preserve the original meaning.
5. Do not invent technical details.
6. Do not answer the question.
7. Return one specific search query.
8. Avoid generic phrases such as "the issue described above".

Example:

History:
My Windows Wi-Fi is not working.
It shows connected, but there is no internet.

Question:
How can I fix it?

Expected:
Troubleshoot Windows Wi-Fi showing connected status
but unable to access the internet.

Return only the rewritten query.
"""

    try:

        # Call Groq LLM.
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a specialized IT support search "
                        "query rewriter. Identify the actual "
                        "technical problem from the conversation "
                        "and rewrite the latest question as a "
                        "specific standalone search query. "
                        "Preserve important details such as "
                        "operating system, device, network type, "
                        "error messages and symptoms. "
                        "Never use generic phrases like "
                        "'the issue described above'. "
                        "Never answer the question. "
                        "Return only the search query."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            reasoning_effort="low",
            temperature=0,
            max_completion_tokens=512
        )

        # Extract response.
        rewritten_query = (
            response.choices[0].message.content or ""
        ).strip()

        finish_reason = response.choices[0].finish_reason

        logger.info(
            "Query rewriting API response received. "
            "Finish reason: %s",
            finish_reason
        )

        # Handle truncated responses.
        if finish_reason == "length":
            logger.warning(
                "Query rewriting response was truncated. "
                "Using the original question."
            )
            return question

        # Validate generated query.
        if (
            not rewritten_query
            or len(rewritten_query.split()) < 5
            or "issue described above" in rewritten_query.lower()
            or "issue described in the latest" in rewritten_query.lower()
        ):
            logger.warning(
                "Query rewriting returned a generic or incomplete "
                "response: %r. Using the original question.",
                rewritten_query
            )
            return question

        logger.info(
            "Successfully rewrote employee query using %s.",
            LLM_MODEL
        )

        return rewritten_query

    except Exception:

        logger.exception(
            "Query rewriting failed. "
            "Using the original employee question."
        )

        return question
