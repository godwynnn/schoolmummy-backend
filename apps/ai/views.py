import uuid
from apps.student.models import StudentSchoolProfile
from rest_framework.views import APIView

from django.utils import timezone

from .models import DailyTokenUsage, MonthlyTokenUsage
from .models import *
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from .serializers import *
from .paginator import CustomPagination
from .utils import *
import requests

# client = InferenceClient(
#     # api_key=os.environ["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"],

#     api_key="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",
# )

API_URL = "https://router.huggingface.co/v1/chat/completions"
headers = {
    "Authorization": f"Bearer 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",
}


def generate_id():
    generate_id = uuid.uuid4()
    try:
        Chat.objects.get(id=generate_id)

    except ObjectDoesNotExist:

        return generate_id




class TokenUsageSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = timezone.now().date()
        now = timezone.now()

        daily = DailyTokenUsage.objects.filter(
            user=request.user,
            date=today,
        ).first()

        monthly = MonthlyTokenUsage.objects.filter(
            user=request.user,
            year=now.year,
            month=now.month,
        ).first()

        return Response({
            "status": "success",
            "data": {
                "daily": {
                    "prompt_tokens": daily.prompt_tokens if daily else 0,
                    "completion_tokens": daily.completion_tokens if daily else 0,
                    "total_tokens": daily.total_tokens if daily else 0,
                    "date": str(today),
                },
                "monthly": {
                    "prompt_tokens": monthly.prompt_tokens if monthly else 0,
                    "completion_tokens": monthly.completion_tokens if monthly else 0,
                    "total_tokens": monthly.total_tokens if monthly else 0,
                    "month": f"{now.year}-{now.month}",
                },
            },
        })
class IndexView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        title = request.data.get('title')
        try:
            generated_id = generate_id()
            chat = Chat.objects.create(
                                        user=request.user,
                                        id=generated_id,
                                       title=title
                                       )
            return Response({'id': chat.id, 'title': chat.title, 'status': 'success'}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'status': 'failed'}, status=status.HTTP_400_BAD_REQUEST)


class ChatsView(APIView):

    def get(self, request):
        q = request.GET.get('q', None)

        paginator = CustomPagination()
        try:

            chats = Chat.objects.all()
            if q is not None:
                chats = Chat.objects.filter(title__icontains=q)

            result = paginator.paginate_queryset(
                queryset=chats, request=request)

            return Response({'data': ChatSerializer(result, many=True).data, 'status': 'success'}, status=status.HTTP_200_OK)

        except ObjectDoesNotExist:
            return Response({'status': 'failed', 'error': 'No Data'}, status=status.HTTP_204_NO_CONTENT)

        except Exception as e:
            return Response({'status': 'failed', 'error': f'error occured at {e}'}, status=status.HTTP_400_BAD_REQUEST)


class RoomChatsView(APIView):
    def get(self, request, id):
        try:
            chats = Message.objects.filter(chat_instance__chat__id=id)
            serializer = MessageSerializer(chats, many=True).data
            for item in serializer:
                item['sender'] = item['role']
                item['message'] = item['content']
                del item['role']
                del item['content']
            return Response({'data': serializer, 'status': 'success'}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'status': 'failed', 'error': 'No data'}, status=status.HTTP_404_NOT_FOUND)


class AIPerformanceReportView(APIView):
    def post(self, request):
        sender = str(request.data['sender'])
        data = request.data['data']

        try:
            condition = f"write the comment as if you're speaking to a {sender}"

            prompt = f"""
    You are an elite analytics engine.

    Analyze the following raw data (do NOT preprocess or aggregate unless explicitly instructed):
    {data}

    Rules:
    - {condition}
    - Automatically detect the analysis domain (student performance, revenue, fitness, etc.)
    - Use one natural, encouraging, context-perfect sentence for the comment and include a recommendation where necessary
    - Return only valid JSON — no markdown, no explanations

    STRICT OUTPUT SCHEMA (must follow exactly):

    {{
    "comment": string,
    "metrics": {{
        "breakdown": [
        {{
            "subject": string,
            "value": number
        }}
        ],
        "derived": [
        {{
            "title": string,
            "insight": {{
            "label": string,
            "value": string
            }}
        }}
        ]
    }}
    }}

    CRITICAL CONSTRAINTS:
    - "breakdown" MUST be optimized for direct bar chart plotting
    - Each breakdown item represents ONE subject/category only
    - "value" in breakdown MUST be a numeric percentage (do NOT include the % sign)
    - Individual breakdown values should be percentages of 100 obtained from the data
    - Do NOT use descriptive keys like "Overall Exam Contribution"
    - Do NOT nest objects inside breakdown items
    - "derived.insight.value" MUST include numeric values and % where relevant
    - Never add extra fields (e.g. highlights, summaries, notes)

    Return ONLY the JSON object.
    """

            res, raw_response = generate_analytics_report(prompt, request.user)

            return Response(
                {
                    "data": res,
                    "status": "success",
                },
                status=status.HTTP_200_OK,
            )


        except Exception as e:
            return Response({'status': 'failed', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
            

class AISchoolReportOverview(APIView):
    def post(self, request):
        sender = str(request.data['sender'])
        data = request.data['data']
        school_id = request.data['school_id']
        student_id = request.data['student_id']

        try:
            condition = f"write the comment as if you're speaking to a {sender}"

            prompt = f"""
    You are an elite analytics engine.

    Analyze the following raw data (do NOT preprocess or aggregate unless explicitly instructed):
    {data}

    Rules:
    - {condition}
    - Automatically detect the analysis domain (student performance, revenue, fitness, etc.)
    - Use one natural, encouraging, context-perfect sentence for the comment and include a recommendation where necessary
    - Return only valid JSON — no markdown, no explanations

    STRICT OUTPUT SCHEMA (must follow exactly):

    {{
    "comment": string,
    "metrics": {{
        "breakdown": [
        {{
            "subject": string,
            "value": number
        }}
        ],
        "derived": [
        {{
            "title": string,
            "insight": {{
            "label": string,
            "value": string
            }}
        }}
        ]
    }}
    }}

    CRITICAL CONSTRAINTS:
    - "breakdown" MUST be optimized for direct bar chart plotting
    - Each breakdown item represents ONE subject/category only
    - "value" in breakdown MUST be a numeric percentage (do NOT include the % sign)
    - Individual breakdown values should be percentages of 100 obtained from the data
    - Do NOT use descriptive keys like "Overall Exam Contribution"
    - Do NOT nest objects inside breakdown items
    - "derived.insight.value" MUST include numeric values and % where relevant
    - Never add extra fields (e.g. highlights, summaries, notes)

    Return ONLY the JSON object.
    """

            res, raw_response = generate_analytics_report(prompt, request.user)
            student_school_profile = StudentSchoolProfile.objects.get(school = school_id, user = student_id)
            student_school_profile.ai_review = res
            student_school_profile.save()
            return Response(
                {
                    "data": res,
                    "status": "success",
                },
                status=status.HTTP_200_OK,
            )


        except Exception as e:
            return Response({'status': 'failed', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
            


class GenerateWithAI(APIView):
    permission_classes=[AllowAny]
    def get(self,request):
        payload={
                "messages": [
                    {
                        "role": "user",
                        "content": "What is the capital of France?"
                    }
                ],
                "model": "moonshotai/Kimi-K2-Thinking:novita"
            }
        response = requests.post(API_URL, headers=headers, json=payload)

        return Response({'data':response.json()})
    


class AiAssistanceView(APIView):
    def post(self,request):
        text=request.data.get('prompt')
        try:
            prompt= f'{text}. Write not more than 200 words. You can insert paragraphs with new line character'
            res, raw_reponse=ai_assistance(prompt, request.user)
            return Response({
                'data': res,
                'status':'success'
            }, status=status.HTTP_200_OK)


        except Exception as e:
            return Response({'status': 'failed', 'error': f'error occured at {e}'}, status=status.HTTP_400_BAD_REQUEST)
            
