
import json
import logging
import re

from groq import Groq
from django.conf import settings

from ai_engine.config import LLM_MODEL
from ai_engine.rag.context_builder import build_context


logger = logging.getLogger(__name__)


client = Groq(
    api_key=settings.GROQ_API_KEY
)


def evaluate_answer_quality(question, answer, retrieved_chunks):
    """
    Evaluate an AI-generated answer using an LLM judge.

    Evaluation dimensions:
    1. Faithfulness: Is the answer supported by retrieved context?
    2. Relevance: Does the answer address the question?

    Scores range from 1 to 5.
    """

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Answer cannot be empty.")

    retrieved_chunks = retrieved_chunks or []

    context_data = build_context(retrieved_chunks)
    context = context_data["context"]

    if not context:
        context = "No knowledge base context was retrieved."

    evaluation_prompt = f"""
You are an independent evaluator of an AI IT support assistant.

Evaluate the generated answer using ONLY the supplied information.

EMPLOYEE QUESTION:
{question}

RETRIEVED KNOWLEDGE BASE CONTEXT:
{context}

GENERATED ANSWER:
{answer}

Evaluate these two dimensions:

1. FAITHFULNESS:
Does the answer contain only information supported by
the retrieved knowledge base context?

Score:
5 = Fully supported by the context.
4 = Mostly supported, with minor unsupported details.
3 = Partially supported, with some unsupported claims.
2 = Mostly unsupported.
1 = Completely unsupported or fabricated.

2. RELEVANCE:
Does the answer directly address the employee's question?

Score:
5 = Completely answers the question.
4 = Mostly answers the question.
3 = Partially answers the question.
2 = Barely addresses the question.
1 = Does not address the question.

Return ONLY a valid JSON object with these exact keys:

{{
    "faithfulness_score": 4,
    "faithfulness_reason": "Explanation",
    "relevance_score": 4,
    "relevance_reason": "Explanation"
}}

Scores must be integers between 1 and 5.

Do not include Markdown or text outside the JSON object.

Do not reward an answer for being technically plausible
if the retrieved context does not support it.
"""

    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a strict and objective AI answer "
                        "quality evaluator. Return one valid JSON "
                        "object and nothing else."
                    )
                },
                {
                    "role": "user",
                    "content": evaluation_prompt
                }
            ],
            temperature=0,
            max_completion_tokens=1500,
            reasoning_effort="low"
        )

        message = response.choices[0].message

        raw_content = message.content

        if not raw_content or not raw_content.strip():
            logger.error(
                "Groq returned empty evaluator content. "
                "Finish reason: %s | Usage: %s | Reasoning: %s",
                response.choices[0].finish_reason,
                response.usage,
                getattr(message, "reasoning", None)
            )

            raise ValueError(
                "The evaluator returned empty content."
            )

        # Extract JSON if the model includes surrounding text.
        match = re.search(
            r"\{.*\}",
            raw_content,
            re.DOTALL
        )

        if not match:
            raise ValueError(
                f"Evaluator did not return valid JSON: {raw_content}"
            )

        result = json.loads(match.group(0))

        required_fields = [
            "faithfulness_score",
            "faithfulness_reason",
            "relevance_score",
            "relevance_reason",
        ]

        for field in required_fields:
            if field not in result:
                raise ValueError(
                    f"Missing evaluation field: {field}"
                )

        # Validate scores.
        for field in [
            "faithfulness_score",
            "relevance_score"
        ]:
            score = result[field]

            if (
                isinstance(score, bool)
                or not isinstance(score, int)
                or not 1 <= score <= 5
            ):
                raise ValueError(
                    f"Invalid evaluation score: {field}"
                )

        # Validate explanations.
        for field in [
            "faithfulness_reason",
            "relevance_reason"
        ]:
            if (
                not isinstance(result[field], str)
                or not result[field].strip()
            ):
                raise ValueError(
                    f"Invalid evaluation explanation: {field}"
                )

        # Calculate overall score locally.
        result["overall_score"] = round(
            (
                result["faithfulness_score"]
                + result["relevance_score"]
            ) / 2,
            2
        )

        logger.info(
            "Answer quality evaluation completed. "
            "Faithfulness: %s | Relevance: %s | Overall: %s",
            result["faithfulness_score"],
            result["relevance_score"],
            result["overall_score"]
        )

        return result

    except Exception:
        logger.exception(
            "Answer quality evaluation failed."
        )
        raise
