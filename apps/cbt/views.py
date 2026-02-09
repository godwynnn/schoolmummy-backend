from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from .serializers import *
from apps.ai.utils import *
from apps.academy.models import *
from apps.academy.serializers import TopicSerializer
from apps.student.models import *
from .models import *
import math
# Create your views here.



def recordTestResult(user,submission:Submission):
    if submission.test.school_class and submission.test.test_type.is_graded and submission.test.test_type.show_on_report:
        scoreInstance, _ = Score.objects.get_or_create(
            user=submission.user,
            school=submission.test.school,
            subject=submission.test.subject,
            campus=submission.test.campus,
            academic_cycle=submission.test.academic_cycle,
            school_class=submission.test.school_class,
        )
        scores = scoreInstance.scores or {}
        scores[submission.test.test_type.code] = submission.score
        scoreInstance.scores = scores
        scoreInstance.save()

        report, _ = Report.objects.get_or_create(
            user=submission.user,
            campus=submission.test.campus,
            school=submission.test.school,
            academic_cycle=submission.test.academic_cycle,
            school_class=submission.test.school_class,
        )

        report.scores.add(scoreInstance)
class GetTopicsView(APIView):
    def get(self, request):
        try:
            title = request.data.get('title', None)
            topics = Topics.objects.filter(title__icontains=title)

            if topics.exists():
                return Response({
                    'data': TopicSerializer(topics, many=True).data,
                    'message': 'success'
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'data': [],
                    'error': 'no data'
                }, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({
                'error': f'error occured at {e}'
            }, status=status.HTTP_400_BAD_REQUEST)


class GetStudentClassroomTestView(APIView):
    def get(self, request, id):

        try:
            data = []
            tests = Test.objects.filter(classroom__id=id)
            for test in tests:
                completed = False
                if request.user in test.classroom.participants.all():
                    submission = Submission.objects.filter(
                        test=test, user=request.user).first()
                    if submission and submission.is_user_submitted:
                        completed = True
                    data.append({'test': TestSerializer(
                        test).data, 'completed': completed})
            return Response({
                'data': data,
                'status': 'success'
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'status': 'failed', 'error': f'error occured at {e}'}, status=status.HTTP_400_BAD_REQUEST)


class TestData(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]

    def handle_school_students(self, students, test):
        test.invites_only = True
        if students is not None:
            for student in students:
                test.participants.add(student)
            test.save()
        else:
            pass

    def get(self, request):
        try:
            q = request.GET.get('q', None)

            serializer = []
            if q in [None, ' ']:
                tests = Test.objects.filter(user=request.user)
                # print(tests)
                serializer = TestSerializer(tests, many=True).data
            else:
                tests = Test.objects.get(user=request.user, id=str(q).strip())
                serializer = TestSerializer(tests, many=False).data
            return Response({
                'data': serializer,
                'status': 'success'

            }, status=status.HTTP_200_OK)
        except Test.DoesNotExist:
            return Response({
                'error': f"no data",
                'status': 'error'
            }, status=status.HTTP_404_NOT_FOUND)

    def post(self, request):

        try:

            test = TestSerializer(data=request.data, partial=True)
            if test.is_valid():
                test = test.save(user=request.user)
                # self.handle_organization_students(emails=emails,test=test,invites_only=invites_only)
                return Response({
                    'message': 'Test created',
                    'data': TestSerializer(test).data,
                    # 'generate_by_ai':generate_by_ai,
                    'status': 'success'
                }, status=status.HTTP_200_OK)
            else:

                return Response({
                    'error': f"error occured at {e}",
                    'status': 'error'
                }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                'error': f"error occured at {e}",
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)


class TestQuestions(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]

    def get(self, request):
        try:
            test = Test.objects.get(id=request.GET.get('test_id'))
            serializer = QuestionSerializer(test.questions, many=True).data
            return Response({
                'data': serializer,
                'status': 'success'
            }, status=status.HTTP_200_OK)
        except Test.DoesNotExist:
            return Response({
                'error': f"Test not found",
                'status': 'error'
            }, status=status.HTTP_404_NOT_FOUND)


class SchoolTest(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]

    def get(self, request):
        try:
            test = Test.objects.get(id=request.GET.get('test_id'), school=request.GET.get(
                'school_id'), school_class=request.GET.get('school_class_id'))
            serializer = TestSerializer(test).data
            return Response({
                'data': serializer,
                'status': 'success'
            }, status=status.HTTP_200_OK)
        except Test.DoesNotExist:
            return Response({
                'error': f"Test not found",
                'status': 'error'
            }, status=status.HTTP_404_NOT_FOUND)


class TestSubmissions(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]

    def get(self, request):
        try:
            test = Test.objects.get(id=request.GET.get('test_id'))
            serializer = SubmissionSerializer(
                Submission.objects.filter(test=test.id), many=True).data
            return Response({
                'data': serializer,
                'status': 'success'
            }, status=status.HTTP_200_OK)
        except Test.DoesNotExist:
            return Response({
                'error': f"Test not found",
                'status': 'error'
            }, status=status.HTTP_404_NOT_FOUND)


class CreateQuestionsByAiView(APIView):
    permission_classes = [IsAuthenticated]

    def get_or_create_topics(self, topics_raw):
        if not topics_raw:
            return []

        titles = [t.strip() for t in str(topics_raw).split(',') if t.strip()]
        lowered = [t.lower() for t in titles]

        # Fetch existing topics in one query
        existing = Topics.objects.filter(title__in=titles)

        existing_map = {t.title.lower(): t for t in existing}
        new_objs = []

        for title in titles:
            if title.lower() not in existing_map:
                new_objs.append(Topics(title=title))

        # Bulk create missing topics
        if new_objs:
            Topics.objects.bulk_create(new_objs)

        # Fetch all again in one query
        return list(Topics.objects.filter(title__in=titles))

    def generate_questions_by_topics(self, request, test, description, num_questions ):
        """Generate or fetch questions for each topic (optimized for speed)."""

        data = []
        topics = list(test.topics.all())
        per_topic = math.ceil(int(num_questions) / len(topics))
        print('inside topics ', per_topic)

        # Use a set to avoid duplicate JSON comparisons
        seen_questions = set()

        while len(data) < num_questions:

            for topic in topics:
                if len(data) >= num_questions:
                    break

                existing = list(Question.objects.filter(topic=topic))

                if existing:
                    # Reuse existing questions
                    for question in existing:
                        if len(data) >= num_questions:
                            break

                        serialized = QuestionSerializer(question).data
                        key = serialized["title"]

                        if key not in seen_questions:
                            seen_questions.add(key)
                            test.questions.add(question)
                            data.append(serialized)

                else:
                    # Generate new questions for this topic
                    prompt = self.build_prompt(
                        per_topic, test.subject, topic.title, description
                    )

                    remaining = num_questions - len(data)
                    allowed = min(per_topic, remaining)
                    to_create = []
                    for generated in generate_from_prompt(prompt, request.user):
                        if len(to_create) >= allowed:
                            break

                        to_create.append(
                            Question(
                                title=generated['question'],
                                answer=generated['answer'],
                                options=generated['options'],
                                explanation=generated['explanation'],
                                topic=topic,
                                generated_by_ai=True
                            )
                        )

                    # Bulk-create for speed
                    created = Question.objects.bulk_create(to_create)

                    for q in created:
                        serialized = QuestionSerializer(q).data
                        seen_questions.add(serialized["title"])
                        test.questions.add(q)
                        data.append(serialized)

        test.save()
        print('data ', data)
        return data, len(data)

    def generate_questions_without_topics(self, request, test, description, num_questions):
        print('no topics')
        data = []
        prompt = self.build_prompt(
            num_questions, test.subject, None, description)
        to_create = []
        for generated in generate_from_prompt(prompt, request.user):
            if len(to_create) >= num_questions:
                break
            to_create.append(
                Question(
                    title=generated['question'],
                    answer=generated['answer'],
                    options=generated['options'],
                    explanation=generated['explanation'],
                    topic=None,
                    generated_by_ai=True
                )
            )

        created = Question.objects.bulk_create(to_create)

        data = []
        for q in created:
            test.questions.add(q)
            data.append(QuestionSerializer(q).data)

        test.save()
        return data, len(data)

    def build_prompt(self, count, subject, topic_title=None, description=None):
        """Build the AI prompt string."""
        prompt = f"Generate {count} {subject} question(s)"
        if topic_title:
            prompt += f" related to {topic_title}"
        if description and description.strip():
            prompt += f", {description}"
        return prompt + "attach calculation where necessary, also make a brief explantion for the questions answer with less than 300 words"

    def post(self, request, id):
        test = (Test.objects.prefetch_related(
            "topics", "questions").get(id=id))
        print(test)

        num_questions = int(request.data.get('numQuestions', 1))
        topics_raw = request.data.get('topics')
        description = request.data.get('description') or test.description
        # test.no_of_questions = num_questions

        # with transaction.atomic():
        #  Process Topics
        topics = self.get_or_create_topics(topics_raw)
        if topics:
            test.topics.set(topics)
        test.save()

        # data = []

        if test.topics.exists():
            gen, length = self.generate_questions_by_topics(request,
                test, description, num_questions )
        else:
            gen, length = self.generate_questions_without_topics( request,
                test, description, num_questions)

        return Response({
            'data': gen,
            'count': length,
            'status': 'success'
        }, status=status.HTTP_200_OK)


class CreateQuestionView(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]

    def put(self, request, id):
        try:
            test = Test.objects.get(id=id)

            serializer = QuestionSerializer(data=request.data)
            if serializer.is_valid():

                serialized_data = serializer.save()

                test.questions.add(serialized_data)
                test.save()
                return Response({
                    'data': QuestionSerializer(serialized_data).data,
                    'status': 'success'
                }, status=status.HTTP_200_OK)
        except Test.DoesNotExist:
            return Response({
                'error': 'test not found',
                'data': [],
                'status': 'error'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'error': f'error occured at {e}',
                'data': [],
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)


class CheckTestView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, id):
        try:
            submit = Submission.objects.get(test__id=id, user=request.user)

            if submit.countdown > 0:
                return Response({
                    'completed': True
                }, status=status.HTTP_200_OK)

            else:
                return Response({
                    'completed': False
                }, status=status.HTTP_200_OK)

        except Test.DoesNotExist:
            return Response({
                'error': 'test not found',
                'data': []
            }, status=status.HTTP_404_NOT_FOUND)



def createStudentReport(submit, score):
    if submit.test.school_class and submit.test.test_type.is_graded and submit.test.test_type.show_on_report:
        scoreInstance, _ = Score.objects.get_or_create(
            user=submit.user,
            school=submit.test.school,
            subject=submit.test.subject,
            campus=submit.test.campus,
            academic_cycle=submit.test.academic_cycle,
            school_class=submit.test.school_class, #this line needs to be modified for class room test
        )
        scores = scoreInstance.scores or {}
        scores[submit.test.test_type.code] = score
        scoreInstance.scores = scores
        scoreInstance.save()

        report, _ = Report.objects.get_or_create(
            user=submit.user,
            campus=submit.test.campus,
            school=submit.test.school,
            academic_cycle=submit.test.academic_cycle,
            school_class=submit.test.school_class,
        )

        report.scores.add(scoreInstance)

        return
    return

class TakeTestView(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]

    # @IsParticipant_and_submit_check
    def get(self, request, id):
        try:
            test = Test.objects.get(id=id)
            submit, _ = Submission.objects.get_or_create(test=test,
                                                         user=request.user,
                                                         )

            if submit.is_user_submitted or submit.is_auto_submitted:
                pass
            else:
                if submit.countdown:
                    pass
                else:
                    submit.countdown = test.duration*60
                    submit.save()
            serializer = TestSerializer(test, many=False).data
            # questions=[]
            # for item in serializer['questions']:
            #     question=QuestionSerializer(Question.objects.get(id=item)).data
            #     question['topic']=TopicSerializer(Topics.objects.get(id=question['topic']),many=False).data
            #     questions.append(question)
            # serializer['questions']=questions
            return Response({
                'data': serializer,
                'submit_data': SubmissionSerializer(submit).data,
                'completed': submit.is_user_submitted,
                'status': 'success'
            }, status=status.HTTP_200_OK)

        except Test.DoesNotExist:
            return Response({
                'error': 'test not found',
                'data': [],
                'status': 'error'
            }, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, id):
        # test=Test.objects.get(id=id)
        try:

            auto_saved = request.data.get('auto_save', True)
            response = request.data.get('response', None)
            countdown = int(request.data.get('countdown') or 0)
            score = int(request.data.get('score',0) or 0)
            message = ''
            print(request.data)
            try:
                submit, _ = Submission.objects.get_or_create(
                    test__id=id, user=request.user)

                data = []
                message = ''
                if auto_saved in ['true', True]:
                    # print(request.data)
                    if countdown > 0:
                        submit.countdown = countdown
                        submit.response = response
                        submit.score=score
                        submit.save()
                        data = SubmissionSerializer(submit).data
                        message = 'auto saved'

                    else:
                        submit.countdown = countdown
                        submit.is_auto_submitted = True
                        submit.response = response
                        submit.score = int(score)
                        submit.mark_submitted()
                        submit.save()
                        recordTestResult(submit.user, submit)
                        data = SubmissionSerializer(submit).data
                        message = 'saved'
                        auto_saved = False
                        createStudentReport(submit=submit,score=score)
                    # return Response({
                    #     'data': data,
                    #     'message': message,
                    #     'auto_saved': auto_saved
                    # }, status=status.HTTP_200_OK)

                else:
                    submit.countdown = 0
                    submit.response = response
                    submit.score = score
                    submit.is_user_submitted = True
                    submit.mark_submitted()
                    submit.save()
                    recordTestResult(submit.user, submit)
                    data = SubmissionSerializer(submit).data
                    message = 'saved'
                    auto_saved = False
                    createStudentReport(submit=submit,score=score)
                   
                    
                    
                return Response({'status':'success','data': data, 'saved': True,'message':message, 'auto_saved': auto_saved}, status=status.HTTP_200_OK)

            except Submission.DoesNotExist:
                return Response({
                    'status':'error',
                    'data': [],
                    'error': 'not found'
                }, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({'error': f'error occured at {e}'
                             }, status=status.HTTP_400_BAD_REQUEST)


class ApplyForTestView(APIView):

    permission_classes = [IsAuthenticated]

    def put(self, request, id):
        try:
            test = Test.objects.get(id=id)
            if test.organization not in [None, ' ']:
                if timezone.now < test.application_deadline:
                    test.participants.add(request.user)
                    test.save()

                    return Response({
                        'data': TestSerializer(test).data, 'status': 'success'}, status=status.HTTP_201_CREATED)
                else:

                    return Response({
                        'error': 'application closed', 'status': 'failed'}, status=status.HTTP_403_FORBIDDEN)
            else:
                return Response({
                    'error': 'no organization found', 'status': 'failed'}, status=status.HTTP_403_FORBIDDEN)

        except Test.DoesNotExist:
            return Response({
                'error': 'not found',
                'status': 'failed'
            }, status=status.HTTP_404_NOT_FOUND)


class GetSubmissionDataView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        try:
            user_submitted = request.GET.get('user_submitted', None)

            submitted_data = []
            if user_submitted not in [' ', None]:
                submitted_data = Submission.objects.filter(
                    user=request.user, is_user_submitted=user_submitted)
            else:
                submitted_data = Submission.objects.filter(user=request.user)

            return Response({
                'data': SubmissionSerializer(submitted_data, many=True).data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'error': f'error occured at {e}'
                             }, status=status.HTTP_400_BAD_REQUEST)


class GetSubmissionDataDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, id):
        try:
            submit = Submission.objects.get(id=id, user=request.user)
            test = submit.test

            serializer = TestSerializer(test, many=False).data
            questions = []
            for item in serializer['questions']:
                questions.append(QuestionSerializer(
                    Question.objects.get(id=item), many=False).data)
            serializer['questions'] = questions
            return Response({
                'data': serializer,
                'submit_data': SubmissionSerializer(submit).data,
                'completed': submit.is_user_submitted
            }, status=status.HTTP_200_OK)

        except Test.DoesNotExist:
            return Response({
                'error': 'test not found',
                'data': []
            }, status=status.HTTP_404_NOT_FOUND)

        except Submission.DoesNotExist:
            return Response({
                'error': 'Submission data not found',
                'data': []
            }, status=status.HTTP_404_NOT_FOUND)


class EditQuestionView(APIView):
    def put(self, request, id):
        question = Question.objects.get(id=id)
        serializer = QuestionSerializer(question, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({
                'data': serializer.data,
                'status': 'success'
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MockTestView(APIView):
    def get(self, request):
        try:
            tests = MockTest.objects.filter(user=request.user)
            return Response({
                'data': MockTestSerializer(tests, many=True).data,
                'quota':{'today':tests.filter(date_created__date = timezone.now().date()).count()},
                'status': 'success'
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'error': f'error occured at {e}'
                             }, status=status.HTTP_400_BAD_REQUEST)

    def post(self, request):
        try:
            prompt = f"""generate {request.data.get('numQuestions', 1)} question {request.data.get('description')}, also make a brief explantion for the questions answer with less than 300 words
            
            Rules:
             -title should be brief and relate with the topic of discuss no more than 15 words
             -With calculations where necessary
             - Generate only {request.data.get('numQuestions', 5)} questions
            """
            result = generate_from_prompt(prompt, request.user)

            questions = [q.model_dump() for q in result.questions]

            data = MockTest.objects.create(
                user=request.user,
                duration=len(questions) * 60,
                title=result.title.capitalize(),
                questions=questions,
                prompt=request.data.get("description"),
            )
            return Response({
                'data': MockTestSerializer(data).data,
                'quota':{'today':MockTest.objects.filter(user = request.user, date_created__date = timezone.now().date()).count()},
                'status': 'success'
            }, status=status.HTTP_200_OK)

        except Exception as e:
            print(e)
            return Response({'error': f'error occured at {e}'
                             }, status=status.HTTP_400_BAD_REQUEST)


class MockTestsDetailView(APIView):
    def get(self, request, id):
        try:
            tests = MockTest.objects.get(user=request.user, id=id)
            return Response({
                'data': MockTestSerializer(tests, many=False).data,
                'status': 'success'
            }, status=status.HTTP_200_OK)

        except ObjectDoesNotExist:
            return Response({'error': f'No data'
                             }, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({'error': f'error occured at {e}'
                             }, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, id):
        score = request.data.get('score')

        try:
            test = MockTest.objects.get(user=request.user, id=id)
            test.score = int(score)
            test.is_submitted=True
            test.save()
            return Response({
                'data': MockTestSerializer(test).data,
                'status': 'success'
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'error': f'error occured at {e}'
                             }, status=status.HTTP_400_BAD_REQUEST)


class SchoolClassTestsView(APIView):

    permission_classes = ([IsAuthenticated])

    def get(self, request):
        school_class_id = request.GET.get('school_class_id')
        school_id = request.GET.get('school_id')
        tests = Test.objects.filter(
            school_class=school_class_id, school=school_id)
        serializer = TestSerializer(tests, many=True).data
        return Response({
            'data': serializer,
            'status': 'success'

        }, status=status.HTTP_200_OK)

    def post(self, request):

        try:
            test = TestSerializer(data=request.data, partial=True)
            if test.is_valid():
                test = test.save(user=request.user)
                return Response({
                    'message': 'Test created',
                    'data': TestSerializer(test).data,
                    # 'generate_by_ai':generate_by_ai,
                    'status': 'success'
                }, status=status.HTTP_200_OK)
            else:

                return Response({
                    'error': f"error occured at {e}",
                    'status': 'error'
                }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                'error': f"error occured at {e}",
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)


class OrganizationTestView(APIView):
    def handle_organization_students(self, emails, test, invites_only):
        test.invites_only = invites_only
        if emails not in [' ', None]:

            students_emails = str(emails).split(',')
            test.email_address = students_emails
            test.save()
        else:
            pass

    def get(self, request):
        try:
            organization_id = request.GET.get('organization_id')
            tests = Test.objects.filter(organization__id=organization_id)
            serializer = TestSerializer(tests, many=True).data
            return Response({
                'data': serializer,
                'status': 'success'

            }, status=status.HTTP_200_OK)

        except ObjectDoesNotExist:
            return Response({
                'data': [],
                'status': 'error'

            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'error': f"error occured at {e}",
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)

    def post(self, request):

        try:
            emails = request.data.get('participant_emails', None)
            invites_only = request.data.get('invites_only', False)
            test = TestSerializer(data=request.data, partial=True)
            if test.is_valid():
                test = test.save(user=request.user)
                self.handle_organization_students(
                    emails=emails, test=test, invites_only=invites_only)
                return Response({
                    'message': 'Test created',
                    'data': TestSerializer(test).data,
                    # 'generate_by_ai':generate_by_ai,
                    'status': 'success'
                }, status=status.HTTP_200_OK)
            else:

                return Response({
                    'error': f"error occured at {e}",
                    'status': 'error'
                }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                'error': f"error occured at {e}",
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        try:
            test = Test.objects.get(id=request.data.get('test_id'))
            serializer = TestSerializer(
                instance=test, data=request.data, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response({
                    'data': serializer.data,
                    'status': 'success'
                }, status=status.HTTP_200_OK)
        except Test.DoesNotExist:
            return Response({
                'error': f"Test not found",
                'status': 'error'
            }, status=status.HTTP_404_NOT_FOUND)


class ClassroomTestsView(APIView):

    permission_classes = ([IsAuthenticated])

    def get(self, request):
        classroom_id = request.GET.get('classroom_id')
        tests = Test.objects.filter(
            classroom=classroom_id)
        serializer = TestSerializer(tests, many=True).data
        return Response({
            'data': serializer,
            'status': 'success'

        }, status=status.HTTP_200_OK)

    def post(self, request):

        try:
            test = TestSerializer(data=request.data, partial=True)
            if test.is_valid():
                test = test.save(user=request.user)
                return Response({
                    'message': 'Test created',
                    'data': TestSerializer(test).data,
                    # 'generate_by_ai':generate_by_ai,
                    'status': 'success'
                }, status=status.HTTP_200_OK)
            else:

                return Response({
                    'error': f"error occured at {e}",
                    'status': 'error'
                }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                'error': f"error occured at {e}",
                'status': 'error'
            }, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        try:
            test = Test.objects.get(id=request.data.get('test_id'))
            serializer = TestSerializer(
                instance=test, data=request.data, partial=True)

            if serializer.is_valid():
                serializer.save()
                return Response({
                    'data': serializer.data,
                    'status': 'success'
                }, status=status.HTTP_200_OK)
        except Test.DoesNotExist:
            return Response({
                'error': f"Test not found",
                'status': 'error'
            }, status=status.HTTP_404_NOT_FOUND)


class RevisionView(APIView):
    permission_classes = ([IsAuthenticated])
    def get(self,request):
        try:
            revisions = Revision.objects.filter(user=request.user)
            return Response({
                'data': RevisionSerializer(revisions, many=True).data,
                'quota':{'today':revisions.filter(date_time_created__date = timezone.now().date()).count()},
                'status': 'success'
            }, status=status.HTTP_200_OK)

        except Exception as e:
            print(e)
            return Response({'error': f'error occured at {e}'
                             }, status=status.HTTP_400_BAD_REQUEST)
    def post(self,request):

        question = request.data.get('question',None)

        if question is not None:
            prompt=f"""
                {question}
                Rules:
                    -Answer must be not more than 1000 words. Format paragraphs and new lines properly,
                    -title might remain the same as prompted if there is no need to rephrase or make it brief
                    -title rephrasing or adjustment is only necessary if prompt is not sufficient for a good title
                    -If title must be different from prompt, it should be brief and relate with the topic of discuss no more than 15 words. Do not hallucinate
                    -With calculation examples where necessary
                    -A brief introduction not more that 30 words
                    """
            response,raw_response = generate_revision(prompt, request.user)
            # print(response)

            revision=Revision.objects.create(
               answer=response['answer'],
               response=raw_response,
               user=request.user,
               title=str(response['title']).capitalize(),
               image=response['image'],
               introduction=response['introduction'],
               prompt=question


            )

            return Response({
                'data':RevisionSerializer(revision).data,
                'status':'success'
            },status=status.HTTP_200_OK)
        else:
          return Response({'error': 'question field can\'t be empty',
                             }, status=status.HTTP_400_BAD_REQUEST)  


class RevisionDetailView(APIView):
    def get(self, request, id):
        try:
            tests = Revision.objects.get(user=request.user, id=id)
            return Response({
                'data': RevisionSerializer(tests, many=False).data,
                'status': 'success'
            }, status=status.HTTP_200_OK)

        except ObjectDoesNotExist:
            return Response({'error': f'No data'
                             }, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({'error': f'error occured at {e}'
                             }, status=status.HTTP_400_BAD_REQUEST)