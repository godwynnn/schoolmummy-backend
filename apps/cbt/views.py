from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny,IsAuthenticated
from rest_framework import status
from .serializers import *
from apps.ai.utils import *
from apps.academy.models import *
from apps.academy.serializers import TopicSerializer
from apps.student.models import *
from .models import *
import math
from rest_framework_simplejwt.authentication import JWTAuthentication
from .decorators import IsParticipant
from django.utils.decorators import method_decorator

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
                    'error':'no data'
                },status=status.HTTP_404_NOT_FOUND) 
            
        except Exception as e:
            return Response({
                'error':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)




class GetStudentClassroomTestView(APIView):
    def get(self,request,id):
        
        try:
            data=[]
            tests=Test.objects.filter(classroom__id=id)
            for test in tests:
                completed=False
                if request.user in test.classroom.participants.all():
                    submission = Submission.objects.filter(test=test,user=request.user).first()
                    if submission and submission.is_user_submitted:
                        completed = True
                    data.append({'test':TestSerializer(test).data,'completed':completed})
            return Response({
                'data':data,
                'status':'success'
            },status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'status': 'failed', 'error': f'error occured at {e}'}, status=status.HTTP_400_BAD_REQUEST)
            

class TestData(APIView):
    permission_classes=[IsAuthenticated]
    # authentication_classes=[JWTAuthentication]
    def handle_school_students(self,students,test):
        test.invites_only=True
        if students is not None:
            for student in students:
                test.participants.add(student)
            test.save()
        else: pass

    def handle_organization_students(self,emails,test,invites_only):
        test.invites_only=invites_only
        if emails not in [' ',None]:

            students_emails=str(emails).split(',')
            test.email_address=students_emails
            test.save()
        else: pass

            
    
    def get(self,request):
        try:
            q=request.GET.get('q',None)
            
            serializer=[]
            if q in [None,' ']:
                tests=Test.objects.filter(user=request.user)
                # print(tests)
                serializer =TestSerializer(tests,many=True).data
            else:
                tests=Test.objects.get(user=request.user,id=str(q).strip())
                serializer =TestSerializer(tests,many=False).data
            return Response({
                'data':serializer,
                'status':'success'
                
            },status=status.HTTP_200_OK)
        except Test.DoesNotExist:
            return Response({
                'error':f"no data",
                'status':'error'
            }, status=status.HTTP_404_NOT_FOUND)

    
    def post(self,request):
     
        try:
            title=request.data.get('title',None)
            subject_id=request.data.get('subject',None)
            class_id=request.data.get('class',None)
            school_id=request.data.get('school',None)
            academic_cycle=request.data.get('academic_cycle',None)
            test_type=request.data.get('test_type',None)
            duration=request.data.get('duration',0)
            campus_id=request.data.get('campus',None)
            # topics=request.data.get('topics',None)
            # generate_by_ai=request.data.get('generate_by_ai',False)
            description=request.data.get('description',None)
            no_of_options_per_questions=request.data.get('no_of_options_per_questions',4)
            # no_of_questions=request.data.get('numQuestions',1)
            organization_id=request.data.get('organization',None)
            max_age=request.data.get('max_age',None)
            min_age=request.data.get('min_age',None)
            competition_date=request.data.get('competitionDate',None)
            application_deadline=request.data.get('applicationDeadline',None)
            emails=request.data.get('participant_emails',None)
            invites_only=request.data.get('invites_only',False)
            score=int(request.data.get('score',1))



            data=[]
            # if None in [subject_id]:
            #     return Response({
            #         'message':'subject fields can\'t be empty'
            #     },status=status.HTTP_406_NOT_ACCEPTABLE)
            # else:
            
            organization=None
            if organization_id not in [' ',None]:
                organization=Organization.objects.get(id=organization_id)

            school = None
            students=None
            term=None
            type_of_test=None
            class_name=None
            subject=None
            campus=None
            classroom=None
            if class_id not in [' ',None]:
                # school=School.objects.get(id=school_id)
                if None in [class_id,
                            # academic_cycle,
                            # test_type,
                            subject_id
                            ]:
                    return Response({
                        'message':'As a school,  Subject, ClassRoom  fields can\'t be empty'
                    },status=status.HTTP_406_NOT_ACCEPTABLE)
                else:
                    subject=Subject.objects.get(id=subject_id)
                    classroom=Classroom.objects.get(id=class_id)
                    # class_name=SchoolClass.objects.get(id=class_id)
                    # students=list(map(lambda x: x.user,Student.objects.filter(current_class=class_name)))
                    # term=AcademicCycle.objects.get(id=academic_cycle)
                    type_of_test=TestType.objects.get(id=test_type)
                    # campus=Campus.objects.get(id=campus_id)
                
            test=Test.objects.create(
                title=title,
                user=request.user,
                subject=subject,school_class=class_name,classroom=classroom,
                academic_cycle=term,test_type=type_of_test, 
                duration=int(duration),
                campus=campus,
                description=description, organization=organization,
                school=school,max_age=max_age,min_age=min_age,
                competition_date=competition_date,
                application_deadline=application_deadline,
                no_of_options_per_questions=no_of_options_per_questions,
                score=score
                )
            # self.handle_school_students(students=students,test=test)
            self.handle_organization_students(emails=emails,test=test,invites_only=invites_only)
            
            return Response({
                'message':'Test created',
                'data':TestSerializer(test).data,
                # 'generate_by_ai':generate_by_ai,
                'status':'success'
            },status=status.HTTP_200_OK)

            # if generate_by_ai in ['true',True]:
            #     test.no_of_questions=int(no_of_questions)
            #     test.save()
            #     if topics is not None:
            #         topics=str(topics).split(',')
            #         if len(topics)>0:
                        
            #             i=0
            #             # for topic in topics:
            #             while i<len(topics):
            #                 topic=topics[i]
                            
            #                 existing_topics=list(map(lambda x:x.title,
            #                                     list(filter(lambda x:  x.title == topic, Topics.objects.all()))))
                            
            #                 if topic not in existing_topics:
            #                     print('ok')
            #                     new_topic=Topics.objects.create(
            #                         title=topic
            #                     )

            #                     test.topics.add(new_topic)                                
            #                 test.topics.add(Topics.objects.get(title=topic))
            #                 i+=1
            #             test.save()
                        
            #             return Response({
            #                 'message':'Test created',
            #                 'data':TestSerializer(test).data,
            #                 'generate_by_ai':generate_by_ai,
            #                 'status':'success'
            #             },status=status.HTTP_200_OK)
            #     else:
            #         print('ok yes')
            #         Topics.objects.create(title=f'{class_name.name} {subject.name} question')
            #         return Response({
            #             'message':'Test created',
            #             'data':TestSerializer(test).data,
            #             'generate_by_ai':generate_by_ai,
            #             'status':'success'
            #         },status=status.HTTP_200_OK)

            # else:
            #     test.no_of_options_per_questions=int(no_of_options_per_questions)
            #     test.save()
            #     return Response({
            #             'message':'Test created',
            #             'data':TestSerializer(test).data,
            #             'generate_by_ai':False,
            #             'status':'success'
            #         },status=status.HTTP_200_OK)
                


            
        except Exception as e:
            return Response({
                'error':f"error occured at {e}",
                'status':'error'
            }, status=status.HTTP_400_BAD_REQUEST)




class CreateQuestionsByAiView(APIView):
    permission_classes=[IsAuthenticated]
    # authentication_classes=[JWTAuthentication]
    def post(self, request,id):
        # try:
            # generate_by_ai=request.data.get('generate_by_ai',False)
            test=Test.objects.get(id=id)
            
            data=[]
            no_of_questions=request.data.get('numQuestions',1)
            topics=request.data.get('topics',None)
            description=request.data.get('description',None)

            test.no_of_questions=int(no_of_questions)
            if topics is not None:
                topics=str(topics).split(',')
                if len(topics)>0:
                    
                    i=0
                    # for topic in topics:
                    while i<len(topics):
                        topic=topics[i]
                        
                        existing_topics=list(map(lambda x:x.title,
                                            list(filter(lambda x:  x.title == topic, Topics.objects.all()))))
                        
                        if topic not in existing_topics:
                            print('ok')
                            new_topic=Topics.objects.create(
                                title=topic
                            )

                            test.topics.add(new_topic)                                
                        test.topics.add(Topics.objects.get(title__icontains=topic))
                        i+=1
                test.save()

            print(description)
            if len(test.topics.all())>0:
                ques_per_each=math.ceil(test.no_of_questions/len(test.topics.all()))

                while len(data) < test.no_of_questions:

                    for topic in test.topics.all():
                        question_exist=Question.objects.filter(topic=topic)
                        # if topic not in [x.topic for x in Question.objects.all()]:
                        if not question_exist.exists():
                            print('ok')
                            prompt=f'Generate {ques_per_each} {test.subject} question(s) related to {topic.title},'
                            if description not in [None,' ']:
                                prompt+=f', {description}'
                                                                            
                            res,raw_reponse=generate_from_prompt(prompt)
                            for item in res:
                                if len(data) >= test.no_of_questions:
                                    break
                                question=Question.objects.create(
                                    title=item['question'],
                                    answer=item['answer'],
                                    options=item['options'],
                                    topic=topic,
                                    generated_by_ai=True,
                                    # raw_response=raw_reponse
                                )
                                test.questions.add(question)
                                data.append(QuestionSerializer(question).data)
                            

                        else:
                            print('ok')
                            if len(data) >= test.no_of_questions:
                                    break
                            else:
                                questions=Question.objects.filter(topic=topic)
                                for question in questions:
                                    # print(data)
                                    if  str(question.title).strip() not in list(map(lambda x: x['title'],data)):
                                        if len(data) >= test.no_of_questions:
                                                break
                                        test.questions.add(question)
                                        data.append(QuestionSerializer(question).data)
                                    else:
                                        prompt=f'Generate {ques_per_each} {test.subject} question(s) related to {topic.title},'
                                        res,raw_reponse=generate_from_prompt(prompt)
                                        for item in res:
                                            if len(data) >= test.no_of_questions:
                                                break
                                            question=Question.objects.create(
                                                title=item['question'],
                                                answer=item['answer'],
                                                options=item['options'],
                                                topic=topic,
                                                generated_by_ai=True,
                                                # raw_response=raw_reponse
                                            )
                                            test.questions.add(question)
                                            data.append(QuestionSerializer(question).data)
                                    
                    
                test.save()
                                    
                    

            else:
                prompt=f'Generate {test.no_of_questions} {test.subject} question(s)'
                if description not in [None,' ']:
                    prompt+=f', {description}'
                
                res,raw_reponse=generate_from_prompt(prompt)
                print(res)
                
                for item in res:
                    if len(data)<=test.no_of_questions:
                        question=Question.objects.create(
                            title=item['question'],
                            answer=item['answer'],
                            options=item['options'],
                            topic=topic,
                            generated_by_ai=True,
                            # raw_response=raw_reponse
                        )
                        test.questions.add(question)
                        test.save()
                        data.append(QuestionSerializer(question).data)
        
            return Response({
                'data':data,
                'count':len(data),
                'status':'success'
            },status=status.HTTP_200_OK)
            
        # except Exception as e:
        #     return Response({
        #         'error':f"error occured at {e}",
        #         'status':'failed'
        #     }, status=status.HTTP_400_BAD_REQUEST)




class CreateQuestionView(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]
    def put(self, request,id):
        print(request.data)
        try:
            test=Test.objects.get(id=id)


            serializer=QuestionSerializer(data=request.data)
            if serializer.is_valid():
                
                serialized_data=serializer.save()
                
                test.questions.add(serialized_data)
                test.save()
                return Response({
                    'data':QuestionSerializer(serialized_data).data,
                    'status':'success'
                }, status=status.HTTP_200_OK)
        except Test.DoesNotExist:
            return Response({
                'error':'test not found',
                'data':[],
                'status':'error'
            },status=status.HTTP_404_NOT_FOUND)
        except Exception as e:  
            return Response({
                'error':f'error occured at {e}',
                'data':[],
                'status':'error'
            },status=status.HTTP_400_BAD_REQUEST)



class CheckTestView(APIView):
    permission_classes = [IsAuthenticated]
    def  get(self,request,id):
        try:
            submit=Submission.objects.get(test__id=id,user=request.user)

            if submit.countdown > 0:
                return Response({
                    'completed':True
                },status=status.HTTP_200_OK)

            else:
                return Response({
                    'completed':False
                },status=status.HTTP_200_OK)
            

        except Test.DoesNotExist:
            return Response({
                'error':'test not found',
                'data':[]
            },status=status.HTTP_404_NOT_FOUND)
    


class TakeTestView(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]

    @IsParticipant
    def get(self,request,id):
        try:
            test=Test.objects.get(id=id)
            submit,_=Submission.objects.get_or_create(test=test,
                                                      user=request.user,
                                                      )
            

            if submit.is_user_submitted and submit.countdown == 0:
                pass
            elif submit.is_user_submitted and submit.countdown > 0:
                pass
            else:
                if submit.is_auto_submitted:
                    pass
                else:                    
                    submit.countdown=test.duration*60
                    submit.save()
            serializer=TestSerializer(test,many=False).data
            # questions=[]
            # for item in serializer['questions']:
            #     question=QuestionSerializer(Question.objects.get(id=item)).data
            #     question['topic']=TopicSerializer(Topics.objects.get(id=question['topic']),many=False).data
            #     questions.append(question)
            # serializer['questions']=questions
            return Response({
                'data':serializer,
                'submit_data':SubmissionSerializer(submit).data,
                'completed':submit.is_user_submitted,
                'status':'success'
            },status=status.HTTP_200_OK)
        
        except Test.DoesNotExist:
            return Response({
                'error':'test not found',
                'data':[],
                'status':'error'
            },status=status.HTTP_404_NOT_FOUND)
        


    def put(self,request,id):
        # test=Test.objects.get(id=id)
        try:
            
            auto_saved=request.data.get('auto_save',True)
            response=request.data.get('response',None)
            countdown=int(request.data.get('countdown'))
            score=int(request.data.get('score',0))

            try:
                submit,_=Submission.objects.get_or_create(test__id=id,user=request.user)
                
                data=[]
                message=''
                if auto_saved in ['true', True] :
                    # print(request.data)
                    if countdown>0:
                        submit.countdown=countdown
                        submit.response=response
                        submit.is_auto_submitted=True
                        # submit.score=score
                        submit.save()
                        data=SubmissionSerializer(submit).data
                        message='auto saved'
                        

                    else:
                        submit.countdown=countdown
                        submit.response=response
                        submit.score=score
                        submit.mark_submitted()
                        submit.save()
                        data=SubmissionSerializer(submit).data
                        message='saved'
                        auto_saved=False
                    return Response({
                        'data':data,
                        'message':message,
                        'auto_saved':auto_saved
                    },status=status.HTTP_200_OK)
                
                else:
                    submit.countdown=0
                    submit.response=response
                    submit.score=score
                    submit.mark_submitted()
                    submit.save()
                    data=SubmissionSerializer(submit).data
                    message='saved'
                    auto_saved=False
                    return Response({ 'data':data, 'saved':True,'auto_saved':auto_saved},status=status.HTTP_200_OK)

            except Submission.DoesNotExist:
                return Response({
                    'data':[],
                    'error':'not found'
                },status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({'error':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)

        
        

class ApplyForTestView(APIView):

    permission_classes=[IsAuthenticated]
    def put(self,request,id):
        try:
            test=Test.objects.get(id=id)
            if test.organization not in [None, ' ']:
                if timezone.now<test.application_deadline:
                    test.participants.add(request.user)
                    test.save()

                    return Response({
                        'data':TestSerializer(test).data,'status':'success'},status=status.HTTP_201_CREATED)
                else:

                    return Response({
                    'error':'application closed','status':'failed'},status=status.HTTP_403_FORBIDDEN)
            else:
                return Response({
                    'error':'no organization found','status':'failed'},status=status.HTTP_403_FORBIDDEN)


        except Test.DoesNotExist:
            return Response({
                'error':'not found',
                'status':'failed'
            },status=status.HTTP_404_NOT_FOUND)
        


class GetSubmissionDataView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request):

        try:
            user_submitted=request.GET.get('user_submitted',None)

            submitted_data=[]
            if user_submitted not in [' ',None]:
                submitted_data=Submission.objects.filter(user=request.user,is_user_submitted=user_submitted)
            else:
                submitted_data=Submission.objects.filter(user=request.user)

            return Response({
                'data':SubmissionSerializer(submitted_data,many=True).data
            },status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'error':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)



class GetSubmissionDataDetailView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request,id):
        try:
            submit=Submission.objects.get(id=id,user=request.user)
            test=submit.test
            
            serializer=TestSerializer(test,many=False).data
            questions=[]
            for item in serializer['questions']:
                questions.append(QuestionSerializer(Question.objects.get(id=item),many=False).data)
            serializer['questions']=questions
            return Response({
                'data':serializer,
                'submit_data':SubmissionSerializer(submit).data,
                'completed':submit.is_user_submitted
            },status=status.HTTP_200_OK)
        
        
        except Test.DoesNotExist:
            return Response({
                'error':'test not found',
                'data':[]
            },status=status.HTTP_404_NOT_FOUND)
        
        except Submission.DoesNotExist:
            return Response({
                'error':'Submission data not found',
                'data':[]
            },status=status.HTTP_404_NOT_FOUND)


class EditQuestionView(APIView):
    def put(self,request,id):
        question=Question.objects.get(id=id)
        print(request.data)
        serializer=QuestionSerializer(question,data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                'data':serializer.data,
                'status':'success'
                },status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)