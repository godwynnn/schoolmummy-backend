import uuid
from rest_framework.views import APIView
from .models import *
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from .serializers import *

def generate_id():
    generate_id = uuid.uuid4()
    try:
        AllAiChats.objects.get(id=generate_id)

    except ObjectDoesNotExist:

        return generate_id
    


class IndexView(APIView):
    permission_classes=[AllowAny]
    def get(self,request):
        try:

            return Response({'room_name':generate_id(),'status':'success'},status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'room_name':generate_id(),'status':'failed'},status=status.HTTP_400_BAD_REQUEST)
        

class ChatsView(APIView):
    def get(self,request):
        try:
            chats=AllAiChats.objects.all()
            return Response({'data':AllChatSerializer(chats,many=True).data,'status':'success'},status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'room_name':generate_id(),'status':'failed'},status=status.HTTP_400_BAD_REQUEST)
        