import threading
from django.shortcuts import render
from django.utils import timezone
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from django.db import utils
from django.contrib import auth
from rest_framework.permissions import IsAuthenticated,AllowAny
from django.template.loader import render_to_string
from django.shortcuts import get_object_or_404
from django.views.generic.edit import FormView
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.views import View
from django.views.generic.base import TemplateView
from django.http import HttpResponseRedirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.academy.models import Modules, Topics
from apps.account.email_sender import EmailSender
from apps.account.threads import EmailThread
from apps.classrooms.serializers import AssignmentSerializer, AssignmentSubmissionSerializer, ClassroomSerializer, MessageSerializer, ModuleSerializer
from apps.instructor.models import Teacher
from apps.pay.models import PartnerCommisions
from apps.student.models import StudentCourses, StudentSchoolProfile
from apps.student.serializers import CategorySerializer, CourseSerializer
from apps.utils.email_sender import resend_sendmail
from .models import *
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth import login, logout
from django.utils.crypto import get_random_string
from sms import settings
from apps.authentication.models import User
from rest_framework.response import Response
from rest_framework.views import APIView, status

class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'


def contextObj(request):

    data = {}
    return data


class ClassRoom( APIView):
    def get(self, request):
        html = 'classrooms/students/classroom.html'

        context = contextObj(request)
        try:
            classroom_id = request.GET.get('id')
            classroom = ClassRooms.objects.get(id=classroom_id)
            if classroom.instructor == request.user:
                html = 'classrooms/instructors/classroom.html'
            else:
                try:
                    StudentCourses.objects.get(user=request.user,classroom=classroom)    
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
    serializer_class=MessageSerializer
    permission_classes = ([IsAuthenticated])


    def get(self,request):

        term = Term.objects.get(is_current = True)
        classroom_id = request.GET.get('classroom_id')
        messages  = Messages.objects.filter(classroom=classroom_id,)
        messages = MessageSerializer(messages,many=True).data
        return Response({'status':'success','messages':messages}, status=status.HTTP_200_OK)
    

    def post(self,request):
        term = Term.objects.get(is_current = True)
        message  = MessageSerializer(data=request.data)
        if message.is_valid():
            message = message.save(sender=request.user)
            messages  = Messages.objects.filter(classroom=message.classroom)
            messages = MessageSerializer(messages,many=True).data
            return Response({'status':'success','messages':messages}, status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':'Invalid data'}, status=status.HTTP_400_BAD_REQUEST)


class ClassRoomDashboard( APIView):
    def get(self, request):
        html = 'classrooms/students/classroom.html'

        context = contextObj(request)
        try:
            classroom_id = request.GET.get('id')
            classroom = ClassRooms.objects.get(id=classroom_id)
            if classroom.instructor == request.user:
                html = 'classrooms/instructors/classroom.html'
            else:
                try:
                    StudentCourses.objects.get(user=request.user,classroom=classroom)    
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


class ClassroomModules( APIView):

    def get(self, request):
        html = 'classrooms/instructors/curriculum.html'
        data = {}
        context = contextObj(request)
        classroom_id = request.GET.get('classroom_id')
        classroom = ClassRooms.objects.get(id=classroom_id)
        course = classroom.course
        modules = Modules.objects.filter(course=course,level=classroom.level)
        topics = Topics.objects.filter(module__course=course)
        context['course'] = course
        context['modules'] = modules
        context['topics'] = topics

        serialized_modules = ModuleSerializer(modules,many=True).data
        modules = render_to_string(html,context)
        data['modules'] = modules
        data['serialized_modules'] = serialized_modules
        data['success'] = True
        try:
            context['title'] = f"{course.name} | algoridm Academy"
        except AttributeError:
            pass
        return Response(data=data)


class ClassroomAssignmentsView( APIView):

    def get(self, request):
        html = 'classrooms/instructors/assignments.html'
        data = {}
        context = contextObj(request)
        classroom_id = request.GET.get('classroom_id')
        classroom = ClassRooms.objects.get(id=classroom_id)
        course = classroom.course
        assignments = ClassroomAssignments.objects.filter(classroom=classroom)
        context['assignments'] = assignments
        serialized_assignments = ClassroomAssignmentSerializer(assignments,many=True).data
        html_assignments = render_to_string(html,context)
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
        term = Term.objects.get(is_current = True)
        classroom_id = request.GET.get('classroom_id')
        assignments = Assignment.objects.filter(classroom = classroom_id).order_by('due_date')
        serializer = AssignmentSerializer(assignments, many=True).data
        classroom = ClassroomSerializer(Classroom.objects.get(id=classroom_id)).data
        return Response({"status": "success", "assignments": serializer,'classroom':classroom}, status=status.HTTP_200_OK)

    def post(self, request):
        user = request.user
        serializer = AssignmentSerializer(data=request.data)

        if serializer.is_valid():
            # term = Term.objects.get(is_current = True)
            serializer.save()   
            return Response(
                {"status": "success", "assignment": serializer.data},
                status=status.HTTP_201_CREATED
            )
        else:
            return Response(
                {"status": "error", "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )


    def put(self, request, *args, **kwargs):
        assignment_id = request.data["id"]
        school_id = request.data["school"]
        campus_id = request.data["campus"]
        class_id = request.data["classroom_class"]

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
                classroom_class=class_id,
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
    



class AssignmentDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        assignment_id = request.GET.get('assignment_id')
        try:
            assignment = Assignment.objects.get(id=assignment_id, teacher=Teacher.objects.get(user=request.user))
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
                teacher = Teacher.objects.get(user=request.user)
            )
        except Assignment.DoesNotExist:
            return Response(
                {"status": "error", "error": "Assignment not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        assignment.delete()
        return Response(
            {"status": "success",},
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
        assignment = Assignment.objects.get()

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
        ).select_related("student").order_by("student", "attempt_number")
        serializer = AssignmentSubmissionSerializer(submissions, many=True)
        return Response({"status": "success", "submissions": serializer.data})


class GradeSubmissionAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, assignment_pk, submission_pk):
        assignment = get_object_or_404(Assignment, pk=assignment_pk)
        if request.user not in assignment.classroom.teachers.all():
            return Response({"status": "error", "error": "Not authorized"}, status=status.HTTP_403_FORBIDDEN)

        submission = get_object_or_404(AssignmentSubmission, assignment_id=assignment_pk, pk=submission_pk)

        if not submission.is_latest():
            return Response(
                {"status": "error", "error": "Only latest attempt can be graded"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        submission.score = request.data.get("score")
        submission.feedback = request.data.get("feedback", "")
        submission.graded_by = request.user
        submission.graded_at = timezone.now()
        submission.save()

        serializer = AssignmentSubmissionSerializer(submission)
        return Response({"status": "success", "submission": serializer.data})
    permission_classes = [IsAuthenticated]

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
            assignments = Assignment.objects.filter(classroom__in=user.teaching_classes.all())
        else:
            assignments = Assignment.objects.filter(classroom__in=user.enrolled_classes.all())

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
                {"status": "error", "error": "Not authorized to create assignment in this class"},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = AssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(classroom=classroom)
        return Response({"status": "success", "assignment": serializer.data}, status=status.HTTP_201_CREATED)
    

class ClassroomsView(APIView):
    permission_classes = ([IsAuthenticated])


    def get(self,request):
        term = Term.objects.get(is_current = True)
        user_classrooms = list(Classroom.objects.filter(user=request.user,is_deleted= False))
        other_classrooms =Classroom.objects.filter(participants=request.user,is_deleted= False)
        for classroom in other_classrooms.all():
            user_classrooms.append(classroom)
        classrooms  = ClassroomSerializer(user_classrooms,many=True).data
        return Response({'status':'success','classrooms':classrooms}, status=status.HTTP_200_OK)
    

    def post(self,request):
        term = Term.objects.get(is_current = True)
        classroom  = ClassroomSerializer(data=request.data)
        if classroom.is_valid():
            classroom = classroom.save(term=term,user=request.user)
            classroom  = ClassroomSerializer(classroom).data
            return Response({'status':'success','classroom':classroom}, status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':str(classroom.errors)}, status=status.HTTP_400_BAD_REQUEST)


    def delete(self,request):
        try:
            classroom  = Classroom.objects.get(id=request.data['classroom_id'], user=request.user)
            classroom.delete()
            return Response({'status':'success'}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Classroom not found'}, status=status.HTTP_400_BAD_REQUEST)
        

class JoinClassroomView(APIView):
    permission_classes = ([IsAuthenticated])
    

    def put(self,request):
        try:
            classroom  = Classroom.objects.get(id=request.data['classroom_id'])
            if request.user not in classroom.participants.all():
                classroom.participants.add(request.user)
            classroom  = ClassroomSerializer(classroom).data
            return Response({'status':'success','classroom':classroom}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Classroom not found'}, status=status.HTTP_400_BAD_REQUEST)


class AddClasView(APIView):
    permission_classes = ([IsAuthenticated])
    

    def put(self,request):
        print(request.data)
        try:
            classroom  = Classroom.objects.get(id=request.data['classroom_id'])
            school_profiles = StudentSchoolProfile.objects.filter(school = request.data['school_id'], current_class = request.data['class_id'], campus = request.data['campus_id'])
            count = 0
            for profile in school_profiles:
                if profile.student.user not in classroom.participants.all():
                    classroom.participants.add(profile.student.user)
                    count+=1
            classroom  = ClassroomSerializer(classroom).data
            return Response({'status':'success','classroom':classroom,'count':count}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Classroom not found'}, status=status.HTTP_400_BAD_REQUEST)



class RemoveParticipantView(APIView):
    permission_classes = ([IsAuthenticated])
    

    def put(self,request):
        try:
            classroom  = Classroom.objects.get(id=request.data['classroom_id'])
            user= User.objects.get(id=request.data['user_id'])
            classroom.participants.remove(user)
            classroom  = ClassroomSerializer(classroom).data
            return Response({'status':'success','classroom':classroom}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Classroom not found'}, status=status.HTTP_400_BAD_REQUEST)
        
class ClassroomView(APIView):
    permission_classes = ([IsAuthenticated])


    def get(self,request):
        term = Term.objects.get(is_current = True)
        classroom_id = request.GET.get('classroom_id')
        try:
            classroom  = ClassroomSerializer(Classroom.objects.get(id=classroom_id, is_deleted= False)).data
            return Response({'status':'success','classroom':classroom}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'success','classroom':False}, status=status.HTTP_200_OK)


class InviteParticipantView(APIView):

    queryset = ParticipantInvite.objects.all()
    permission_classes = ([IsAuthenticated])


    def post(self,request):

        try:
            classroom_id = request.data['classroom_id']
            classroom = Classroom.objects.get(id=classroom_id,user=request.user, is_deleted= False)
        except ObjectDoesNotExist:
            return Response( {'status':'error','error':'Classroom not found'},status=status.HTTP_404_NOT_FOUND)
        # try:
        #     ParticipantInvite.objects.get(classroom=classroom_id,email=email,is_accepted=False,is_rejected=False,is_deleted = False)
        #     return Response( {'status':'error','error':'You sent an invite already'},status=status.HTTP_400_BAD_REQUEST)
        # except ObjectDoesNotExist:
        try:
            email = str(request.data['participant_email']).lower()
            participant_invite = ParticipantInvite.objects.create(email=email,classroom=classroom,invited_by = request.user)
            invite_email_template = 'classrooms/participant_invite_email.html'
            context = {}
            # context['participant'] = participant        
            context['classroom'] = classroom   
            context['url'] = f'{settings.HOST_URL}/e-classrooms/{classroom.id}'
            message = render_to_string(invite_email_template,context)
            subject= "Classroom Invitation - SchoolMummy"
            threading.Thread(target=resend_sendmail,args=(subject, [email], message,)).start()
            return Response( {'status':'success',},status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            return Response({'status':'error', 'error':str(e)},status=status.HTTP_400_BAD_REQUEST)

