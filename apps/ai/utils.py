from pydantic import BaseModel
from google import genai
from django.conf import settings
import json
import requests
import json
from typing import Generator, Tuple
from django.utils import timezone
from .models import DailyTokenUsage, MonthlyTokenUsage, AIUsageLog

client = genai.Client(api_key=settings.GEMINI_SECRET_KEY)
API_URL = "https://router.huggingface.co/v1/chat/completions"
headers = {
    "Authorization": f"Bearer 0",
}



def record_token_usage(
    *,
    user,
    provider: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    metadata: dict | None = None
):
    total_tokens = prompt_tokens + completion_tokens

    today = timezone.now().date()
    now = timezone.now()

    # DAILY
    daily, _ = DailyTokenUsage.objects.get_or_create(
        user=user,
        date=today,
        defaults={
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        },
    )

    daily.prompt_tokens += prompt_tokens
    daily.completion_tokens += completion_tokens
    daily.total_tokens += total_tokens
    daily.save(update_fields=["prompt_tokens", "completion_tokens", "total_tokens"])

    # MONTHLY
    monthly, _ = MonthlyTokenUsage.objects.get_or_create(
        user=user,
        year=now.year,
        month=now.month,
        defaults={
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        },
    )

    monthly.prompt_tokens += prompt_tokens
    monthly.completion_tokens += completion_tokens
    monthly.total_tokens += total_tokens
    monthly.save(update_fields=["prompt_tokens", "completion_tokens", "total_tokens"])

    # LOG (optional but recommended)
    AIUsageLog.objects.create(
        user=user,
        provider=provider,
        model=model,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        metadata=metadata or {},
    )




# -------------------------------------------------------------------
# CLIENTS / CONSTANTS
# -------------------------------------------------------------------

client = genai.Client(api_key=settings.GEMINI_SECRET_KEY)

HF_API_URL = "https://router.huggingface.co/v1/chat/completions"
# HF_HEADERS = {
#     "Authorization": f"Bearer {settings.HUGGINGFACE_API_KEY}",
# }


# -------------------------------------------------------------------
# TOKEN ESTIMATION (for providers without usage metadata)
# -------------------------------------------------------------------

def estimate_tokens(text: str) -> int:
    """
    Very conservative estimation for chat-based LLMs.
    """
    if not text:
        return 1
    return max(1, int(len(text.split()) / 0.75))


# -------------------------------------------------------------------
# PYDANTIC SCHEMAS
# -------------------------------------------------------------------

class Quiz(BaseModel):
    title:str
    question: str
    options: list[str]
    answer: str
    explanation:str


class Insight(BaseModel):
    label: str
    value: str


class DerivedMetrics(BaseModel):
    title: str
    insight: Insight


class BreakdownItem(BaseModel):
    key: str
    value: str


class Metrics(BaseModel):
    breakdown: list[BreakdownItem]
    derived: list[DerivedMetrics]


class AnalyticsResponse(BaseModel):
    comment: str
    metrics: Metrics


class Assist(BaseModel):
    text: str
    options: list[str]


class AIRevision(BaseModel):
    title:str
    answer:str
    introduction:str
    # image:str


# -------------------------------------------------------------------
# GEMINI HELPERS
# -------------------------------------------------------------------

def generate_from_prompt(prompt: str, user) -> Generator[dict, None, None]:
    """
    Generates quiz questions from Gemini and records token usage.
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": list[Quiz],
        },
    )

    usage = response.usage_metadata

    record_token_usage(
        user=user,
        provider="gemini",
        model="gemini-2.5-flash-lite",
        prompt_tokens=usage.prompt_token_count,
        completion_tokens=usage.candidates_token_count,
        metadata={"feature": "quiz_generation"},
    )

    try:
        questions = json.loads(response.text)
    except json.JSONDecodeError:
        raise ValueError("Gemini returned invalid JSON")

    if not isinstance(questions, list):
        raise ValueError("Expected a list of questions")

    for question in questions:
        yield question







def generate_analytics_report(prompt: str, user) -> Tuple[dict, str]:
    """
    Generates structured analytics insights and records token usage.
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": AnalyticsResponse,
        },
    )

    usage = response.usage_metadata

    record_token_usage(
        user=user,
        provider="gemini",
        model="gemini-2.5-flash",
        prompt_tokens=usage.prompt_token_count,
        completion_tokens=usage.candidates_token_count,
        metadata={"feature": "analytics_report"},
    )

    data = json.loads(response.text)
    return data, response.text









def ai_assistance(prompt: str, user) -> Tuple[dict, str]:
    """
    Generates assistive suggestions and records token usage.
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": Assist,
        },
    )

    usage = response.usage_metadata

    record_token_usage(
        user=user,
        provider="gemini",
        model="gemini-2.5-flash",
        prompt_tokens=usage.prompt_token_count,
        completion_tokens=usage.candidates_token_count,
        metadata={"feature": "ai_assistance"},
    )

    data = json.loads(response.text)
    return data, response.text


def generate_revision(prompt: str, user)-> Tuple[dict, str]:
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": AIRevision,
        },
    )

    usage = response.usage_metadata
    # print(usage)

    record_token_usage(
        user=user,
        provider="gemini",
        model="gemini-2.5-flash",
        prompt_tokens=usage.prompt_token_count,
        completion_tokens=usage.candidates_token_count,
        metadata={"feature": "analytics_report"},
    )

    data = json.loads(response.text)
    return data, response.text



# -------------------------------------------------------------------
# HUGGINGFACE / CHAT ROUTER
# -------------------------------------------------------------------

def send_chat_message(prompt: str, session_id: str, user) -> dict:
    """
    Sends chat message via HuggingFace router.
    Token usage is estimated.
    """

    payload = {
        "session_id": session_id,
        "messages": [
            {"role": "user", "content": prompt},
        ],
        "model": "moonshotai/Kimi-K2-Thinking:novita",
    }

    response = requests.post(
        HF_API_URL,
        headers=HF_HEADERS,
        json=payload,
        timeout=30,
    )

    response.raise_for_status()
    data = response.json()

    prompt_tokens = estimate_tokens(prompt)

    completion_text = (
        data.get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
    )

    completion_tokens = estimate_tokens(completion_text)

    record_token_usage(
        user=user,
        provider="hf",
        model="moonshotai/Kimi-K2-Thinking:novita",
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        metadata={"feature": "chat"},
    )

    return data
