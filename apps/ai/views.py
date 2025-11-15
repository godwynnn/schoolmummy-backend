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
        Chat.objects.get(id=generate_id)

    except ObjectDoesNotExist:
        
        return generate_id
    


class IndexView(APIView):
    permission_classes=[AllowAny]
    def post(self,request):
        title=request.data.get('title')
        try:
            generated_id=generate_id()
            chat=Chat.objects.create(id=generated_id,
                                     title=title
                                     )
            return Response({'room_name':chat.id,'status':'success'},status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'status':'failed'},status=status.HTTP_400_BAD_REQUEST)
        

class ChatsView(APIView):
    def get(self,request):
        try:
            chats=Chat.objects.all()
            return Response({'data':ChatSerializer(chats,many=True).data,'status':'success'},status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'room_name':generate_id(),'status':'failed'},status=status.HTTP_400_BAD_REQUEST)
        


class RoomChatsView(APIView):
    def get(self,request,id):
        try:
            chats=Message.objects.filter(chat_instance__chat__id=id)
            serializer=MessageSerializer(chats,many=True).data
            for item in serializer:
                item['sender']=item['role']
                item['message']=item['content']
                del item['role']
                del item['content']
            return Response({'data':serializer,'status':'success'},status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'status':'failed','error':'No data'},status=status.HTTP_404_NOT_FOUND)
        
        