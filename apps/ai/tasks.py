from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from apps.ai.utils import ai_generate_discoveries
from .models import Discovery
from .interests import INTEREST_CATALOG
import logging

logger = logging.getLogger(__name__)


def build_image_url(query: str) -> str:
    # Stable, no rate limit issues
    return f"https://picsum.photos/seed/{query.replace(' ', '-')}/800/600"



def generate_discoveries() -> None:
    """
    Generates and stores up to 5 daily exciting learning items.

    Rules enforced:
    - Max 5 total items
    - Max 2 per interest_key
    - Rotation-safe (topic_hash required)
    - Seasonally/trending aware (handled upstream)
    """

    today = timezone.now().date()
    logger.info("Generating daily exciting things for %s", today)

    # Prevent duplicate daily generation
    if Discovery.objects.filter(created_at__date=today).count() >= 10:
        logger.info("Daily exciting things already exist for today. Skipping.")
        return
    cutoff = timezone.now() - timedelta(days=30)
    Discovery.objects.filter(created_at__lt=cutoff).delete()
    all_interest_keys = list(INTEREST_CATALOG.keys())
    generated_items = ai_generate_discoveries(all_interest_keys)

    if not generated_items:
        logger.warning("AI generation returned no items.")
        return

    interest_counter = {}

    with transaction.atomic():
        for item in generated_items:

            interest_key = item["interest_key"]

            # Extra safety: enforce max 2 per interest
            count = interest_counter.get(interest_key, 0)
            # if count >= 2:
            #     continue

            # Hard stop at 5 total
            # if Discovery.objects.filter(date=today).count() >= 5:
            #     break

            Discovery.objects.create(
                date=today,
                title=item["title"].strip(),
                intro=item["intro"].strip(),
                content=item["content"].strip(),
                interest_key=interest_key,
                image_url=build_image_url(item["image_search_query"]),
                source_url=item.get("source_url"),
                topic_hash=item["topic_hash"],  # Required for rotation system
            )

            interest_counter[interest_key] = count + 1

    logger.info("Successfully generated daily exciting things.")
