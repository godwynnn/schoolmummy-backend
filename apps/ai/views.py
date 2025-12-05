import uuid
from rest_framework.views import APIView
from .models import *
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from .serializers import *
from .paginator import CustomPagination
from .utils import *
import os
from huggingface_hub import InferenceClient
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
        sender = str(request.data.get('sender'))
        data = request.data.get('data')

        try:
            condition= f'write the comment as if you\'re  speaking to a {sender}'
            # if sender.lower() in ['teacher','supervisor','manager']:
            #     condition = 'write the comment as if you\'re  speaking to a supervisor,teacher or manager'
            prompt = f"""
                    You are an elite analytics engine.

                        Analyze this data {data}

                        Rules:
                        - {condition}
                        - For comment use one natural, encouraging, context-perfect sentence and also make recommendation where necessary
                        - Choose smart, context-aware keys and labels
                        - breakdown Value must be in percentages (%)
                        - Insight Value must include the number + % where relevant
                        - Detect domain automatically (student, revenue, fitness, etc.)
                        - Never add extra fields like "highlight"

                        Return only the JSON. Nothing else.
                    """
            res, raw_reponse = generate_Analytics_report(prompt)

            return Response({
                'data': res,
                'status':'success'
            }, status=status.HTTP_200_OK)


        except Exception as e:
            return Response({'status': 'failed', 'error': f'error occured at {e}'}, status=status.HTTP_400_BAD_REQUEST)
            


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
        print(text)
        try:
            prompt= f'Give a suggestion or re-phrase this {text}'
            res, raw_reponse=ai_assistance(prompt)
            print(res)

            return Response({
                'data': res,
                'status':'success'
            }, status=status.HTTP_200_OK)


        except Exception as e:
            return Response({'status': 'failed', 'error': f'error occured at {e}'}, status=status.HTTP_400_BAD_REQUEST)
            
