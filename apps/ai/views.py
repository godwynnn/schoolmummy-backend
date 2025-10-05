import uuid
from rest_framework.views import APIView
from .models import *
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

def generate_id():
    generate_id = uuid.uuid4()
    try:
        AllAiChats.objects.get(id=generate_id)

    except ObjectDoesNotExist:

        return generate_id
    


class IndexView(APIView):
    permission_classes=[AllowAny]
    def get(self,request):
        return Response({'room_name':generate_id()},status=status.HTTP_200_OK)