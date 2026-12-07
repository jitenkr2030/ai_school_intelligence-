"""RAG AI views — knowledge base admin + RAG queries."""
from django.shortcuts import render, redirect
from django.contrib import messages
from users.decorators import module_required
from .models import KnowledgeBase, RAGQuery, AIModelConfig


def _school(request):
    return getattr(request, "school", None)


@module_required("ai_assistant")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    kb = KnowledgeBase.objects.filter(school=school).order_by("-created_at")[:100]
    queries = RAGQuery.objects.filter(school=school).order_by("-created_at")[:20]
    config = AIModelConfig.objects.filter(school=school).first()
    return render(request, "rag_ai/home.html", {"kb": kb, "queries": queries, "config": config})


@module_required("ai_assistant")
def kb_add(request):
    school = _school(request)
    if request.method == "POST":
        KnowledgeBase.objects.create(
            school=school,
            source_type=request.POST.get("source_type", "policy"),
            title=request.POST.get("title"),
            content=request.POST.get("content"),
            source_url=request.POST.get("source_url", ""),
            source_doc_id=request.POST.get("source_doc_id", ""),
            page_number=request.POST.get("page_number") or None,
            is_active=True,
        )
        messages.success(request, "Knowledge base entry added.")
    return redirect("rag_ai:home")


@module_required("ai_assistant")
def rag_query(request):
    """Run a RAG query — combines DB intent answer with KB citations."""
    school = _school(request)
    if request.method != "POST":
        return redirect("rag_ai:home")
    from ai_assistant.engine import answer
    user = request.user
    q = request.POST.get("question", "").strip()
    if not q:
        return redirect("rag_ai:home")
    # 1) DB intent answer
    db_result = answer(q, school, user)
    db_answer = db_result["text"]
    # 2) KB retrieval — simple keyword overlap (production would use pgvector cosine)
    q_words = set(q.lower().split())
    citations = []
    for k in KnowledgeBase.objects.filter(school=school, is_active=True):
        k_words = set(k.content.lower().split()) | set(k.title.lower().split())
        overlap = len(q_words & k_words)
        if overlap >= 1:
            citations.append({"title": k.title, "content": k.content[:300], "overlap": overlap, "id": k.id})
    citations.sort(key=lambda c: -c["overlap"])
    citations = citations[:3]
    # 3) Merged answer
    final = db_answer
    if citations:
        final += "\n\nReferences from school knowledge base:"
        for c in citations:
            final += f"\n• {c['title']}: {c['content'][:150]}…"
    rag = RAGQuery.objects.create(
        user=user, school=school, question=q,
        db_answer=db_answer, kb_citations=citations,
        final_answer=final, is_estimate=db_result["is_estimate"],
        sources=db_result["sources"],
    )
    messages.success(request, "RAG query completed.")
    return redirect("rag_ai:home")
