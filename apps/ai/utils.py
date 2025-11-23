from pydantic import BaseModel,Field
from google import genai
from django.conf import settings
import json
from typing import List, Literal, Dict, Any
from statistics import mean
from django.http import JsonResponse

client = genai.Client(api_key=settings.GEMINI_SECRET_KEY)

class Quiz(BaseModel):
    question: str
    options: list[str]
    answer:str

def generate_from_prompt(prompt):
     
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": list[Quiz]
            },
        )

        data = json.loads(response.text)

        return data,response.text
        





class Insight(BaseModel):
    label: str
    value: str


class DerivedMetrics(BaseModel):
    top_performer: Insight
    lowest_share: Insight
    average_share: Insight
    spread: Insight
    concentration: Insight
    dominance: Insight
    # === Allow 1–3 additional insight keys ===
    model_config = {
        "extra": "allow"     # lets Gemini add more keys with the same structure
    }



class Metrics(BaseModel):
    breakdown: Dict[str, Any]   # because breakdown is dynamic JSON
    derived: DerivedMetrics


class AnalyticsResponse(BaseModel):
    comment: str
    metrics: Metrics


def generate_Analytics_report(prompt):
    response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt,
    config={
        "response_mime_type": "application/json",
        "response_schema": AnalyticsResponse
        },
    )
    data = json.loads(response.text)

    return data,response.text