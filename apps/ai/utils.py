import calendar
from datetime import datetime
import random
from apps.ai.interests import INTEREST_CATALOG
from datetime import date, timedelta
import hashlib
import time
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
from typing import List, Dict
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
BATCH_SIZE = 4          # ← most important reliability improvement
MAX_RETRIES_PER_BATCH = 2
BACKOFF_SECONDS = [0, 1.5, 3]  # simple exponential-ish backoff

def ai_generate_discoveries(interests: List[str]) -> List[Dict]:
    """
    Generates exactly 1 high-quality educational item per selected interest.
    Uses small batches + retries for much higher success rate.
    Enforces concrete, photographable image_search_query values.
    """
    valid_keys = set(INTEREST_CATALOG.keys())
    valid_interests = [k for k in interests if k in valid_keys]

    if not valid_interests:
        logger.info("No valid interests provided.")
        return []

    # Select interests to generate for (rotation logic)
    selected = select_rotating_interests(valid_interests, count=10)
    if not selected:
        return []

    # Split into small, reliable batches
    batches = [selected[i:i + BATCH_SIZE] for i in range(0, len(selected), BATCH_SIZE)]

    seasonal_context = get_seasonal_context()
    recent_hashes = get_recent_topic_hashes(days=14)

    all_items = []
    generated_keys = set()  # prevent accidental duplicates within run

    for batch_idx, batch in enumerate(batches, 1):
        if not batch:
            continue

        logger.info(f"Generating batch {batch_idx}/{len(batches)} — {len(batch)} interests")

        for attempt in range(MAX_RETRIES_PER_BATCH + 1):
            try:
                items = _generate_batch(
                    batch=batch,
                    seasonal_context=seasonal_context,
                    attempt=attempt + 1
                )

                if not items:
                    logger.warning(f"Batch {batch_idx} attempt {attempt+1} returned no items")
                    continue

                # Post-process & filter
                for raw in items:
                    key = raw.get("interest_key")
                    if key not in batch or key in generated_keys:
                        continue

                    # Enforce concrete image query fallback
                    query = _clean_image_query(raw.get("image_search_query", ""), raw.get("title", ""), key)
                    if not query:
                        continue

                    topic_hash = make_topic_hash(
                        raw.get("title", ""),
                        key,
                        raw.get("content", "")
                    )

                    if topic_hash in recent_hashes:
                        logger.info(f"Duplicate topic skipped: {raw.get('title')} ({key})")
                        continue

                    all_items.append({
                        "title": (raw.get("title") or "").strip(),
                        "intro": (raw.get("intro") or "").strip(),
                        "content": (raw.get("content") or "").strip(),
                        "interest_key": INTEREST_CATALOG.get(key, {}).get("label", key),
                        "image_search_query": query,
                        "source_url": raw.get("source_url", ""),
                        "topic_hash": topic_hash,
                    })

                    generated_keys.add(key)

                # Success → break retry loop
                break

            except Exception as exc:
                logger.exception(f"Batch {batch_idx} attempt {attempt+1} failed — {batch}")
                if attempt < MAX_RETRIES_PER_BATCH:
                    time.sleep(BACKOFF_SECONDS[attempt])
                else:
                    logger.error(f"Giving up on batch {batch_idx} after {MAX_RETRIES_PER_BATCH} attempts")

    logger.info(f"Generated {len(all_items)} new discovery items")
    return all_items


def _generate_batch(batch: List[str], seasonal_context: str, attempt: int) -> List[Dict]:
    """Core generation logic for one small batch."""
    focus_instructions = build_focus_instruction(batch)  # your existing function

    count = len(batch)
    prompt = f"""You MUST generate EXACTLY {count} educational items — one for EACH of these interest_keys:

{', '.join(batch)}

CATEGORY GUIDANCE:
{focus_instructions}

MANDATORY RULES — YOU MUST FOLLOW ALL:
- Exactly ONE item per interest_key — no more, no less, no skipping
- The "items" array MUST contain EXACTLY {count} objects
- Each item.interest_key MUST exactly match one from the list above
- Educational, age-appropriate (suitable for school students)
- Avoid politics, violence, sensitive / adult topics
- Avoid repeating very common / generic explanations
- Use seasonal context only when it naturally fits

Each item MUST contain:
1. title                  — short, engaging, specific
2. intro                  — 1–2 clear sentences
3. content                — 250–350 words in clean Markdown
   • Short paragraphs (2–4 sentences max)
   • Blank line between paragraphs
   • At least 3 section headings using ## Heading
   • Bullet points or numbered lists when helpful
   • No huge text walls
4. interest_key           — must match assigned key exactly
5. image_search_query     — 1–3 word CONCRETE, PHOTOGRAPHABLE noun phrase
   • Must represent the MAIN visual/physical subject of the title
   • Must be something that exists in real photos
   • Examples GOOD: "Great Barrier Reef coral", "Hubble Space Telescope", "solar eclipse totality", "bamboo forest path"
   • Examples BAD: "science", "learning", "concept", "education", "innovation", "future"

{seasonal_context}

Return STRICT JSON ONLY — valid JSON matching the schema.
No explanations, no markdown fences around the JSON, no extra text.
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash-lite",           # ← consider upgrading from -lite if possible
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": DailyThingResponse,
            "temperature": 0.45,                # lower = more reliable structure
            "max_output_tokens": 2200,
        }
    )

    if not response or not response.parsed or not response.parsed.items:
        logger.warning(f"Batch attempt {attempt} — no parsed items")
        return []

    return [item.dict() for item in response.parsed.items]  # assuming pydantic .dict()


def _clean_image_query(query: str, title: str, interest_key: str) -> str:
    """Enforce good image query — fallback when model gives vague output."""
    q = (query or "").strip()

    bad_patterns = {
        "", "science", "education", "learning", "concept", "idea", "future",
        "innovation", "discovery", "knowledge", "research", "study"
    }

    if not q or q.lower() in bad_patterns or len(q.split()) > 5:
        # Simple fallback from title
        words = title.lower().replace("the ", "").replace("a ", "").replace("an ", "").split()
        if len(words) >= 2:
            q = " ".join(words[:3])
        else:
            q = f"{interest_key.replace('_', ' ')} example"

    return q.strip()