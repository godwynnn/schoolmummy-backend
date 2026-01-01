from rest_framework.response import Response
from rest_framework import status
from functools import wraps
from .models import *


def IsParticipant_and_submit_check(view_func):
    def wrapper_func(self,request,*args,**kwargs):
        try:
            
            test=Test.objects.get(id=kwargs['id'])
            

            # if test.invites_only:
            if test.classroom is not None and request.user in test.classroom.participants.all():
                submission,_=Submission.objects.get_or_create(test=test,user=request.user)
                if submission.is_user_submitted:
                    return Response({
                    'error':"Test already submitted",
                    'status':'error'
                },status=status.HTTP_200_OK)
                else:
                    print(kwargs)
                    return view_func(self,request,*args,**kwargs)

            elif test.school_class in list(map(lambda x: x.school_class,request.user.student_class_profile.all())):    
                submission,_=Submission.objects.get_or_create(test=test,user=request.user)
                if submission.is_user_submitted:
                    return Response({
                    'error':"Test already submitted",
                    'status':'error'
                },status=status.HTTP_200_OK)
                else:
                    print(kwargs)
                    return view_func(self,request,*args,**kwargs)
            else:
                return Response({
                    'error':"you're not a participant of this test",
                    'status':'error'
                },status=status.HTTP_200_OK)
            
            # else:
            #     return view_func(self,request,*args,**kwargs)


        except Test.DoesNotExist:
            return Response({
                'error':'data not found',
                'status':'failed'
            },status=status.HTTP_404_NOT_FOUND)
    
    return wrapper_func
