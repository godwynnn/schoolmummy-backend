from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny,IsAuthenticated
from rest_framework import status
from .serializers import *
from apps.ai.utils import *
from apps.academy.models import *
from apps.academy.serializers import TopicSerializer
from .models import *
import math
from rest_framework_simplejwt.authentication import JWTAuthentication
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
    permission_classes=[IsAuthenticated]

    def get(self,request):
        try:
            tests=Test.objects.filter(user=request.user)
            return Response({
                'data':TestSerializer(tests,many=True).data,
                
            },status=status.HTTP_200_OK)
        except Test.DoesNotExist:
            return Response({
                'message':f"no data"
            }, status=status.HTTP_404_NOT_FOUND)

    
    def post(self,request):
     
        try:
            subject_id=request.data.get('subject',None)
            class_id=request.data.get('class',None)
            school_id=request.data.get('school',None)
            term=request.data.get('term',None)
            test_type=request.data.get('test_type',None)
            minute=request.data.get('min_duration',0)
            hour=request.data.get('hr_duration',0)
            creator=request.data.get('creator',None)
            topics=request.data.get('topics',None)
            generate_by_ai=request.data.get('generate_by_ai',False)
            description=request.data.get('description',None)
            no_of_options_per_questions=request.data.get('no_of_options_per_questions',1)
            no_of_questions=request.data.get('no_of_questions',1)
            organization_id=request.data.get('organization')
            max_age=request.data.get('max_age')
            min_age=request.data.get('min_age')
            competition_date=request.data.get('competition_date')
            application_deadline=request.data.get('application_deadline')



            data=[]
            if None in [subject_id,class_id,term,test_type]:
                return Response({
                    'message':'subject,class,term,test fields can\'t be empty'
                },status=status.HTTP_406_NOT_ACCEPTABLE)
            else:
                subject=Subject.objects.get(id=subject_id)
                class_name=SchoolClass.objects.get(id=class_id)
                
                # term=Term.objects.get(id=term_id)

                organization=None
                if organization_id not in [' ',None]:
                    organization=Organization.objects.get(id=organization_id)

                school = None
                if school not in [' ',None]:
                    school=School.objects.get(id=school_id)


                
                test=Test.objects.create(
                    user=request.user,
                    subject=subject,school_class=class_name,
                                            term=term,test_type=test_type,minute=minute,hour=hour,
                                            description=description, organization=organization,
                                            school=school,max_age=max_age,min_age=min_age
                                             )
                if generate_by_ai in ['true',True]:
                    test.no_of_questions=int(no_of_questions)
                    test.save()
                    if topics is not None:
                        topics=str(topics).split(',')
                        if len(topics)>0:
                            
                            i=0
                            # for topic in topics:
                            while i<len(topics):
                                topic=topics[i]
                                
                                existing_topics=list(map(lambda x:x.title,
                                                    list(filter(lambda x:  x.title == topic, Topics.objects.all()))))
                                
                                # print(existing_topics)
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
                        print('ok yes')
                        Topics.objects.create(title=f'{class_name.name} {subject.name} question')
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
                            'generate_by_ai':False
                        },status=status.HTTP_200_OK)


                    
            
            
        except Exception as e:
            return Response({
                'message':f"error occured at {e}"
            }, status=status.HTTP_400_BAD_REQUEST)




class CreateQuestionsByAiView(APIView):
    permission_classes=[IsAuthenticated]
    def post(self, request,id):
        try:
            
            test=Test.objects.get(id=id)
            
            data=[]

            if len(test.topics.all())>0:
                ques_per_each=math.ceil(test.no_of_questions/len(test.topics.all()))

                while len(data) < test.no_of_questions:
                    
                    
                    for topic in test.topics.all():
                        question_exist=Question.objects.filter(topic=topic)
                        # if topic not in [x.topic for x in Question.objects.all()]:
                        if not question_exist.exists():
                            prompt=f'Generate {ques_per_each} {test.subject} for {test.school_class.name} related to {topic.title},'
                            if test.description not in [None,' ']:
                                prompt+=f', {test.description}'
                                                                            
                            res,raw_reponse=generate_from_prompt(prompt)
                            for item in res:
                                if len(data) >= test.no_of_questions:
                                    break
                                question=Question.objects.create(
                                    title=item['question'],
                                    answer=item['answer'],
                                    options=item['options'],
                                    topic=topic,
                                    # raw_response=raw_reponse
                                )
                                data.append(QuestionSerializer(question).data)
                            

                        else:
                            # print(topic.title)
                            if len(data) >= test.no_of_questions:
                                    break
                            data.extend(QuestionSerializer(Question.objects.filter(topic=topic),many=True).data)
                            continue
                    

            else:
                prompt=f'Generate {test.no_of_questions} {test.subject} questions for {test.school_class.name}'
                if test.description not in [None,' ']:
                    prompt+=f', {test.description}'
                
                res,raw_reponse=generate_from_prompt(prompt)
                print(res)
                
                for item in res:
                    if len(data)<=test.no_of_questions:
                        question=Question.objects.create(
                            title=item['question'],
                            answer=item['answer'],
                            options=item['options'],
                            topic=topic,
                            # raw_response=raw_reponse
                        )
                        data.append(QuestionSerializer(question).data)
        



            return Response({
                'data':data,
                'count':len(data)
            },status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'message':f"error occured at {e}"
            }, status=status.HTTP_400_BAD_REQUEST)


class CreateQuestionView(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes=[JWTAuthentication]
    def post(self, request,id):
        try:
            test=Test.objects.get(id=id)


            serializer=QuestionSerializer(data=request.data)
            if serializer.is_valid():
                
                serialized_data=serializer.save()
                
                test.questions.add(serialized_data)
                test.save()
                return Response({
                    'data':QuestionSerializer(serialized_data).data
                }, status=status.HTTP_200_OK)
        except Test.DoesNotExist:
            return Response({
                'message':'test not found',
                'data':[]
            },status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'message':f'error occured at {e}',
                'data':[]
            },status=status.HTTP_400_BAD_REQUEST)




class TakeTestView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self,request,id):
        try:
            test=Test.objects.get(id=id)
            submit,_=Submission.objects.get_or_create(test=test,user=request.user)

            if not submit.is_user_submitted:
                serializer=TestSerializer(test,many=False).data
                questions=[]
                for item in serializer['questions']:
                    questions.append(QuestionSerializer(Question.objects.get(id=item),many=False).data)
                serializer['questions']=questions
            return Response({
                'data':serializer,
                'submit_data':SubmissionSerializer(submit).data,
                'submitted':submit.is_user_submitted
            },status=status.HTTP_200_OK)
        
        except Test.DoesNotExist:
            return Response({
                'message':'test not found',
                'data':[]
            },status=status.HTTP_404_NOT_FOUND)
        


    def post(self,request,id):
        try:
            data=request.data
            auto_saved=data.get('auto_save',False),
            response=data.get('response',None)

            try:
                submit=Submission.objects.get(id=id,user=request.user)

                data=[]
                message=''
                # auto_saved=True
                if auto_saved in ['true', True] :
                    if timezone.now() < (datetime.timedelta(minutes=self.test.minute,
                                                        hours=self.test.hour)+self.date_time_started):
                        submit.response=response
                        submit.save()
                        data=SubmissionSerializer(submit).data
                        message='auto saved'
                        

                    else:
                        submit.response=response
                        submit.mark_submitted()
                        data=SubmissionSerializer(submit).data
                        message='saved'
                        auto_saved=False
                    return Response({
                        'data':data,
                        'message':message,
                        'auto_saved':auto_saved
                    },status=status.HTTP_200_OK)
                
                else:
                    submit.response=response
                    submit.mark_submitted()
                    data=SubmissionSerializer(submit).data
                    message='saved'
                    auto_saved=False
                    return Response({ 'data':data, 'message':message,'auto_saved':auto_saved},status=status.HTTP_200_OK)

            except Submission.DoesNotExist:
                return Response({
                    'data':[],
                    'message':'not found'
                },status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)

        
        

