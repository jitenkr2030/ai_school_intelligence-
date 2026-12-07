"""RAG-enhanced AI Assistant (section 27 advanced).

pgvector-backed knowledge base + retrieval-augmented Q&A. Falls back to the
existing mocked engine when pgvector is not installed (i.e. SQLite dev).

KnowledgeBase stores documents / FAQs / policy text that the AI Assistant
can cite alongside the DB-derived answers from ai_assistant.engine.
"""
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User


class KnowledgeBase(models.Model):
    """A document chunk in the AI knowledge base — searchable via RAG."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="kb_documents", null=True, blank=True)
    source_type = models.CharField(
        max_length=30,
        choices=[
            ("policy","School Policy"),
            ("handbook","Student Handbook"),
            ("circular","Circular / Notice"),
            ("faq","FAQ"),
            ("academic","Academic Reference"),
            ("compliance","Compliance Document"),
            ("other","Other"),
        ],
        default="policy",
    )
    title = models.CharField(max_length=300)
    content = models.TextField(help_text="Chunk of text indexed for retrieval")
    source_url = models.URLField(blank=True)
    source_doc_id = models.CharField(max_length=100, blank=True)
    page_number = models.PositiveSmallIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    # Vector embedding — only used if pgvector is enabled
    # (Django doesn't natively support Vector type; we use a JSON field for embedding)
    embedding = models.JSONField(default=list, blank=True, help_text="Vector embedding — populated when RAG is enabled")
    tokens = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [models.Index(fields=["school", "source_type"])]


class RAGQuery(models.Model):
    """A RAG-enhanced AI query — combines DB intent answer + KB citations."""
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="rag_queries")
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True, blank=True, related_name="rag_queries")
    question = models.TextField()
    db_answer = models.TextField(blank=True, help_text="Answer from ai_assistant.engine")
    kb_citations = models.JSONField(default=list, blank=True, help_text="List of cited KnowledgeBase chunks")
    final_answer = models.TextField(blank=True, help_text="Merged answer with citations")
    is_estimate = models.BooleanField(default=False)
    sources = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]


class AIModelConfig(models.Model):
    """Configurable LLM provider settings (OpenAI / Anthropic / local Llama etc.)."""
    class Provider(models.TextChoices):
        OPENAI = "openai", "OpenAI"
        ANTHROPIC = "anthropic", "Anthropic"
        GROQ = "groq", "Groq"
        LOCAL = "local", "Local / Self-hosted"
        MOCKED = "mocked", "Mocked Engine"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="ai_model_configs")
    provider = models.CharField(max_length=20, choices=Provider.choices, default=Provider.MOCKED)
    model_name = models.CharField(max_length=100, default="gpt-4o-mini")
    api_key_env_var = models.CharField(max_length=100, default="OPENAI_API_KEY", help_text="Env var name (key not stored in DB)")
    temperature = models.DecimalField(max_digits=3, decimal_places=2, default=0.2)
    max_tokens = models.PositiveIntegerField(default=2000)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
