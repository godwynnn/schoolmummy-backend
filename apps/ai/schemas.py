from pydantic import BaseModel
from typing import List, Optional

class DailyThingItem(BaseModel):
    title: str
    intro: str          # short engaging introduction
    content: str        # full explanation
    interest_key: str
    image_search_query: str
    source_url: Optional[str] = None


class DailyThingResponse(BaseModel):
    items: List[DailyThingItem]