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


def getAllComments(status_id):
    comments = CommentSerializer(Comment.objects.filter(status__id=status_id).order_by('-pk'),many=True).data
    return comments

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
    

    
class GetStatus(APIView):

    def get(self, request):
        try:
            serialized_status = StatusSerializer(Status.objects.get(id=request.GET.get('id')),many=False).data
        except ObjectDoesNotExist:
            return Response({'status':'success','current_status':False},status=status.HTTP_200_OK)
        return Response({'status':'success','current_status':serialized_status},status=status.HTTP_200_OK)
    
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
    


class CommentsView(APIView):

    def get(self,request):
        return Response({'status':'success','comments':getAllComments(request.GET.get('status_id'))},status=status.HTTP_200_OK)

    def post(self,request):
        request.data['user'] = request.user.pk
        comment = CommentSerializer(data=request.data)
        if comment.is_valid():
            comment = comment.save()
            return Response({'status':'success','comments':getAllComments(comment.status.uuid)},status=status.HTTP_200_OK)
        


class RepliesView(APIView):

    def get(self,request):
        return Response({'status':'success','replies':getAllComments(request.GET.get('comment_id'))},status=status.HTTP_200_OK)

    def post(self,request):
        request.data['user'] = request.user.pk
        reply = ReplySerializer(data=request.data)
        if reply.is_valid():
            reply = reply.save()
            return Response({'status':'success','comments':getAllComments(reply.status.uuid)},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':str(reply.errors)},status=status.HTTP_400_BAD_REQUEST)
  

class React(APIView):

    def post(self,request):
        status_id = request.data['status_id']
        content_type = request.data['content_type']
        action = request.data['action']
        content_id = request.data['content_id']
        try:
            if content_type == 'status':
                content_instance = Status.objects.get(id = status_id)
            elif content_type == 'comment':
                content_instance = Comment.objects.get(uuid=content_id, status=status_id)
            elif content_type == 'reply':
                content_instance = Reply.objects.get(uuid=content_id, status=status_id)
            if action == 'like':
                if request.user not in content_instance.liked_by.all():
                    content_instance.liked_by.add(request.user)
            elif action == 'unlike':
                if request.user in content_instance.liked_by.all():
                    content_instance.liked_by.remove(request.user)
            return Response({'status':'success'},status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'status':'error','error':'Unknown error. Try again later'},status=status.HTTP_400_BAD_REQUEST)

class View(APIView):

    def post(self,request):
        status_id = request.data['status_id']
        content_type = request.data['content_type']
        try:
            if content_type == 'status':
                content_instance = Status.objects.get(id = status_id)
            elif content_type == 'comment':
                content_id = request.data['content_id']
                content_instance = Comment.objects.get(uuid=content_id, status=status_id)

            if request.user in content_instance.viewed_by.all():
                pass
            else:
                content_instance.viewed_by.add(request.user)

            return Response({'status':'success'},status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'status':'error','error':'Unknown error. Try again later'},status=status.HTTP_400_BAD_REQUEST)

