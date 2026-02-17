import calendar
from datetime import datetime
import random
from apps.ai.interests import INTEREST_CATALOG
from datetime import date, timedelta
import hashlib

from .models import Discovery
from pydantic import BaseModel
from google import genai
from django.conf import settings
import json
import requests
import json
from typing import Tuple
from django.utils import timezone
from .models import DailyTokenUsage, MonthlyTokenUsage, AIUsageLog
from typing import List
import logging
from .schemas import DailyThingResponse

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
    daily.save(update_fields=["prompt_tokens",
               "completion_tokens", "total_tokens"])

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
    monthly.save(update_fields=["prompt_tokens",
                 "completion_tokens", "total_tokens"])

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
    question: str
    options: List[str]
    answer: str
    explanation: str


class GeminiQuizResponse(BaseModel):
    title: str
    questions: List[Quiz]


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
    title: str
    answer: str
    introduction: str
    # image:str


# -------------------------------------------------------------------
# GEMINI HELPERS
# -------------------------------------------------------------------

def generate_from_prompt(prompt: str, user) -> GeminiQuizResponse:
    """
    Generates quiz questions from Gemini and returns structured data.
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": GeminiQuizResponse,
        },
    )

    # Token usage tracking
    usage = response.usage_metadata
    record_token_usage(
        user=user,
        provider="gemini",
        model="gemini-2.5-flash-lite",
        prompt_tokens=usage.prompt_token_count,
        completion_tokens=usage.candidates_token_count,
        metadata={"feature": "quiz_generation"},
    )

    # Gemini already parsed + validated the response
    return response.parsed


logger = logging.getLogger(__name__)




def get_recent_topic_hashes(days=14):
    cutoff = date.today() - timedelta(days=days)

    return set(
        Discovery.objects.filter(date__gte=cutoff)
        .values_list("topic_hash", flat=True)
    )


def make_topic_hash(title: str, interest_key: str, content: str) -> str:
    fingerprint = content[:300]  # first 300 chars
    raw = f"{interest_key}:{title.lower().strip()}:{fingerprint.lower().strip()}"
    return hashlib.sha256(raw.encode()).hexdigest()

def get_seasonal_context():
    now = datetime.now()
    month_name = calendar.month_name[now.month]

    seasonal_context = f"""
Current month: {month_name}

Consider:
- Seasonal science (weather, astronomy events)
- Historical events in this month
- Cultural celebrations
- School calendar relevance
- Global awareness days
"""

    return seasonal_context

    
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


def generate_revision(prompt: str, user) -> Tuple[dict, str]:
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


STEM_KEYS = {
    "science", "technology", "engineering",
    "mathematics", "environment", "future_careers"
}

CREATIVE_KEYS = {
    "arts", "music", "literature",
    "culture", "languages"
}

SOCIAL_KEYS = {
    "history", "geography", "civics",
    "life_skills", "financial_literacy",
    "sports", "games", "health"
}


# ---------------------------------------------------
# UTILITIES
# ---------------------------------------------------

def normalize(text: str) -> str:
    return " ".join(text.lower().strip().split())


def make_topic_hash(title: str, interest_key: str, content: str) -> str:
    """
    Stronger deduplication using partial content fingerprint.
    """
    fingerprint = normalize(content[:300])
    raw = f"{interest_key}:{normalize(title)}:{fingerprint}"
    return hashlib.sha256(raw.encode()).hexdigest()


def select_rotating_interests(interests: List[str], count: int = 4) -> List[str]:
    """
    Semi-random selection to prevent category starvation.
    """
    shuffled = interests[:]
    random.shuffle(shuffled)
    return shuffled[:min(count, len(shuffled))]


def build_focus_instruction(selected_keys: List[str]) -> str:
    """
    Category-sensitive content guidance.
    """
    instructions = []

    for key in selected_keys:
        if key in STEM_KEYS:
            instructions.append(
                f"- {key}: May include discoveries, research, modern applications, or emerging ideas."
            )
        elif key in CREATIVE_KEYS:
            instructions.append(
                f"- {key}: Emphasize creativity, culture, artistic influence, storytelling, or global perspectives."
            )
        else:
            instructions.append(
                f"- {key}: Focus on real-world relevance, practical knowledge, or societal impact."
            )

    return "\n".join(instructions)


# ---------------------------------------------------
# MAIN GENERATION FUNCTION
# ---------------------------------------------------
def ai_generate_discoveries(interests: List[str]) -> List[dict]:
    """
    Generates exactly 1 educational item per interest.
    Runs in 2 batches to reduce token waste and improve reliability.
    """

    valid_keys = list(INTEREST_CATALOG.keys())
    interests = [k for k in interests if k in valid_keys]

    if not interests:
        return []

    # Rotate across ALL interests
    # selected_interests = interests
    
    selected_interests = select_rotating_interests(
        interests,
        count=10
    )

    # Split into 2 batches
    midpoint = len(selected_interests) // 2
    batches = [
        selected_interests[:midpoint],
        selected_interests[midpoint:]
    ]

    seasonal_context = get_seasonal_context()
    recent_hashes = get_recent_topic_hashes(days=14)

    all_items = []

    for batch in batches:

        if not batch:
            continue

        focus_instructions = build_focus_instruction(batch)

        prompt = f"""
Generate exactly 1 educational item for EACH of the following interest_key values:

{", ".join(batch)}

CATEGORY GUIDANCE:
{focus_instructions}

GENERAL RULES:
- Exactly 1 item per listed interest_key
- Educational and age-appropriate
- Avoid sensitive, political, or adult topics
- Avoid repeating common textbook explanations
- Be seasonally aware ONLY when naturally relevant

Each item must include:
1. title
2. intro (1-2 sentences)
3. content (250-350 words) formatted in clean Markdown:
   - Use short paragraphs (2-4 sentences max each)
   - Insert a blank line between paragraphs
   - Use at least 3 section headings using ## syntax
   - Use bullet points where helpful
   - Avoid large unbroken text blocks
4. interest_key (must match the assigned one)
5. image_search_query
    Return a concrete, visual noun phrase (1-3 words) that represents the main subject.

    Requirements:
    - Must be something physically visible and photographable
    - Must directly relate to the title
    - Must NOT be abstract
    - Must NOT be empty
    - Must be optimized for image search engines

    Examples:
    Good:
    "volcano eruption"
    "dna helix"
    "saturn planet"
    "robot arm"

    Bad:
    "science"
    "innovation"
    "learning"
    "future
{seasonal_context}
Formatting Rules:
- Content must render correctly in standard Markdown
- Use short paragraphs (2-4 sentences max)
- Insert a blank line between paragraphs
- Use at least 3 section headings (## Heading)
- Use bullet points where helpful
- Do NOT output one large block of text
- No HTML tags
- Do NOT escape newline characters (use real line breaks)
- Use fenced code blocks (```language) only when the topic genuinely requires code examples
Return STRICT JSON ONLY.
"""

        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash-lite",
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "response_schema": DailyThingResponse,
                    "temperature": 0.6,
                    "max_output_tokens": 2500,  # lower per batch
                },
            )

            if not response or not response.parsed:
                logger.error("Batch failed: %s", batch)
                continue

            data: DailyThingResponse = response.parsed

            if not data.items:
                continue

            for item in data.items:

                if item.interest_key not in batch:
                    continue

                topic_hash = make_topic_hash(
                    item.title,
                    item.interest_key,
                    item.content
                )

                if topic_hash in recent_hashes:
                    logger.info("Duplicate topic detected — skipped.")
                    continue

                all_items.append({
                    "title": item.title.strip(),
                    "intro": item.intro.strip(),
                    "content": item.content.strip(),
                    "interest_key": INTEREST_CATALOG[item.interest_key]['label'],
                    "image_search_query": item.image_search_query.strip(),
                    "source_url": item.source_url,
                    "topic_hash": topic_hash,
                })

        except Exception:
            logger.exception("Batch generation failed for interests: %s", batch)
            continue

    return all_items
