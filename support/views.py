
import json
import logging

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from support.models import Conversation, Message

from knowledge.services.retriever import retrieve_relevant_chunks
from knowledge.services.answer_generator import generate_answer

from django.shortcuts import get_object_or_404, render

from uuid import UUID
from django.http import Http404

from django.views.decorators.http import require_POST


logger = logging.getLogger(__name__)


@login_required
@require_POST
def send_message(request):
    """
    Receive an employee question and generate an
    AI response using the existing RAG pipeline.
    """

    # 1. Read employee question
    try:
        if request.content_type == "application/json":
            data = json.loads(request.body)
        else:
            data = request.POST

        question = data.get("message", "").strip()
        conversation_id = data.get("conversation_id")

    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"success": False, "error": "Invalid request data."},
            status=400
        )

    if not question:
        return JsonResponse(
            {"success": False, "error": "Please enter a message."},
            status=400
        )

    # 2. Get existing conversation or create a new one
    if conversation_id:
        conversation = get_object_or_404(
            Conversation,
            id=conversation_id,
            employee=request.user
        )

        if conversation.status != Conversation.Status.ACTIVE:
            return JsonResponse(
                {
                    "success": False,
                    "error": "This conversation is no longer active."
                },
                status=400
            )

    else:
        conversation = Conversation.objects.create(
            employee=request.user,
            title=question[:200]
        )

    # 3. Prepare previous conversation history
    previous_messages = list(
        conversation.messages
        .order_by("-created_at")
        .values("role", "content")[:10]
    )

    previous_messages.reverse()

    # 4. Save employee message
    employee_message = Message.objects.create(
        conversation=conversation,
        role=Message.Role.EMPLOYEE,
        content=question
    )

    try:
        # 5. Retrieve relevant Knowledge Base chunks
        retrieved_chunks = retrieve_relevant_chunks(
            question,
            top_k=3,
            conversation_history=previous_messages
        )

        # 6. Generate AI answer using Groq
        answer = generate_answer(
            question,
            retrieved_chunks,
            conversation_history=previous_messages
        )

        # 7. Save AI response
        ai_message = Message.objects.create(
            conversation=conversation,
            role=Message.Role.AI,
            content=answer
        )


        # Collect unique Knowledge Base source titles
        sources = []
        seen_sources = set()

        for chunk in retrieved_chunks:
            metadata = chunk.get("metadata", {})
            source_title = metadata.get("document_title", "Knowledge Base")

            if source_title not in seen_sources:
                seen_sources.add(source_title)
                sources.append({
                    "title": source_title
                })

        # 8. Return response to frontend
        return JsonResponse({
            "success": True,
            "conversation_id": str(conversation.id),
            "employee_message": {
                "id": str(employee_message.id),
                "content": employee_message.content,
                "role": employee_message.role
            },
            "ai_message": {
                "id": str(ai_message.id),
                "content": ai_message.content,
                "role": ai_message.role
            },
            "retrieved_chunks": len(retrieved_chunks),
            "sources": sources
        })

    except Exception:
        logger.exception("AI chat response generation failed.")

        return JsonResponse({
            "success": False,
            "error": "Unable to generate an AI response right now. Please try again."
        }, status=500)


@login_required
def ai_assistant_page(request):

    recent_conversations = Conversation.objects.filter(
        employee=request.user
    ).order_by("-updated_at")[:10]

    selected_conversation = None
    chat_messages = []

    conversation_id = request.GET.get("conversation_id")

    if conversation_id:

        try:
            conversation_uuid = UUID(conversation_id)
        except (ValueError, TypeError):
            raise Http404("Conversation not found.")

        selected_conversation = get_object_or_404(
            Conversation,
            id=conversation_uuid,
            employee=request.user
        )

        chat_messages = selected_conversation.messages.all()

    context = {
        "recent_conversations": recent_conversations,
        "selected_conversation": selected_conversation,
        "chat_messages": chat_messages,
        "conversation_id": str(selected_conversation.id) if selected_conversation else "",
    }

    return render(
        request,
        "employee/ai_assistant.html",
        context
    )


@login_required
@require_POST
def rename_conversation(request, conversation_id):

    try:
        data = json.loads(request.body)
        new_title = data.get("title", "").strip()

    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({
            "success": False,
            "error": "Invalid request data."
        }, status=400)

    if not new_title:
        return JsonResponse({
            "success": False,
            "error": "Conversation title cannot be empty."
        }, status=400)

    if len(new_title) > 200:
        return JsonResponse({
            "success": False,
            "error": "Title cannot exceed 200 characters."
        }, status=400)

    conversation = get_object_or_404(
        Conversation,
        id=conversation_id,
        employee=request.user
    )

    conversation.title = new_title
    conversation.save(update_fields=["title", "updated_at"])

    return JsonResponse({
        "success": True,
        "title": conversation.title
    })