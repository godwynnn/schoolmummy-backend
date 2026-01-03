import threading
from django.shortcuts import render
from django.utils import timezone
from django.shortcuts import render
from django.core.exceptions import ObjectDoesNotExist
from apps.instructor.models import TeacherClassProfile
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from django.template.loader import render_to_string
from django.shortcuts import get_object_or_404
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.academy.models import MediaAsset, StudentClassProfile, Topics
from apps.classrooms.serializers import AssignmentSerializer, AssignmentSubmissionSerializer, ClassroomProfileSerializer,TopicSerializer, ClassroomSerializer, LessonSerializer, MediaAssetSerializer, MessageSerializer, ModuleSerializer
from apps.student.models import StudentCourses, StudentSchoolProfile
from apps.utils.email_sender import resend_sendmail
from .models import *
from sms import settings
from apps.authentication.models import User
from rest_framework.response import Response
from rest_framework.views import APIView, status


class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'

def getClassroom(classroom_id):
    try:
        return ClassroomSerializer(Classroom.objects.get(id=classroom_id)).data
    except Exception:
        return False
    
def contextObj(request):

    data = {}
    return data


class ClassRoom(APIView):
    def get(self, request):
        html = 'classrooms/students/classroom.html'

        context = contextObj(request)
        try:
            classroom_id = request.GET.get('id')
            classroom = Classroom.objects.get(id=classroom_id)
            if classroom.instructor == request.user:
                html = 'classrooms/instructors/classroom.html'
            else:
                try:
                    StudentCourses.objects.get(
                        user=request.user, classroom=classroom)
                    html = 'classrooms/students/classroom.html'

                except ObjectDoesNotExist:
                    context['unauthorized'] = True
                    context['title'] = "Not a member of this classroom | algoridm Academy"
                    return render(request, html, context)

        except ObjectDoesNotExist:
            messages.error(
                request, message="Ooops! Class not found")
            context['classroom'] = False
            context['title'] = "Not found | algoridm Academy"

            return render(request, html, context)

        context['classroom'] = classroom
        course = classroom.course
        modules = Modules.objects.filter(course=course)
        participants = StudentCourses.objects.filter(classroom=classroom)
        topics = Topics.objects.filter(module__course=course)
        context['course'] = course
        context['participants'] = participants
        context['modules'] = modules
        context['topics'] = topics
        context['title'] = f"{classroom.course.name} - Classroom | algoridm Academy"
        return render(request, html, context)


class ClassMessgages(APIView):
    serializer_class = MessageSerializer
    permission_classes = ([IsAuthenticated])

    def get(self, request):

        classroom_id = request.GET.get('classroom_id')
        messages = Messages.objects.filter(classroom=classroom_id,)
        messages = MessageSerializer(messages, many=True).data
        return Response({'status': 'success', 'messages': messages}, status=status.HTTP_200_OK)

    def post(self, request):
        message = MessageSerializer(data=request.data)
        if message.is_valid():
            message = message.save(sender=request.user)
            messages = Messages.objects.filter(classroom=message.classroom)
            messages = MessageSerializer(messages, many=True).data
            return Response({'status': 'success', 'messages': messages}, status=status.HTTP_200_OK)
        else:
            return Response({'status': 'error', 'error': 'Invalid data'}, status=status.HTTP_400_BAD_REQUEST)


class ClassRoomDashboard(APIView):
    def get(self, request):
        html = 'classrooms/students/classroom.html'

        context = contextObj(request)
        try:
            classroom_id = request.GET.get('id')
            classroom = ClassRoom.objects.get(id=classroom_id)
            if classroom.instructor == request.user:
                html = 'classrooms/instructors/classroom.html'
            else:
                try:
                    StudentCourses.objects.get(
                        user=request.user, classroom=classroom)
                    html = 'classrooms/students/classroom.html'

                except ObjectDoesNotExist:
                    context['unauthorized'] = True
                    context['title'] = "Not a member of this classroom | algoridm Academy"
                    return render(request, html, context)

        except ObjectDoesNotExist:
            messages.error(
                request, message="Ooops! Class not found")
            context['classroom'] = False
            context['title'] = "Not found | algoridm Academy"

            return render(request, html, context)

        context['classroom'] = classroom
        course = classroom.course
        modules = Modules.objects.filter(course=course)
        participants = StudentCourses.objects.filter(classroom=classroom)
        topics = Topics.objects.filter(module__course=course)
        context['course'] = course
        context['participants'] = participants
        context['modules'] = modules
        context['topics'] = topics
        context['title'] = f"{classroom.course.name} - Classroom | algoridm Academy"
        return render(request, html, context)


class ClassroomModules(APIView):

    def get(self, request):
        html = 'classrooms/instructors/curriculum.html'
        data = {}
        context = contextObj(request)
        classroom_id = request.GET.get('classroom_id')
        classroom = ClassRooms.objects.get(id=classroom_id)
        course = classroom.course
        modules = Modules.objects.filter(course=course, level=classroom.level)
        topics = Topics.objects.filter(module__course=course)
        context['course'] = course
        context['modules'] = modules
        context['topics'] = topics

        serialized_modules = ModuleSerializer(modules, many=True).data
        modules = render_to_string(html, context)
        data['modules'] = modules
        data['serialized_modules'] = serialized_modules
        data['success'] = True
        try:
            context['title'] = f"{course.name} | algoridm Academy"
        except AttributeError:
            pass
        return Response(data=data)


class ClassroomAssignmentsView(APIView):

    def get(self, request):
        html = 'classrooms/instructors/assignments.html'
        data = {}
        context = contextObj(request)
        classroom_id = request.GET.get('classroom_id')
        classroom = ClassRooms.objects.get(id=classroom_id)
        course = classroom.course
        assignments = ClassroomAssignments.objects.filter(classroom=classroom)
        context['assignments'] = assignments
        serialized_assignments = ClassroomAssignmentSerializer(
            assignments, many=True).data
        html_assignments = render_to_string(html, context)
        data['html_assignments'] = html_assignments
        data['assignments'] = serialized_assignments
        data['success'] = True
        try:
            context['title'] = f"{course.name} | algoridm Academy"
        except AttributeError:
            pass
        return Response(data=data)


class AssignmentListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        classroom_id = request.GET.get('classroom_id')
        assignments = Assignment.objects.filter(
            classroom=classroom_id).order_by('due_date')
        serializer = AssignmentSerializer(assignments, many=True).data
        classroom = ClassroomSerializer(
            Classroom.objects.get(id=classroom_id)).data
        return Response({"status": "success", "assignments": serializer, 'classroom': classroom}, status=status.HTTP_200_OK)

    def post(self, request):
        user = request.user
        serializer = AssignmentSerializer(data=request.data, partial = True)

        if serializer.is_valid():
            serializer.save(user = request.user)
            return Response(
                {"status": "success", "assignment": serializer.data},
                status=status.HTTP_201_CREATED
            )
        else:
            return Response(
                {"status": "error", "error": str(serializer.errors)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def put(self, request, *args, **kwargs):
        assignment_id = request.data["assignment_id"]
        school_id = request.data["school"]
        campus_id = request.data["campus"]
        class_id = request.data["school_class"]

        if not assignment_id:
            return Response(
                {"status": "error", "error": "assignment_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            assignment = Assignment.objects.get(
                id=assignment_id,
                school=school_id,
                campus=campus_id,
                school_class=class_id,
            )
        except Assignment.DoesNotExist:
            return Response(
                {"status": "error", "error": "Assignment not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = AssignmentSerializer(
            assignment, data=request.data, partial=True
        )

        if serializer.is_valid():
            serializer.save()
            return Response(
                {"status": "success", "assignment": serializer.data},
                status=status.HTTP_200_OK,
            )
        return Response(
            {"status": "error", "error": str(serializer.errors)},
            status=status.HTTP_400_BAD_REQUEST,
        )


class ClassroomAssignmentListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        classroom_id = request.GET.get('classroom_id')
        assignments = Assignment.objects.filter(
            classroom=classroom_id).order_by('due_date')
        serializer = AssignmentSerializer(assignments, many=True).data
        classroom = ClassroomSerializer(
            Classroom.objects.get(id=classroom_id)).data
        return Response({"status": "success", "assignments": serializer, 'classroom': classroom}, status=status.HTTP_200_OK)

    def post(self, request):
        user = request.user
        serializer = AssignmentSerializer(data=request.data, partial = True)

        if serializer.is_valid():
            serializer.save(user = request.user)
            return Response(
                {"status": "success", "data": serializer.data},
                status=status.HTTP_201_CREATED
            )
        else:
            return Response(
                {"status": "error", "error": str(serializer.errors)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def put(self, request, *args, **kwargs):
        assignment_id = request.data["assignment_id"]
        classroom_id = request.data["classroom_id"]

        if not assignment_id:
            return Response(
                {"status": "error", "error": "assignment_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            assignment = Assignment.objects.get(
                id=assignment_id,
                classroom=classroom_id,
            )
        except Assignment.DoesNotExist:
            return Response(
                {"status": "error", "error": "Assignment not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = AssignmentSerializer(
            assignment, data=request.data, partial=True
        )

        if serializer.is_valid():
            serializer.save()
            return Response(
                {"status": "success", "data": serializer.data},
                status=status.HTTP_200_OK,
            )
        return Response(
            {"status": "error", "error": str(serializer.errors)},
            status=status.HTTP_400_BAD_REQUEST,
        )



class LessonListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        classroom_id = request.GET.get('classroom_id')
        Lessons = Lesson.objects.filter(
            classroom=classroom_id).order_by('due_date')
        serializer = LessonSerializer(Lessons, many=True).data
        classroom = ClassroomSerializer(
            Classroom.objects.get(id=classroom_id)).data
        return Response({"status": "success", "Lessons": serializer, 'classroom': classroom}, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = LessonSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            lesson = serializer.save(created_by = request.user)
            classroom = Classroom.objects.get(id=request.data['classroom_id'])
            classroom.lessons.add(lesson)   
            return Response(
                {"status": "success", "lesson": serializer.data, 'classroom':getClassroom(request.data['classroom_id'])},
                status=status.HTTP_201_CREATED
            )
        else:
            return Response(
                {"status": "error", "error": str(serializer.errors)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def put(self, request, *args, **kwargs):
        lesson_id = request.data["id"]
    
        if not lesson_id:
            return Response(
                {"status": "error", "error": "lesson_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            lesson = Lesson.objects.get(
                id=lesson_id,
            )
        except Lesson.DoesNotExist:
            return Response(
                {"status": "error", "error": "Lesson not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = LessonSerializer(
            lesson, data=request.data, partial=True
        )

        if serializer.is_valid():
            serializer.save()
            return Response(
                {"status": "success", "data": serializer.data, 'classroom':getClassroom(request.data['classroom_id'])},
                status=status.HTTP_200_OK,
            )
        return Response(
            {"status": "error", "error": str(serializer.errors)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    def delete(self, request):
        try:
            Lesson.objects.get(
                id=request.data['lesson_id']).delete()
            return Response({'status': 'success', 'classroom': getClassroom(request.data['classroom_id'])}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Lesson not found'}, status=status.HTTP_400_BAD_REQUEST)


class TopicListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        classroom_id = request.GET.get('classroom_id')
        Lessons = Lesson.objects.filter(
            classroom=classroom_id).order_by('due_date')
        serializer = LessonSerializer(Lessons, many=True).data
        classroom = ClassroomSerializer(
            Classroom.objects.get(id=classroom_id)).data
        return Response({"status": "success", "Lessons": serializer, 'classroom': classroom}, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = TopicSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            topic = serializer.save(created_by = request.user)
            # classroom = Classroom.objects.get(id=request.data['classroom_id'])
            # classroom.save()    
            return Response(
                {"status": "success", "lesson": LessonSerializer(topic.lesson).data},
                status=status.HTTP_201_CREATED
            )
        else:
            return Response(
                {"status": "error", "error": str(serializer.errors)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def put(self, request, *args, **kwargs):
        Topic_id = request.data["topic_id"]
    
        if not Topic_id:
            return Response(
                {"status": "error", "error": "Topic_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            topic = Topics.objects.get(
                id=Topic_id,
            )
        except Topics.DoesNotExist:
            return Response(
                {"status": "error", "error": "Topic not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TopicSerializer(
            topic, data=request.data, partial=True
        )

        if serializer.is_valid():
            return Response(
                {"status": "success", "topic": serializer.data, "data": LessonSerializer(topic.lesson).data,
                 'classroom':getClassroom(request.data['classroom_id'])},
                status=status.HTTP_200_OK,
            )
        return Response(
            {"status": "error", "error": str(serializer.errors)},
            status=status.HTTP_400_BAD_REQUEST,
        )


    def delete(self, request):
        try:
            Topics.objects.get(
                id=request.data['topic_id']).delete()
            return Response({'status': 'success', 'classroom': getClassroom(request.data['classroom_id'])}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Topic not found'}, status=status.HTTP_400_BAD_REQUEST)


class ModuleListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ModuleSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            module = serializer.save(created_by = request.user)
            # classroom = Classroom.objects.get(id=request.data['classroom_id'])
            # classroom.save()    
            return Response(
                {"status": "success", "data": LessonSerializer(module.topic.lesson).data},
                status=status.HTTP_201_CREATED
            )
        else:
            return Response(
                {"status": "error", "error": str(serializer.errors)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def put(self, request, *args, **kwargs):
        topic_id = request.data["topic"]
        module_id = request.data["module"]
    
        if not topic_id:
            return Response(
                {"status": "error", "error": "Topic_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
    
        if not module_id:
            return Response(
                {"status": "error", "error": "module id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            topic = Topics.objects.get(
                id=topic_id,
            )
        except Topics.DoesNotExist:
            return Response(
                {"status": "error", "error": "Topic not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        try:
            module = Module.objects.get(
                id=module_id,
            )
            print('module found')
        except Module.DoesNotExist:
            return Response(
                {"status": "error", "error": "module not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ModuleSerializer(
            module, data=request.data, partial=True
        )
        if serializer.is_valid():
            module = serializer.save()
            # images = request.FILES.getlist("media[]")
            # for img in images:
            #     asset = MediaAsset.objects.create(
            #         file=img,
            #         media_type=MediaAsset.MediaType.IMAGE,
            #     )
            #     topic.media.add(asset)
            return Response(
                {"status": "success", "data": LessonSerializer(module.topic.lesson).data},
                status=status.HTTP_200_OK,
            )
        print(serializer.errors)
        return Response(
            {"status": "error", "error": str(serializer.errors)},
            status=status.HTTP_400_BAD_REQUEST,
        )


class AssignmentDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        assignment_id = request.GET.get('assignment_id')
        try:
            assignment = Assignment.objects.get(
                id=assignment_id, user=request.user)
            serializer = AssignmentSerializer(assignment)
        except ObjectDoesNotExist:
            return Response({"status": "errpr", "error": "Assignment does not exist"})
        return Response({"status": "success", "assignment": serializer.data})

    def delete(self, request, *args, **kwargs):
        assignment_id = request.data["assignment_id"]

        if not assignment_id:
            return Response(
                {"status": "error", "error": "assignment_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            assignment = Assignment.objects.get(
                id=assignment_id,
                user=request.user
            )
        except Assignment.DoesNotExist:
            return Response(
                {"status": "error", "error": "Assignment not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        assignment.delete()
        return Response(
            {"status": "success", },
            status=status.HTTP_200_OK,
        )


class MySubmissionsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        submissions = AssignmentSubmission.objects.filter(
            assignment_id=pk, student=request.user
        ).order_by("attempt_number")
        serializer = AssignmentSubmissionSerializer(submissions, many=True)
        return Response({"status": "success", "submissions": serializer.data})


class SubmitAssignmentAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        assignment_id = request.GET.get('assignment_id')
        assignment = Assignment.objects.get(id=assignment_id)

        if assignment.is_closed:
            return Response({"status": "error", "error": "Deadline passed"}, status=status.HTTP_400_BAD_REQUEST)

        if request.user not in assignment.classroom.students.all():
            return Response({"status": "error", "error": "Not enrolled"}, status=status.HTTP_403_FORBIDDEN)

        submission = AssignmentSubmission(
            assignment=assignment,
            student=request.user,
            text=request.data.get("text", ""),
            file=request.FILES.get("file"),
        )
        submission.save()
        serializer = AssignmentSubmissionSerializer(submission)
        return Response({"status": "success", "submission": serializer.data}, status=status.HTTP_201_CREATED)


class AllSubmissionsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        assignment = get_object_or_404(Assignment, pk=pk)
        if request.user not in assignment.classroom.teachers.all():
            return Response({"status": "error", "error": "Not authorized"}, status=status.HTTP_403_FORBIDDEN)

        submissions = AssignmentSubmission.objects.filter(
            assignment_id=pk
        ).select_related("student").order_by("student", "attedmpt_number")
        serializer = AssignmentSubmissionSerializer(submissions, many=True)
        return Response({"status": "success", "submissions": serializer.data})


class GradeSubmissionAPIView(APIView):
    permission_classes = [IsAuthenticated]


    def put(self, request):
        try:
            assignment_pk = request.data['assignment']
            submission_pk = request.data['id']
            assignment = get_object_or_404(Assignment, pk=assignment_pk)
            # if request.user not in assignment.classroom.teachers.all():
            #     return Response({"status": "error", "error": "Not authorized"}, status=status.HTTP_403_FORBIDDEN)

            submission = get_object_or_404(
                AssignmentSubmission, assignment_id=assignment_pk, pk=submission_pk)

            if assignment.submissions.filter(is_graded=True).exclude(id=submission_pk).exists():
                return Response(
                    {"status": "error", "error": "Only one submission can be graded"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            # if not submission.is_latest():
            #     return Response(
            #         {"status": "error", "error": "Only latest attempt can be graded"},
            #         status=status.HTTP_400_BAD_REQUEST,
            #     )

            submission.score = request.data.get("score")
            submission.feedback = request.data.get("feedback", "")
            submission.graded_by = request.user
            submission.is_graded = True
            submission.graded_at = timezone.now()
            submission.save()

            serializer = AssignmentSubmissionSerializer(submission)
            return Response({"status": "success", "submission": serializer.data})
        except Exception as e:
            print(e)
            return Response({"status": "error", "error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


    def get(self, request, pk=None):
        """
        GET without pk: list assignments for the user
        GET with pk: retrieve specific assignment
        """
        user = request.user

        if pk:
            assignment = get_object_or_404(Assignment, pk=pk)
            serializer = AssignmentSerializer(assignment)
            return Response({"status": "success", "assignment": serializer.data})

        # List assignments
        if hasattr(user, "teaching_classes") and user.teaching_classes.exists():
            assignments = Assignment.objects.filter(
                classroom__in=user.teaching_classes.all())
        else:
            assignments = Assignment.objects.filter(
                classroom__in=user.enrolled_classes.all())

        serializer = AssignmentSerializer(assignments, many=True)
        return Response({"status": "success", "assignments": serializer.data})

    def post(self, request):
        """
        Create a new assignment in a classroom (teachers only)
        """
        user = request.user
        classroom_id = request.data.get("classroom")
        classroom = get_object_or_404(Class, id=classroom_id)

        if user not in classroom.teachers.all():
            return Response(
                {"status": "error",
                    "error": "Not authorized to create assignment in this class"},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = AssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(classroom=classroom)
        return Response({"status": "success", "assignment": serializer.data}, status=status.HTTP_201_CREATED)


class ClassroomsView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        user = request.user
        # ONE optimized query to fetch classrooms
        classrooms = Classroom.objects.filter(
            is_deleted=False
        ).filter(
            Q(user=user)
            | Q(participants=user)
            # | Q(school_class__in=school_classes)
            # | Q(school_class__in=teacher_classes)
        ).distinct()

        data = ClassroomSerializer(classrooms, many=True).data

        return Response({
            "status": "success",
            "classrooms": data
        }, status=status.HTTP_200_OK)


    def post(self, request):
        classroom = ClassroomSerializer(data=request.data)
        if classroom.is_valid():
            classroom = classroom.save(user=request.user)
            classroom = ClassroomSerializer(classroom).data
            return Response({'status': 'success', 'classroom': classroom}, status=status.HTTP_200_OK)
        else:
            return Response({'status': 'error', 'error': str(classroom.errors)}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request):
        try:
            classroom = Classroom.objects.get(
                id=request.data['classroom_id'], user=request.user)
            classroom.delete()
            return Response({'status': 'success'}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Classroom not found'}, status=status.HTTP_400_BAD_REQUEST)


class JoinClassroomView(APIView):
    permission_classes = ([IsAuthenticated])

    def put(self, request):
        try:
            classroom = Classroom.objects.get(id=request.data['classroom_id'])
            if request.user not in classroom.participants.all():
                classroom.participants.add(request.user)
            classroom = ClassroomSerializer(classroom).data
            return Response({'status': 'success', 'classroom': classroom}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Classroom not found'}, status=status.HTTP_400_BAD_REQUEST)


class AddClasView(APIView):
    permission_classes = ([IsAuthenticated])

    def put(self, request):
        try:
            classroom = Classroom.objects.get(id=request.data['classroom_id'])
            school_profiles = StudentSchoolProfile.objects.filter(
                school=request.data['school_id'], school_class=request.data['class_id'], campus=request.data['campus_id'])
            count = 0
            for profile in school_profiles:
                if profile.student.user not in classroom.participants.all():
                    classroom.participants.add(profile.student.user)
                    count += 1
            classroom = ClassroomSerializer(classroom).data
            return Response({'status': 'success', 'classroom': classroom, 'count': count}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Classroom not found'}, status=status.HTTP_400_BAD_REQUEST)


class RemoveParticipantView(APIView):
    permission_classes = ([IsAuthenticated])

    def put(self, request):
        try:
            classroom = Classroom.objects.get(id=request.data['classroom_id'])
            user = User.objects.get(id=request.data['user_id'])
            classroom.participants.remove(user)
            classroom = ClassroomSerializer(classroom).data
            return Response({'status': 'success', 'classroom': classroom}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Classroom not found'}, status=status.HTTP_400_BAD_REQUEST)


class ClassroomView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        classroom_id = request.GET.get('classroom_id')
        try:
            classroom = ClassroomSerializer(Classroom.objects.get(
                id=classroom_id, is_deleted=False)).data
            return Response({'status': 'success', 'classroom': classroom}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'success', 'classroom': False}, status=status.HTTP_200_OK)


class InviteParticipantView(APIView):

    queryset = ParticipantInvite.objects.all()
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        # ==========================================
        # 0. Get classroom & verify creator
        # ==========================================
        try:
            classroom_id = request.data['classroom_id']
            classroom = Classroom.objects.get(
                id=classroom_id,
                is_deleted=False
            )
        except ObjectDoesNotExist:
            return Response(
                {'status': 'error', 'error': 'Classroom not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # ==========================================
        # 1. Permission check: who can invite?
        # ==========================================
        inviter = request.user
        
        is_creator = (classroom.user == inviter)
        is_admin = classroom.admins.filter(id=inviter.id).exists()

        is_teacher = TeacherClassProfile.objects.filter(
            user=inviter,
            school_class=classroom.school_class,
            is_deleted=False
        ).exists()

        if not (is_creator or is_admin or is_teacher):
            return Response(
                {
                    'status': 'error',
                    'error': 'Only classroom creator, admins or teachers may invite members'
                },
                status=status.HTTP_403_FORBIDDEN
            )

        # ==========================================
        # 2. Process invited email
        # ==========================================
        email = str(request.data.get('participant_email', '')).lower()

        if inviter.email == email:
            return Response(
                {'status': 'error', 'error': 'You cannot invite yourself'},
                status=status.HTTP_400_BAD_REQUEST
            )

        invited_user = User.objects.filter(email=email).first()

        if invited_user:
            # Already admin?
            if classroom.admins.filter(id=invited_user.id).exists():
                return Response(
                    {'status': 'error', 'error': 'User is already an admin'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Already participant?
            if classroom.participants.filter(id=invited_user.id).exists():
                return Response(
                    {'status': 'error', 'error': 'User is already a participant'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Already a student?
            if StudentClassProfile.objects.filter(
                user=invited_user,
                school_class=classroom.school_class,
                is_deleted=False
            ).exists():
                return Response(
                    {'status': 'error', 'error': 'User is already a student of this class'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Already a teacher?
            if TeacherClassProfile.objects.filter(
                user=invited_user,
                school_class=classroom.school_class,
                is_deleted=False
            ).exists():
                return Response(
                    {'status': 'error', 'error': 'User is already a teacher of this class'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # ==========================================
        # 3. Prevent duplicate invites
        # ==========================================
        # if ParticipantInvite.objects.filter(
        #     classroom=classroom,
        #     email=email,
        #     is_accepted=False,
        #     is_rejected=False,
        #     is_deleted=False
        # ).exists():
        #     return Response(
        #         {'status': 'error', 'error': 'An invite has already been sent to this email'},
        #         status=status.HTTP_400_BAD_REQUEST
        #     )

        # ==========================================
        # 4. Create and send invite
        # ==========================================
        try:
            invite = ParticipantInvite.objects.get_or_create(
                email=email,
                classroom=classroom,
                invited_by=inviter
            )

            invite_email_template = 'classrooms/participant_invite_email.html'
            context = {
                'classroom': classroom,
                'url': f'{settings.HOST_URL}/student-area/classrooms/{classroom.id}'
            }
            message = render_to_string(invite_email_template, context)
            subject = "Classroom Invitation - SchoolMummy"

            threading.Thread(
                target=resend_sendmail,
                args=(subject, [email], message,)
            ).start()

            return Response({'status': 'success'}, status=status.HTTP_202_ACCEPTED)

        except Exception as e:
            return Response(
                {'status': 'error', 'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class StudentClassroomProfileView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            classroom_id = request.query_params.get("classroom_id")
            classroom = Classroom.objects.get(id=classroom_id)
            if not classroom_id:
                return Response(
                    {"status": "error", "error": "classroom_id is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get (or auto-create) student profile
            profile, _ = StudentClassroomProfile.objects.get_or_create(
                user=request.user,
                classroom=classroom
            )

            serialized_profile = ClassroomProfileSerializer(profile).data

            return Response(
                {"status": "success", "profile": serialized_profile},
                status=status.HTTP_200_OK
            )

        except Exception as e:
            return Response(
                {"status": "error", "error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

class MarkModuleCompletedView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        print(request.data)
        try:
            classroom_id = request.data.get("classroom_id")
            module_id = request.data.get("module_id")
            classroom = Classroom.objects.get(id=classroom_id)

            if not classroom_id or not module_id:
                return Response(
                    {"status": "error", "error": "classroom_id and module_id are required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            profile, _ = StudentClassroomProfile.objects.get_or_create(
                user=request.user,
                classroom=classroom
            )

            module = Module.objects.get(id=module_id)

            # Add module to profile if not already completed
            if module not in profile.modules_completed.all():
                profile.modules_completed.add(module)

                # Auto-increase points (optional logic)
                if profile.score is None:
                    profile.score = 0

                profile.score += module.points  # increment by 1 point
                profile.save()

            serialized_profile = ClassroomProfileSerializer(profile).data

            return Response(
                {
                    "status": "success",
                    "message": "Module marked as completed",
                    "profile": serialized_profile
                },
                status=status.HTTP_200_OK
            )

        except Module.DoesNotExist:
            return Response(
                {"status": "error", "error": "Module not found"},
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception as e:
            return Response(
                {"status": "error", "error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

from django.apps import apps
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status


class GenericMediaView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = (MultiPartParser, FormParser)

    def get_model_instance(self, model_name, object_id):
        """
        Dynamically fetches a model and its instance using string model name.
        It searches all installed apps to find the model.
        """
        print(model_name, object_id)
        try:
            # Search all registered models for a matching model name (case-insensitive)
            model = None
            for m in apps.get_models():
                if m.__name__.lower() == model_name.lower():
                    model = m
                    break

            if not model:
                raise ValueError(f"Model '{model_name}' not found in any app.")

            return model.objects.get(id=object_id)

        except ObjectDoesNotExist:
            raise ValueError(f"{model_name} object with id {object_id} does not exist.")

    def post(self, request):
        try:
            model_name = request.data["model"]
            object_id = request.data["object_id"]
            files = request.FILES.getlist("media[]")

            instance = self.get_model_instance(model_name, object_id)

            new_assets = []
            for file in files:
                asset = MediaAsset.objects.create(
                    file=file,
                    media_type=MediaAsset.MediaType.IMAGE,
                )
                instance.media.add(asset)
                new_assets.append(asset)

            return Response(
                {
                    "status": "success",
                    "message": "Media uploaded.",
                    "data": MediaAssetSerializer(new_assets, many=True).data,
                },
                status=status.HTTP_201_CREATED,
            )

        except ValueError as ve:
            return Response(
                {"status": "error", "message": str(ve)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as e:
            print(e)
            return Response(
                {"status": "error", "message": "Media upload failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def delete(self, request):
        try:
            model_name = request.data["model"]
            object_id = request.data["object_id"]
            media_id = request.data["media_id"]

            instance = self.get_model_instance(model_name, object_id)

            # validate media belongs to instance
            media = MediaAsset.objects.get(id=media_id)

            if not instance.media.filter(id=media.id).exists():
                return Response(
                    {"status": "error", "message": "Media not associated with object."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            instance.media.remove(media)
            media.delete()

            return Response(
                {"status": "success", "message": "Media deleted"},
                status=status.HTTP_200_OK,
            )

        except ValueError as ve:
            return Response(
                {"status": "error", "message": str(ve)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as e:
            print(e)
            return Response(
                {"status": "error", "message": "Media deletion failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
