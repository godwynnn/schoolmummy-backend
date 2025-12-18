from pydantic import BaseModel,Field
from google import genai
from django.conf import settings
import json
from typing import List, Literal, Dict, Any
from statistics import mean
from django.http import JsonResponse
import requests

client = genai.Client(api_key=settings.GEMINI_SECRET_KEY)
API_URL = "https://router.huggingface.co/v1/chat/completions"
headers = {
    "Authorization": f"Bearer 0",
}

class Quiz(BaseModel):
    question: str
    options: list[str]
    answer:str

def generate_from_prompt(prompt):
     
        response = client.models.generate_content(
            # model="gemini-2.5-flash",
            model="gemini-2.5-flash-lite",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": list[Quiz]
            },
        )

        try:
            questions = json.loads(response.text)
            
        except json.JSONDecodeError:
            raise ValueError("Gemini returned invalid JSON")

        if not isinstance(questions, list):
            raise ValueError("Expected a list of questions")
        for q in questions:
            yield q  


def send_chat_message(prompt,session_id):
     
        payload={
                "session_id":session_id,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                "model": "moonshotai/Kimi-K2-Thinking:novita"
            }
        response = requests.post(API_URL, headers=headers, json=payload)

        return response.json()




class Insight(BaseModel):
    label: str
    value: str


class DerivedMetrics(BaseModel):
    title: str            # dynamic key
    insight: Insight    # its value
    
class BreakdownItem(BaseModel):
    key: str
    value: str  # or Any if all values are strings/numbers


class Metrics(BaseModel):
    breakdown: list[BreakdownItem]  # JSON string instead of dynamic dict
    derived: list[DerivedMetrics]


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



class Assist(BaseModel):
    text: str
    options: list[str]
    

def ai_assistance(prompt):
    response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": Assist
            },
        )

    data = json.loads(response.text)

    return data,response.text