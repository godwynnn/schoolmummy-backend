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
            chat = Chat.objects.create(id=generated_id,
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
        caption = request.data.get('caption')
        data = request.data.get('data')

        try:
            prompt = f"""
                    {caption}: {data}
                    AnalyticsResponse(
                        comment=str,
                        metrics=Metrics(
                            breakdown=dict,
                            derived=DerivedMetrics(
                                top_performer=Insight,
                                lowest_share=Insight,
                                average_share=Insight,
                                spread=Insight,
                                concentration=Insight,
                                dominance=Insight
                            )
                        )
                    )

                    Rules:
                    - Detect the domain automatically (student, revenue, fitness, etc.).
                    - Generate context-aware keys and labels for derived metrics.
                    - Include numbers and % in values where relevant.
                    - Only produce JSON; do NOT add extra fields like highlights or summaries.
                    """
            res, raw_reponse = generate_Analytics_report(prompt)

            return Response({
                'data': res,
                'status':'success'
            }, status=status.HTTP_200_OK)


        except Exception as e:
            return Response({'status': 'failed', 'error': f'error occured at {e}'}, status=status.HTTP_400_BAD_REQUEST)
