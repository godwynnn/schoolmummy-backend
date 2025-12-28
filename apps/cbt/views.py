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
from .decorators import IsParticipant
# Create your views here.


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
            title = request.data.get('title', None)
            subject_id = request.data.get('subject', None)
            class_id = str(request.data.get('class', None))
            school_id = request.data.get('school', None)
            academic_cycle = request.data.get('academic_cycle', None)
            test_type = request.data.get('test_type', None)
            duration = request.data.get('duration', 0)
            campus_id = request.data.get('campus', None)
            # topics=request.data.get('topics',None)
            # generate_by_ai=request.data.get('generate_by_ai',False)
            description = request.data.get('description', None)
            no_of_options_per_questions = request.data.get(
                'no_of_options_per_questions', 4)
            # no_of_questions=request.data.get('numQuestions',1)
            organization_id = request.data.get('organization', None)
            max_age = request.data.get('max_age', None)
            min_age = request.data.get('min_age', None)
            competition_date = request.data.get('competitionDate', None)
            application_deadline = request.data.get(
                'applicationDeadline', None)
            emails = request.data.get('participant_emails', None)
            invites_only = request.data.get('invites_only', False)
            score = int(request.data.get('score', 1))
            for_school_class = request.data.get('forSchoolClass', False)
            print(request.data)

            data = []
            # if None in [subject_id]:
            #     return Response({
            #         'message':'subject fields can\'t be empty'
            #     },status=status.HTTP_406_NOT_ACCEPTABLE)
            # else:

            organization = None
            if organization_id not in [' ', None]:
                organization = Organization.objects.get(id=organization_id)

            school = None
            students = None
            term = None
            type_of_test = None
            class_name = None
            subject = None
            campus = None
            classroom = None
            if class_id or class_id.strip():
                # school=School.objects.get(id=school_id)
                if None in [
                    # academic_cycle,
                    # test_type,
                    subject_id
                ]:
                    return Response({
                        'message': 'As a school,  Subject, Classroom  fields can\'t be empty',
                        'status': 'error'
                    }, status=status.HTTP_406_NOT_ACCEPTABLE)
                else:

                    subject = Subject.objects.get(id=subject_id)
                    type_of_test = TestType.objects.get(id=test_type)
                    if for_school_class == True:
                        print(class_id)
                        class_name = SchoolClass.objects.get(id=class_id)
                        students = list(map(lambda x: x.user, StudentSchoolProfile.objects.filter(
                            school_class=class_name)))
                        # term=AcademicCycle.objects.get(id=academic_cycle)
                        # campus=Campus.objects.get(id=campus_id)

                    else:
                        classroom = Classroom.objects.get(id=class_id)

            test = Test.objects.create(
                title=title,
                user=request.user,
                subject=subject, school_class=class_name, classroom=classroom,
                academic_cycle=term, test_type=type_of_test,
                duration=int(duration),
                campus=campus,
                description=description, organization=organization,
                school=school, max_age=max_age, min_age=min_age,
                competition_date=competition_date,
                application_deadline=application_deadline,
                no_of_options_per_questions=no_of_options_per_questions,
                score=score
            )
            self.handle_school_students(students=students, test=test)
            # self.handle_organization_students(emails=emails,test=test,invites_only=invites_only)

            return Response({
                'message': 'Test created',
                'data': TestSerializer(test).data,
                # 'generate_by_ai':generate_by_ai,
                'status': 'success'
            }, status=status.HTTP_200_OK)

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
            test = Test.objects.get(id=request.GET.get('test_id'), school = request.GET.get('school_id'), school_class = request.GET.get('school_class_id'))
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
            serializer = SubmissionSerializer(Submission.objects.filter(test = test.id), many=True).data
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

    def generate_questions_by_topics(self, test, description, num_questions):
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
                    for generated in generate_from_prompt(prompt):
                        if len(to_create) >= allowed:
                            break

                        to_create.append(
                            Question(
                                title=generated['question'],
                                answer=generated['answer'],
                                options=generated['options'],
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

    def generate_questions_without_topics(self, test, description, num_questions):
        print('no topics')
        data = []
        prompt = self.build_prompt(
            num_questions, test.subject, None, description)
        to_create = []
        for generated in generate_from_prompt(prompt):
            if len(to_create) >= num_questions:
                break
            to_create.append(
                Question(
                    title=generated['question'],
                    answer=generated['answer'],
                    options=generated['options'],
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
        return prompt

    def post(self, request, id):
        test = (Test.objects.prefetch_related(
            "topics", "questions").get(id=id))
        print(test)

        num_questions = int(request.data.get('numQuestions', 1))
        topics_raw = request.data.get('topics')
        description =request.data.get('description') or test.description
        # test.no_of_questions = num_questions

        # with transaction.atomic():
        #  Process Topics
        topics = self.get_or_create_topics(topics_raw)
        if topics:
            test.topics.set(topics)
        test.save()

        # data = []

        if test.topics.exists():
            gen, length = self.generate_questions_by_topics(
                test, description, num_questions)
        else:
            gen, length = self.generate_questions_without_topics(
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


class TakeTestView(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]

    @IsParticipant
    def get(self, request, id):
        try:
            test = Test.objects.get(id=id)
            submit, _ = Submission.objects.get_or_create(test=test,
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
            countdown = int(request.data.get('countdown'))
            score = int(request.data.get('score', 0))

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
                        submit.is_auto_submitted = True
                        # submit.score=score
                        submit.save()
                        data = SubmissionSerializer(submit).data
                        message = 'auto saved'

                    else:
                        submit.countdown = countdown
                        submit.response = response
                        submit.score = score
                        submit.mark_submitted()
                        submit.save()
                        data = SubmissionSerializer(submit).data
                        message = 'saved'
                        auto_saved = False
                    return Response({
                        'data': data,
                        'message': message,
                        'auto_saved': auto_saved
                    }, status=status.HTTP_200_OK)

                else:
                    submit.countdown = 0
                    submit.response = response
                    submit.score = score
                    submit.mark_submitted()
                    submit.save()
                    data = SubmissionSerializer(submit).data
                    message = 'saved'
                    auto_saved = False
                    #Pull score into student report for that academic cycle
                    if submit.test.school_class and submit.test.test_type.is_graded and  submit.test.test_type.show_on_report:
                        scoreInstance, _ = Score.objects.get_or_create(
                            user=submit.user,
                            school=submit.test.school,
                            subject=submit.test.subject,
                            campus=submit.test.campus,
                            academic_cycle=submit.test.academic_cycle,
                            school_class=submit.test.school_class,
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


                    return Response({'data': data, 'saved': True, 'auto_saved': auto_saved}, status=status.HTTP_200_OK)

            except Submission.DoesNotExist:
                return Response({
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
                'status': 'success'
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'error': f'error occured at {e}'
                             }, status=status.HTTP_400_BAD_REQUEST)

    def post(self, request):
        try:
            prompt = f'generate {request.data.get('numQuestions', 1)} question {request.data.get('description')}'
            response = generate_from_prompt(prompt)
            questions = []
            for item in response:
                questions.append(item)
            data = MockTest.objects.create(
                user=request.user,
                duration=len(questions)*60,
                questions=questions
            )

            return Response({
                'data': MockTestSerializer(data).data,
                'status': 'success'
            }, status=status.HTTP_200_OK)

        except Exception as e:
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
            test.save()
            return Response({
                'data': MockTestSerializer(test).data,
                'status': 'success'
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'error': f'error occured at {e}'
                             }, status=status.HTTP_400_BAD_REQUEST)


class TeacherClassTestsView(APIView):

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



    def put(self, request):
        try:
            test = Test.objects.get(id=request.data.get('test_id'))
            serializer = TestSerializer(instance = test, data=request.data, partial = True)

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
            serializer = TestSerializer(instance = test, data=request.data, partial = True)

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
        
