from django.shortcuts import render
from rest_framework.response import Response
from rest_framework.views import APIView
from google import genai
from django.conf import settings
from rest_framework.permissions import AllowAny,IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework import status
from .serializers import *
from pydantic import BaseModel
import json
from apps.ai.utils import *
from apps.academy.models import Topics
from apps.academy.serializers import TopicSerializer
from .models import *
import math
# Create your views here.


class GetTopicsView(APIView):
    def get(self,request):
        try:
            title=request.data.get('title',None)
            topics=Topics.objects.filter(title__icontains=title)

            if topics.exists():
                return Response({
                    'data': TopicSerializer(topics,many=True).data,
                    'message':'success'
                },status=status.HTTP_200_OK)
            else:
                return Response({
                    'data':[],
                    'message':'no data'
                },status=status.HTTP_404_NOT_FOUND) 
            
        except Exception as e:
            return Response({
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)




class TestData(APIView):
    permission_classes=[AllowAny]
    # authentication_classes=[JWTAuthentication]
    def post(self,request):
        print(request)
        try:
            subject=request.data.get('subject',None)
            class_name=request.data.get('class',None)
            term=request.data.get('term',None)
            test_type=request.data.get('test_type',None)
            duration=request.data.get('duration',None)
            creator=request.data.get('creator',None)
            topics=str(request.data.get('topics',None)).split(',')
            generate_by_ai=request.data.get('generate_by_ai',True)
            description=request.data.get('description',None)
            no_of_options_per_questions=request.data.get('no_of_options_per_questions',1)
            no_of_questions=request.data.get('no_of_questions',1)
            print(len(topics))


            data=[]
            if None in [subject,class_name,term,test_type,duration]:
                return Response({
                    'message':'subject,class,term,test,duration fields can\'t be empty'
                },status=status.HTTP_406_NOT_ACCEPTABLE)
            else:
                test=Test.objects.create(subject=subject,class_name=class_name,
                                            term=term,test_type=test_type,duration=duration,
                                            description=description,no_of_questions=int(no_of_questions)         
                                             )
                if generate_by_ai:

                    
                    
                    if len(topics)>0:
                        i=0
                        # for topic in topics:
                        while i<len(topics):
                            topic=topics[i]
                            
                            existing_topics=list(map(lambda x:x.title,
                                                list(filter(lambda x:  x.title == topic, Topics.objects.all()))))
                            
                            print(existing_topics)
                            if topic not in existing_topics:
                                print('ok')
                                new_topic=Topics.objects.create(
                                    title=topic
                                )

                                test.topics.add(new_topic)                                
                            test.topics.add(Topics.objects.get(title=topic))
                            i+=1
                        test.save()
                        
                        return Response({
                            'message':'Test created',
                            'data':TestSerializer(test).data,
                            'generate_by_ai':generate_by_ai,
                        },status=status.HTTP_200_OK)
                    else:
                        return Response({
                            'message':'Test created',
                            'data':TestSerializer(test).data,
                            'generate_by_ai':generate_by_ai
                        },status=status.HTTP_200_OK)

                else:
                    test.no_of_options_per_questions=int(no_of_options_per_questions)
                    test.save()
                    return Response({
                            'message':'Test created',
                            'data':TestSerializer(test).data,
                            'generate_by_ai':generate_by_ai
                        },status=status.HTTP_200_OK)


                    
            
            
        except Exception as e:
            return Response({
                'message':f"error occured at {e}"
            }, status=status.HTTP_400_BAD_REQUEST)




class CreateQuestionsByAiView(APIView):
    permission_classes = [AllowAny]

    def post(self, request,id):
        try:
            
            test=Test.objects.get(id=id)
            
            data=[]

            if len(test.topics.all())>0:
                ques_per_each=math.ceil(test.no_of_questions/len(test.topics.all()))

                while len(data) <= test.no_of_questions:
                    for topic in test.topics.all():
                        if topic not in [x.topic for x in Question.objects.all()]:
                            prompt=''
                            if test.description not in [None,' ']:
                                prompt=f'Generate {ques_per_each} {test.subject} for {test.class_name} related to {topic.title}, {test.description}'
                                                                               
                                res,raw_reponse=generate_from_prompt(prompt)
                                question=Question.objects.create(
                                    title=res[0]['question'],
                                    answer=res[0]['answer'],
                                    topic=topic,
                                    raw_response=raw_reponse
                                )
                                data.append(QuestionSerializer(question).data)
                            else:
                                print('ok')
                                prompt=f'Generate {ques_per_each} {test.subject} for {test.class_name} related to {topic.title},'
                                                                               
                                res,raw_reponse=generate_from_prompt(prompt)
                                print(res)
                                question=Question.objects.create(
                                    title=res[0]['question'],
                                    answer=res[0]['answer'],
                                    topic=topic,
                                    raw_response=raw_reponse
                                )
                                data.append(QuestionSerializer(question).data)

                        else:
                            data.append(Question.objects.get(topic=topic))

                            
            else:
                prompt=''
                if test.description not in [None,' ']:
                    prompt=f'Generate {test.no_of_questions} {test.subject} questions for {test.class_name}, {test.description}'
                else:
                    prompt=f'Generate {test.no_of_questions} {test.subject} questions for {test.class_name}'
                res,raw_reponse=generate_from_prompt(prompt)



            return Response({
                'data':data
            })
            
        except Exception as e:
            return Response({
                'message':f"error occured at {e}"
            }, status=status.HTTP_400_BAD_REQUEST)


class CreateQuestionView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        pass