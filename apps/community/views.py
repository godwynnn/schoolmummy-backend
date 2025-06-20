import threading
from rest_framework.views import APIView,status
from rest_framework.response import Response
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.permissions import IsAuthenticated,AllowAny

from apps.community.serializer import CommentSerializer, ReplySerializer, StatusSerializer
from .models import *
from apps.job.serializer import JobApplicationSerializer, JobSerializer, TeacherSerializer
from django.conf import settings
from django.template.loader import render_to_string


class AllStatuses(APIView):
    parser_classes = ()
    authentication_classes = ()
    def get(self, request):
        statuses = StatusSerializer(Status.objects.all().order_by('-pk'),many=True).data
        return Response({'status':'success','statuses':statuses},status=status.HTTP_200_OK)
    
class UserAllStatuses(APIView):

    def get(self, request):
        statuses = StatusSerializer(Status.objects.all().order_by('-pk'),many=True).data
        return Response({'status':'success','statuses':statuses},status=status.HTTP_200_OK)
    

    
class Statuses(APIView):

    def get(self, request):
        statuses = StatusSerializer(Status.objects.all().order_by('-pk'),many=True).data
        return Response({'status':'success','statuses':statuses},status=status.HTTP_200_OK)
    
    def post(self,request):
        request.data['user']= request.user.pk
        serialized_status = StatusSerializer(data=request.data)
        if serialized_status.is_valid():
            status_instance = serialized_status.save()
            try:
                space_id = request.data['space_id']
                space = Space.objects.get(id=space_id)
                space.statuses.add(status_instance)
            except KeyError:
                pass
            statuses = StatusSerializer(Status.objects.all().order_by('-pk'),many=True).data
            return Response({'status':'success','statuses':statuses},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':str(serialized_status.errors)},status=status.HTTP_200_OK)
    
def getAllComments(status_uuid):
    comments = CommentSerializer(Comment.objects.filter(status__uuid=status_uuid).order_by('-pk'),many=True).data
    return comments


class CommentsView(APIView):

    def get(self,request):
        return Response({'status':'success','comments':getAllComments(request.GET.get('status_uuid'))},status=status.HTTP_200_OK)

    def post(self,request):
        request.data['user'] = request.user.pk
        comment = CommentSerializer(data=request.data)
        if comment.is_valid():
            comment = comment.save()
            return Response({'status':'success','comments':getAllComments(comment.status.uuid)},status=status.HTTP_200_OK)
        


class RepliesView(APIView):

    def get(self,request):
        return Response({'status':'success','replies':getAllComments(request.GET.get('comment_uuid'))},status=status.HTTP_200_OK)

    def post(self,request):
        request.data['user'] = request.user.pk
        reply = ReplySerializer(data=request.data)
        if reply.is_valid():
            reply = reply.save()
            return Response({'status':'success','comments':getAllComments(reply.status.uuid)},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':str(reply.errors)},status=status.HTTP_400_BAD_REQUEST)
  

