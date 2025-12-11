# academy/views.py
import threading
import random
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.template.loader import render_to_string
from django.contrib import messages
from django.shortcuts import get_object_or_404
from django.db.models import Q
from apps.classrooms.models import Assignment, AssignmentSubmission, Messages
from apps.classrooms.serializers import AssignmentSerializer, AssignmentSubmissionSerializer, MessageSerializer
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from rest_framework import status

# serializers & models used across your 3 parts
from apps.academy.serializers import (
    AcademicCyleSerializer, CampusSerializer, LessonSerializer, ModuleSerializer, SchoolClassSerializer, DepartmentSerializer, FacultySerializer, ReportSerializer, SchoolClassSerializer, SchoolSerializer,
    SectionSerializer, SessionSerializer, StudentSchoolProfileSerializer, SubjectSerializer, TeacherCampusProfileSerializer, TeacherClassProfileSerializer,
    TeacherInviteSerializer, TeacherSchoolProfileSerializer,
    TeacherInviteSerializer, TeacherSchoolProfileSerializer,
    CampusSerializer, SchoolClassSerializer, SchoolSerializer,
    SectionSerializer, SessionSerializer, StudentSchoolProfileSerializer, SubjectSerializer,
    TeacherInviteSerializer, TeacherSchoolProfileSerializer,
    TeacherInviteSerializer, TeacherSchoolProfileSerializer,
    StudentSerializer,OrganizationSerializer, TestTypeSerializer, TopicSerializer
)
from apps.administrator.serializers import (
    ReportPinSerializer, ReportSerializer as AdminReportSerializer, ScoreSerializer as AdminScoreSerializer
)
from apps.authentication.serializers import UserSerializer
from apps.instructor.serializer import JoinRequestSerializer

from apps.administrator.models import Administrator
from apps.administrator.models import Administrator
from apps.authentication.models import Profile, User
from apps.instructor.models import JoinRequest, TeacherCampusProfile, TeacherClassProfile, TeacherSchoolProfile
from apps.student.models import Report, ReportPin, Score, Student, StudentSchoolProfile
from apps.utils.email_sender import resend_sendmail

from .models import *    # your academy models (School, Campus, SchoolClass, Session, AcademicCycle, Section, Feedback, PromotionRule, etc)
from sms import settings
from rest_framework import status
from rest_framework_simplejwt.authentication import JWTAuthentication
from django.utils.text import slugify
from time import time

# ---------------------------------------------------------
# Helper utilities (kept from your original file)
# ---------------------------------------------------------
class InstructorCheck():
    def __init__(self) -> None:
        pass

    def dispatch(self, request, *args, **kwargs):
        try:
            self.instructor = Teacher.objects.get(user=request.user)
            return super().dispatch(request, *args, **kwargs)
        except ObjectDoesNotExist:
            messages.error(request, "You do not have teacher profile which is required to access the page you requested")
            return PermissionDenied().dispatch(request)

def getUser(userId):
    try:
        return User.objects.get(id = userId)
    except ObjectDoesNotExist:
        return False
    
def campus_admin_teacher_or_school_owner_check_decorator(func):
    def wrapper(self, request, *args, **kwargs):
        # accept school_id/campus_id from GET or POST (body)
        if request.method == "GET":
            school_id = request.GET.get('school_id')
            campus_id = request.GET.get('campus_id')
        else:
            school_id = request.data.get('school_id')
            campus_id = request.data.get('campus_id')
        try:
            # owner of school
            School.objects.get(id=school_id, user=request.user)
        except Exception:
            # fallback to campus admin
            try:
                TeacherCampusProfile.objects.get(campus__school=school_id, campus=campus_id, user=request.user, is_admin=True, is_deleted=False)
            except Exception:
                return Response({'status': 'error', 'error': 'Unauthorized'}, status=status.HTTP_404_NOT_FOUND)
        return func(self, request, *args, **kwargs)
    return wrapper


def get_admin(request):
    return Profile.objects.get(user=request.user, is_admin=True)


def get_all_students(request):
    try:
        campus_id = request.data['campus_id']
        students = Student.objects.filter(campus=campus_id)
    except KeyError:
        school_id = request.data.get('school_id')
        if school_id:
            students = Student.objects.filter(campus__school=school_id)
        else:
            students = Student.objects.none()
    return StudentSerializer(students, many=True).data


# def get_all_school_profiles(request):
#     profiles = TeacherSchoolProfile.objects.filter(user=request.user, is_deleted = False)
#     return TeacherSchoolProfileSerializer(profiles, many=True).data


def get_all_school_profiles(request):
    try:
        schools = School.objects.filter(
            Q(user=request.user)
            | Q(teacher_school_profiles__user=request.user,
                teacher_school_profiles__is_deleted=False,
                teacher_school_profiles__is_admin=True)
            | Q(teacher_campus_profiles__user=request.user,
                teacher_campus_profiles__is_deleted=False,
                teacher_campus_profiles__is_admin=True),
            is_deleted=False
        ).distinct()
        schools = SchoolSerializer(schools, many=True).data
        return schools
    except Exception as e:
        print('error is ',e)
        return []


class CustomLoginRequiredMixin:
    redirect_field_name = 'go_to'


def get_redirect_url(request):
    return request.META.get('QUERY_STRING', '')


# ---------------------------------------------------------
# Basic data endpoints (Classes, Sections, Subjects)
# ---------------------------------------------------------
class ClassesView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        classes = SchoolClassSerializer(SchoolClass.objects.all().order_by('level'), many=True).data
        return Response({'status': 'success', 'classes': classes}, status=status.HTTP_200_OK)


class SectionsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        sections = SectionSerializer(Section.objects.all(), many=True).data
        return Response({'status': 'success', 'sections': sections}, status=status.HTTP_200_OK)


class SemestersView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        subjects = SubjectSerializer(Subject.objects.all(), many=True).data
        return Response({'status': 'success', 'subjects': subjects}, status=status.HTTP_200_OK)

class SubjectsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        subjects = SubjectSerializer(Subject.objects.all(), many=True).data
        return Response({'status': 'success', 'subjects': subjects}, status=status.HTTP_200_OK)

class TestTypesView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        test_types = TestTypeSerializer(TestType.objects.all(), many=True).data
        return Response({'status': 'success', 'test_types': test_types}, status=status.HTTP_200_OK)


# ---------------------------------------------------------
# Scores CRUD (your original "Scores" class merged & cleaned)
# ---------------------------------------------------------

class ScoresView(APIView):
    permission_classes = ([IsAuthenticated])
    def get(self, request):
        academic_cycle_id = request.GET.get('academic_cycle_id')
        class_id = request.GET.get('class_id')
        subject_id = request.GET.get('subject_id')
        qs = Score.objects.filter(student_school_profile__is_deleted=False)

        if academic_cycle_id:
            qs = qs.filter(academic_cycle=academic_cycle_id)
        if class_id:
            qs = qs.filter(school_class=class_id)
        if subject_id:
            qs = qs.filter(subject=subject_id)

        serialized = AdminScoreSerializer(qs, many=True).data
        return Response({'scores': serialized, 'status': 'success'})

    def post(self, request):
        # validate student_school_profile exists for school & campus
        try:
            ssp = StudentSchoolProfile.objects.get(
                id=request.data['student_school_profile'],
                campus=request.data['campus_id'],
                school=request.data['school_id'],
                is_deleted=False
            )
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Student School Profile not found'}, status=status.HTTP_404_NOT_FOUND)

        # attach correct PK in payload expected by serializer
        serializer = AdminScoreSerializer(data=request.data)
        if serializer.is_valid():
            try:
                score = serializer.save()
            except Exception as e:
                err_text = "Student's Score already added!" if 'unique' in str(e).lower() else str(e)
                return Response({'status': 'error', 'error': err_text}, status=status.HTTP_400_BAD_REQUEST)

            # ensure report links the score
            report, _ = Report.objects.get_or_create(student_school_profile=ssp, academic_cycle=score.academic_cycle, school_class=score.school_class)
            if score not in report.scores.all():
                report.scores.add(score)

            scores = AdminScoreSerializer(Score.objects.filter(school_class=score.school_class, academic_cycle=score.academic_cycle,subject=score.subject, student_school_profile__is_deleted=False), many=True).data
            return Response({'status': 'success', 'scores': scores}, status=status.HTTP_200_OK)

        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        try:
            score = Score.objects.get(id=request.data['id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Score not found'}, status=status.HTTP_404_NOT_FOUND)

        serializer = AdminScoreSerializer(instance=score, data=request.data)
        if serializer.is_valid():
            try:
                score = serializer.save()
            except Exception as e:
                err_text = "Student's Score already added!" if 'unique' in str(e).lower() else str(e)
                return Response({'status': 'error', 'error': err_text})
            scores = AdminScoreSerializer(Score.objects.filter(school_class=score.school_class, academic_cycle=score.academic_cycle, subject=score.subject, student_school_profile__is_deleted=False), many=True).data
            return Response({'status': 'success', 'scores': scores})
        return Response({'status': 'error', 'error': serializer.errors})

    def delete(self, request):
        try:
            score = Score.objects.get(id=request.data['id'])
            school_class = score.school_class
            academic_cycle = score.academic_cycle
            score.delete()
            scores = AdminScoreSerializer(Score.objects.filter(school_class=school_class, academic_cycle=academic_cycle, subject=score.subject, student_school_profile__is_deleted=False), many=True).data
            return Response({'status': 'success', 'scores': scores})
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Score does not exist'})


# ---------------------------------------------------------
# Join requests & invitations (merged)
# ---------------------------------------------------------
class JoinRequestView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        # admin view: see join requests for the schools where user is owner
        try:
            join_request = JoinRequest.objects.get(id=request.GET.get('id'), school__user=request.user, is_deleted=False)
            serialized = JoinRequestSerializer(join_request, many=False).data
            return Response({'request': serialized, 'status': 'success'}, status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response({'error': 'Request not found', 'status': 'error'}, status=status.HTTP_404_NOT_FOUND)

    def post(self, request):
        # create join request (teacher)
        try:
            JoinRequest.objects.get(school=request.data['school'], user=request.user, is_accepted=False, is_rejected=False, is_deleted=False)
            return Response({'status': 'error', 'error': 'You already have a pending request'}, status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            pass

        serializer = JoinRequestSerializer(data=request.data)
        if serializer.is_valid():
            join_request = serializer.save()
            # notify school admin
            try:
                school_admin = Administrator.objects.get(user=join_request.school.user).user
                join_email_template = 'instructor/join_request_email.html'
                context = {'teacher': join_request.user, 'school_admin': school_admin, 'url': f'{settings.HOST_URL}/join-request/{join_request.id}'}
                message = render_to_string(join_email_template, context)
                subject = "Teacher Join Request"
                threading.Thread(target=resend_sendmail, args=(subject, [school_admin.email], message,)).start()
            except Exception:
                pass
            return Response({'status': 'success'}, status=status.HTTP_202_ACCEPTED)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------
# Teacher / school profile endpoints (merged)
# ---------------------------------------------------------
# class SchoolProfilesView(APIView):
#     permission_classes = ([IsAuthenticated])

#     def get(self, request):
#         return Response({'profiles': get_all_school_profiles(request), 'status': 'success'}, status=status.HTTP_202_ACCEPTED)
    

class TeacherSchoolProfilesView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school_id = request.GET.get('school_id')
            teacher_id = request.GET.get('teacher_id')
            if school_id and teacher_id:
                profile = TeacherSchoolProfile.objects.get(user=teacher_id, school=school_id, is_deleted = False)
                profile = TeacherSchoolProfileSerializer(profile).data
                return Response({'profile': profile, 'status': 'success'}, status=status.HTTP_200_OK)
            else:
                profiles = TeacherSchoolProfile.objects.filter(user=request.user, is_deleted = False)
                profiles = TeacherSchoolProfileSerializer(profiles, many= True).data
                return Response({'profiles': profiles, 'status': 'success'}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Teacher profile not found for this school'}, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------
# Student creation / management (merged, single StudentView)
# ---------------------------------------------------------
class StudentView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        # list students (filter by campus or school)
        return Response({'status': 'success', 'students': get_all_students(request)}, status=status.HTTP_200_OK)

    def post(self, request):
        # create user + student, similar to your code
        # build unique sidn and email
        campus = None
        school = None
        school_class = None
        
        if request.POST.get('campus'):
            campus = Campus.objects.get(id=request.data['campus'])
        if request.POST.get('school'):
            school = School.objects.get(id=request.data['school'])
        if request.POST.get('school_class'):
            try:

                school_class = SchoolClass.objects.get(id=request.data['school_class'])
            except Exception as e:
                return Response({'status': 'error', 'error': 'Student class not found'}, status=status.HTTP_400_BAD_REQUEST)

        school_initials = ''.join([w[0] for w in school.name.strip().split(' ') if w]).upper()
        sidn = f'{school_initials}{str(round(random.random() * 9999999999999999))[:10]}'.lower()
        password = str(round(random.random() * 9999999999999999))[:6]
        request.data['email'] = f'{sidn}@schoolmummy.com'
        request.data['username'] = sidn
        request.data['is_active'] = 1
        request.data['password'] = password
        request.data['sidn'] = sidn

        user_serializer = UserSerializer(data=request.data)
        if not user_serializer.is_valid():
            return Response({'status': 'error', 'error': str(user_serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)

        user = user_serializer.save()
        request.data['user'] = user.pk
        request.data['created_by'] = request.user.pk
        request.data['is_admin_created'] = True

        # student_serializer = StudentSerializer(data=request.data, partial= True)
        # if student_serializer.is_valid():
        #     try:
        #         student = student_serializer.save(campus=campus)
        #     except Exception as e:
        #         user.delete()
        #         return Response({'status': 'error', 'error': "An error occurred. Try again later."}, status=status.HTTP_400_BAD_REQUEST)

        #     # update profile flags
        try:
            # profile_serializer= ProfileSerializer(data = request.data, partial = True)
            # if profile_serializer.is_valid():
            #     profile = profile_serializer.save(user = user, is_student= True)
            # else:
            #     return Response({'status': 'error', 'error': "An error occurred. Try again later."}, status=status.HTTP_400_BAD_REQUEST)
            if school_class:
                school_class_profile,_ = StudentClassProfile.objects.get_or_create(
                    user=user,
                    school=school,
                    is_deleted=False,
                    campus=campus,
                    is_current = True,
                    school_class=school_class
                )
            student_school_profile,_ = StudentSchoolProfile.objects.get_or_create(
                user=user,
                school=school,
                is_deleted=False,
                campus=campus,
            )
            return Response({'status': 'success', 'student_school_profile':StudentSchoolProfileSerializer(student_school_profile).data, 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        except Exception as e:
            print(e)
            user.delete()
            return Response({'status': 'error', 'error': "An error occurred. Try again later."}, status=status.HTTP_400_BAD_REQUEST)

        # else:
        #     user.delete()
        #     return Response({'status': 'error', 'error': str(student_serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        # update student & profile
        try:
            student_school_profile = StudentSchoolProfile.objects.get(user=request.data['user'], school=request.data['school_id'], is_deleted =False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Student school profile not found'}, status=status.HTTP_404_NOT_FOUND)

        user =student_school_profile.user

        serialized_profile = StudentSchoolProfileSerializer(instance=student_school_profile, data=request.data, partial=True)
        serialized_user = UserSerializer(instance=user, data=request.data, partial=True)

        if not serialized_user.is_valid():
            return Response({'status': 'error', 'error': str(serialized_user.errors)}, status=status.HTTP_400_BAD_REQUEST)
        if not serialized_profile.is_valid():
            return Response({'status': 'error', 'error': str(serialized_profile.errors)}, status=status.HTTP_400_BAD_REQUEST)

        serialized_profile.save()
        serialized_user.save()
        school_class = None
        campus = None
        if request.POST.get('campus_id'):
            campus = Campus.objects.get(id=request.data['campus_id'])
        if request.POST.get('school_id'):
            school = School.objects.get(id=request.data['school_id'])
        else:
            return Response({'status': 'error', 'error': 'School id is required'}, status=status.HTTP_400_BAD_REQUEST)
        if request.POST.get('school_class'):
            try:

                school_class = SchoolClass.objects.get(id=request.data['school_class'])
            except Exception as e:
                return Response({'status': 'error', 'error': 'Student class not found'}, status=status.HTTP_400_BAD_REQUEST)
        if school_class and school:

            StudentClassProfile.objects.filter(
                user=student_school_profile.user,
                school=school,
                is_deleted=False,
                is_current=True
            ).exclude(school_class=school_class).update(is_current=False)

            class_profile,_ = StudentClassProfile.objects.get_or_create(
                user=student_school_profile.user,
                school=school,
                is_deleted=False,
                is_current = True,
                school_class=school_class
            )
            class_profile.campus = campus
            class_profile.save()
        return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)

    def delete(self, request):
        # confirm the caller is campus admin for that school
        school_id = request.data['school_id']
        try:
            school = School.objects.get(id=school_id, user = request.user)
        except ObjectDoesNotExist:
            try:
                teacher_campus_profile = TeacherCampusProfile.objects.get(user=request.user, school=school_id, is_admin = True, campus=request.data['campus_id'], is_deleted=False)
                school = teacher_campus_profile.school
            except ObjectDoesNotExist:
                return Response({'error': 'You are not authorized to perform this action', 'status': 'error'}, status=status.HTTP_403_FORBIDDEN)

        student_profiles = StudentSchoolProfile.objects.filter(id=request.data['student_id'], school=school_id, is_deleted=False)
        if not student_profiles.exists():
            return Response({'error': 'Student not found', 'status': 'error'}, status=status.HTTP_404_NOT_FOUND)

        ssp = student_profiles.first()
        if ssp.is_deleted:
            return Response({'error': 'Student already removed', 'status': 'error'}, status=status.HTTP_400_BAD_REQUEST)
        if not ssp.student.user.is_active:
            return Response({'error': 'Student already removed', 'status': 'error'}, status=status.HTTP_400_BAD_REQUEST)

        # if student.created by admin and has no other active profiles -> mark student deleted, else remove profile
        other_profiles = StudentSchoolProfile.objects.filter(student=ssp.student, is_deleted=False).exclude(school=ssp.school)
        if ssp.student.is_admin_created and not other_profiles.exists():
            ssp.student.is_deleted = True
            ssp.student.save()

        student_profiles.update(is_deleted=True)
        return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_202_ACCEPTED)


# ---------------------------------------------------------
# Remove student & teacher endpoints (merged)
# ---------------------------------------------------------


class RemoveTeacherFromSchool(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def delete(self, request):
        # permission: must be school owner/admin (original code had checks)
        try:
            teacher_school_profiles = TeacherSchoolProfile.objects.filter(id=request.data['teacher_id'], school__user=request.user, school_id=request.data['school_id'], is_deleted=False)
            teacher_school_profiles.delete()
            return Response({'profiles': get_all_school_profiles(request), 'status': 'success'}, status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            return Response({'status': 'error', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------
# Teacher assignment endpoints (lots of logic preserved)
# ---------------------------------------------------------
class AssignTeacherToSchool(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        school_id = request.data['school_id']
        campus_ids = request.data['campus_ids']
        user_id = request.data['user_id']

        try:
            school = School.objects.get(id=school_id, user=request.user)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'School not found or you are not owner'}, status=status.HTTP_404_NOT_FOUND)

        try:
            TeacherSchoolProfile.objects.get(user=user_id, school=school, is_deleted=False)
            return Response({'error': 'Teacher already assigned to this school', 'status': 'error'}, status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            # remove previous assignments and create new ones
            TeacherSchoolProfile.objects.filter(school__user=request.user, user=user_id).delete()
            TeacherCampusProfile.objects.filter(school__user=request.user, user=user_id).delete()
            teacher_school_profile = TeacherSchoolProfile.objects.create(user=User.objects.get(id=user_id), school=school)
            for campus_id in campus_ids:
                campus = Campus.objects.get(id=campus_id)
                TeacherCampusProfile.objects.get_or_create(user=User.objects.get(id=user_id), school=school, is_deleted=False, campus=campus)
        return Response({'status': 'success', 'profiles': get_all_school_profiles(request)})


class AssignTeacherToCampus(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        campus_ids = request.data['campus_ids']
        teacher_id = request.data['teacher_id']
        school_id = request.data['school_id']
        try:
            teacher_school_profile = TeacherSchoolProfile.objects.get(user=teacher_id, school=school_id, is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Teacher Profile not found for this school'}, status=status.HTTP_404_NOT_FOUND)

        existing = TeacherCampusProfile.objects.filter(user=teacher_school_profile.user, school=teacher_school_profile.school, is_deleted=False)
        # delete class assignments for campuses removed
        # TeacherClassProfile.objects.filter(campus__in=campus_ids, user=teacher_school_profile.user).delete()
        print(request.data)
        for campus in existing:
            if campus.id not in campus_ids:
                campus.delete()
        for campus_id in campus_ids:
            try:
                campus = Campus.objects.get(id=campus_id)
                TeacherCampusProfile.objects.get_or_create(user=teacher_school_profile.user, campus=campus, school=teacher_school_profile.school, is_deleted=False)
                print('Got here')
            except ObjectDoesNotExist:
                pass
        return Response({'status': 'success', 'profiles': get_all_school_profiles(request)})


class MakeAdminCampus(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        campus_ids = request.data['campus_ids']
        teacher_id = request.data['teacher_id']
        school_id = request.data['school_id']

        try:
            teacher_school_profile = TeacherSchoolProfile.objects.get(user=teacher_id, school=school_id)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Teacher Profile not found for this school'}, status=status.HTTP_404_NOT_FOUND)

        # clear previous admin flags
        for campus in Campus.objects.filter(school=teacher_school_profile.school.id):
            if teacher_school_profile.user in campus.admins.all():
                campus.admins.remove(teacher_school_profile.user)
        TeacherCampusProfile.objects.filter(user=teacher_school_profile.user, campus__school=school_id, is_deleted=False).update(is_admin=False)

        for campus_id in campus_ids:
            try:
                campus = Campus.objects.get(id=campus_id, school=school_id)
                tcp = TeacherCampusProfile.objects.get(user=teacher_school_profile.user, campus=campus_id, is_deleted=False)
                tcp.is_admin = True
                tcp.save()
                if teacher_school_profile.user not in campus.admins.all():
                    campus.admins.add(teacher_school_profile.user)
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'Teacher campus Profile not found for this school'}, status=status.HTTP_404_NOT_FOUND)

        return Response({'status': 'success', 'profiles': get_all_school_profiles(request)})


class AssignTeacherToClass(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        teacher_id = request.data.get('teacher_id')
        class_ids = request.data.get('class_ids')
        campus_id = request.data.get('campus_id')
        school_id = request.data.get('school_id')
        try:
            if school_id:
                school = School.objects.get(id = school_id)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'School or Campus not found'}, status=status.HTTP_404_NOT_FOUND)
        if campus_id:
            campus = Campus.objects.get(id= campus_id)
        else:
            campus = None

        try:
            teacher_school_profile = TeacherSchoolProfile.objects.get(user=teacher_id, school=school_id, is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Teacher Profile or Campus Profile not found'}, status=status.HTTP_404_NOT_FOUND)
        teacher = getUser(teacher_id)
        print(class_ids)
        for class_id in class_ids:
            school_class = SchoolClass.objects.get(id=class_id)
            TeacherClassProfile.objects.get_or_create(school=school if school else None, campus=campus if campus else None, 
                                                      user=teacher, school_class=school_class, is_deleted = False)
            # if teacher not in classroom.admins.all():
            #     classroom.admins.add(teacher_school_profile.user)
        return Response({'status': 'success', 'profiles': get_all_school_profiles(request)})


class AssignSubjectToTeacher(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        teacher_id = request.data['teacher_id']
        subject_ids = request.data['subject_ids']
        class_id = request.data['class_id']
        campus_id = request.data['campus_id']
        school_id = request.data['school_id']

        try:
            teacher_school_profile = TeacherSchoolProfile.objects.get(user=teacher_id, school=school_id, is_deleted=False)
            teacher_campus_profile = TeacherCampusProfile.objects.get(user=teacher_school_profile.user, school=school_id, campus=campus_id, is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Teacher profile or campus profile not found'}, status=status.HTTP_404_NOT_FOUND)

        try:
            teacher_class = TeacherClassProfile.objects.get(campus=campus_id, school_class=class_id, user=teacher_campus_profile.user, is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Teacher class profile not found'}, status=status.HTTP_404_NOT_FOUND)

        teacher_class.subjects.clear()
        for subject_id in subject_ids:
            try:
                teacher_class.subjects.add(Subject.objects.get(id=subject_id))
            except Exception as e:
                return Response({'status': 'error', 'error': str(e)})
        return Response({'status': 'success', 'profiles': get_all_school_profiles(request)})


# ---------------------------------------------------------
# Teacher professional / profile endpoints
# ---------------------------------------------------------
class TeacherProfessional(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        return Response({'profiles': get_all_school_profiles(request), 'status': 'success'}, status=status.HTTP_202_ACCEPTED)

    def put(self, request):
        try:
            teacher = Teacher.objects.get(user=request.user, is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Teacher not found'}, status=status.HTTP_404_NOT_FOUND)

        serializer = TeacherSchoolProfileSerializer(instance=teacher, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------
# Student reports / report endpoints (merged)
# ---------------------------------------------------------
class StudentReportsView(APIView):
    permission_classes = ([IsAuthenticated])


    # @campus_admin_teacher_or_school_owner_check_decorator

    def get(self, request):
        # teacher view of student's reports

        try:
            ssp = StudentSchoolProfile.objects.get(id=request.GET.get('student_id'), is_deleted=False)
            reports = ReportSerializer(Report.objects.filter(student_school_profile=ssp.id, student_school_profile__school=request.GET.get('school_id')), many=True).data
            return Response({'status': 'success', 'reports': reports}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'student not found'}, status=status.HTTP_400_BAD_REQUEST)


class StudentReportEditView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def put(self, request):
        # update report (teacher or admin)
        user_profile = Profile.objects.get(user=request.user)
        if user_profile.is_admin:
            try:
                School.objects.get(user=request.user, id=request.data['school_id'])
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'You are not authorized to perform this action'}, status=status.HTTP_403_FORBIDDEN)
        else:
            try:
                TeacherSchoolProfile.objects.get(user=request.user, school=request.data['school_id'], is_deleted=False)
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'You are not authorized to perform this action'}, status=status.HTTP_403_FORBIDDEN)

        try:
            report = Report.objects.get(id=request.data['report_id'], student_school_profile=request.data['student_id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Report not found'}, status=status.HTTP_404_NOT_FOUND)

        serializer = AdminReportSerializer(instance=report, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({'status': 'success'}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------
# Report pins, dashboard, invites, campus profile, school views (kept)
# ---------------------------------------------------------
class ReportPinView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    @campus_admin_teacher_or_school_owner_check_decorator
    def get(self, request):
        pins = ReportPin.objects.filter(campus=request.GET.get('campus_id'), campus__school=request.GET.get('school_id'), is_used=False)
        serialized_pin = ReportPinSerializer(pins, many=True).data
        return Response({'pins': serialized_pin, 'status': 'success'}, status=status.HTTP_200_OK)

    @campus_admin_teacher_or_school_owner_check_decorator
    def post(self, request):
        campus_id = request.data['campus_id']
        number = int(request.data.get('number', 1))
        for x in range(number):
            ReportPin.objects.create(campus=Campus.objects.get(id=campus_id))
        pins = ReportPin.objects.filter(campus=campus_id, is_used=False)
        serialized_pin = ReportPinSerializer(pins, many=True).data
        return Response({'pins': serialized_pin, 'status': 'success'}, status=status.HTTP_200_OK)


class DashboardView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        join_requests = JoinRequestSerializer(JoinRequest.objects.filter(school__user=request.user).order_by('-date_time_added'), many=True).data
        teachers = TeacherSchoolProfileSerializer(TeacherSchoolProfile.objects.filter(school__user=request.user, is_deleted=False), many=True).data
        students = StudentSerializer(Student.objects.filter(campus__school__user=request.user, is_deleted=False), many=True).data
        schools = SchoolSerializer(School.objects.filter(user=request.user, is_deleted=False), many=True).data
        dashboard = {
            'teacher_join_requests': join_requests,
            'students': students,
            'teachers': teachers,
            'profiles': schools
        }
        return Response({'dashboard': dashboard, 'status': 'success'}, status=status.HTTP_200_OK)



class TeacherInviteView(APIView):

    queryset = TeacherInvite.objects.all()
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            invitation = TeacherInvite.objects.get(id=request.GET.get('invite_id'), email = request.user.email)
            serialized_invitation = TeacherInviteSerializer(invitation,many=False).data
            return Response( {'invitation':serialized_invitation, 'status':'success',},status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response( {'error':'Invitation not found', 'status':'error',},status=status.HTTP_404_NOT_FOUND)


    def post(self, request):
        action = request.data['action']
        try:
            invitation = TeacherInvite.objects.get(id=request.data['invite_id'],email = request.user.email)
            if invitation.is_accepted:
                return Response( {'error':'Invitation already accepted', 'status':'error',},status=status.HTTP_404_NOT_FOUND)
            elif invitation.is_rejected:
                return Response( {'error':'Invitation already rejected', 'status':'error',},status=status.HTTP_404_NOT_FOUND)
        except ObjectDoesNotExist:
            return Response( {'error':'Invitation not found', 'status':'error',},status=status.HTTP_404_NOT_FOUND)

        if action == 'accept':
            invitation.is_accepted = True
            # teacher = Teacher.objects.get(user__email=invitation.email)
            try:
                TeacherSchoolProfile.objects.get(user__email =invitation.email, school=invitation.school,is_deleted= False )
                return Response( {'error':'Teacher already added', 'status':'error',},status=status.HTTP_202_ACCEPTED)
            except ObjectDoesNotExist:
                school_profile = TeacherSchoolProfile.objects.create(user = request.user, school=invitation.school )
                join_email_template = 'instructor/invitation_accepted_email.html'
                context = {}
                context['teacher'] = request.user       
                context['admin'] = invitation.school.user        
                context['url'] = f'{settings.HOST_URL}/teacher/{invitation.school.id}/{school_profile.id}'
                message = render_to_string(join_email_template,context)
                subject= "Invitation Accepted - SchoolMummy"
                threading.Thread(target=resend_sendmail,args=(subject, [invitation.school.user.email], message,)).start()   

        elif action == 'reject':
            invitation.is_rejected = True
            join_email_template = 'instructor/invitation_rejected_email.html'
            context = {}
            context['teacher'] = UserSerializer(request.user).data       
            context['admin'] = invitation.school.user        
            message = render_to_string(join_email_template,context)
            subject= "Invitation Rejected - SchoolMummy"
            threading.Thread(target=resend_sendmail,args=(subject, [invitation.school.user.email], message,)).start()    
        invitation.save()
        return Response( {'profiles':get_all_school_profiles(request), 'status':'success','is_accepted':action=='accept'},status=status.HTTP_202_ACCEPTED)
    



class TeacherInviteView(APIView):

    queryset = TeacherInvite.objects.all()
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            invitation = TeacherInvite.objects.get(id=request.GET.get('invite_id'), email = request.user.email)
            serialized_invitation = TeacherInviteSerializer(invitation,many=False).data
            return Response( {'invitation':serialized_invitation, 'status':'success',},status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response( {'error':'Invitation not found', 'status':'error',},status=status.HTTP_404_NOT_FOUND)


    def post(self, request):
        action = request.data['action']
        try:
            invitation = TeacherInvite.objects.get(id=request.data['invite_id'],email = request.user.email)
            if invitation.is_accepted:
                return Response( {'error':'Invitation already accepted', 'status':'error',},status=status.HTTP_404_NOT_FOUND)
            elif invitation.is_rejected:
                return Response( {'error':'Invitation already rejected', 'status':'error',},status=status.HTTP_404_NOT_FOUND)
        except ObjectDoesNotExist:
            return Response( {'error':'Invitation not found', 'status':'error',},status=status.HTTP_404_NOT_FOUND)

        if action == 'accept':
            invitation.is_accepted = True
            # teacher = Teacher.objects.get(user__email=invitation.email)
            try:
                TeacherSchoolProfile.objects.get(user__email =invitation.email, school=invitation.school,is_deleted= False )
                return Response( {'error':'Teacher already added', 'status':'error',},status=status.HTTP_202_ACCEPTED)
            except ObjectDoesNotExist:
                school_profile = TeacherSchoolProfile.objects.create(user = request.user, school=invitation.school )
                join_email_template = 'instructor/invitation_accepted_email.html'
                context = {}
                context['teacher'] = request.user       
                context['admin'] = invitation.school.user        
                context['url'] = f'{settings.HOST_URL}/teacher/{invitation.school.id}/{school_profile.id}'
                message = render_to_string(join_email_template,context)
                subject= "Invitation Accepted - SchoolMummy"
                threading.Thread(target=resend_sendmail,args=(subject, [invitation.school.user.email], message,)).start()   

        elif action == 'reject':
            invitation.is_rejected = True
            join_email_template = 'instructor/invitation_rejected_email.html'
            context = {}
            context['teacher'] = UserSerializer(request.user).data       
            context['admin'] = invitation.school.user        
            message = render_to_string(join_email_template,context)
            subject= "Invitation Rejected - SchoolMummy"
            threading.Thread(target=resend_sendmail,args=(subject, [invitation.school.user.email], message,)).start()    
        invitation.save()
        return Response( {'profiles':get_all_school_profiles(request), 'status':'success','is_accepted':action=='accept'},status=status.HTTP_202_ACCEPTED)
    

class InviteTeacherView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        email = str(request.data['teacher_email']).lower()
        school_id = request.data.get('school_id')
        try:
            school = School.objects.get(id=school_id, user=request.user)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'School not found'}, status=status.HTTP_404_NOT_FOUND)

        # try:
        #     TeacherInvite.objects.get(school=school_id, email=email, is_accepted=False, is_rejected=False, is_deleted=False)
        #     return Response({'status': 'error', 'error': 'You sent an invite already'}, status=status.HTTP_400_BAD_REQUEST)
        # except ObjectDoesNotExist:
        teacher_invite = TeacherInvite.objects.get_or_create(email=email, school=school, invited_by=request.user,is_accepted=False, is_rejected=False, is_deleted=False)[0]
        invite_email_template = 'academy/teacher_invite_email.html'
        context = {'school': school, 'url': f'{settings.HOST_URL}/business/school/invite/{teacher_invite.id}'}
        message = render_to_string(invite_email_template, context)
        subject = "School Invitation - SchoolMummy"
        threading.Thread(target=resend_sendmail, args=(subject, [email], message,)).start()
        return Response({'status': 'success'}, status=status.HTTP_202_ACCEPTED)


class InviteStudentView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        email = str(request.data['student_email']).lower()
        school_id = request.data.get('school_id')
        try:
            school = School.objects.get(id=school_id, user=request.user)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'School not found'}, status=status.HTTP_404_NOT_FOUND)

        # try:
        #     studentInvite.objects.get(school=school_id, email=email, is_accepted=False, is_rejected=False, is_deleted=False)
        #     return Response({'status': 'error', 'error': 'You sent an invite already'}, status=status.HTTP_400_BAD_REQUEST)
        # except ObjectDoesNotExist:
        student_invite = StudentInvite.objects.get_or_create(email=email, school=school, invited_by=request.user,is_accepted=False, is_rejected=False, is_deleted=False)[0]
        invite_email_template = 'academy/student_invite_email.html'
        context = {'school': school, 'url': f'{settings.HOST_URL}/school/invite/{student_invite.id}'}
        message = render_to_string(invite_email_template, context)
        subject = "School Invitation - SchoolMummy"
        threading.Thread(target=resend_sendmail, args=(subject, [email], message,)).start()
        return Response({'status': 'success'}, status=status.HTTP_202_ACCEPTED)


class SchoolCampusProfileView(APIView):
    permission_classes = ([IsAuthenticated])

    @campus_admin_teacher_or_school_owner_check_decorator
    def get(self, request):
        try:
            school = School.objects.get(id=request.GET.get('school_id'))
            campus = Campus.objects.get(id=request.GET.get('campus_id'), school=school)
            serialized = {'campus': CampusSerializer(campus).data}
            try:
                serialized['school'] = SchoolSerializer(school).data
            except Exception:
                pass
            return Response({'status': 'success', 'profile': serialized}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Campus not found', 'profile': False}, status=status.HTTP_404_NOT_FOUND)


class AllSchoolsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        schools = SchoolSerializer(School.objects.all(), many=True).data
        return Response({'status': 'success', 'profiles': schools}, status=status.HTTP_200_OK)


class CreateSubjectView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        serializer = SubjectSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            subject = serializer.save(created_by=request.user)
            school = School.objects.get(id=request.data['school_id'])
            school.subjects.add(subject)
            return Response({'status': 'success', 'subject': SubjectSerializer(subject).data, 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)
    
class SchoolTestTypeView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        serializer = TestTypeSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            test_type = serializer.save(created_by=request.user)
            # school = School.objects.get(id=request.data['school_id'])
            # school.test_types.add(test_type)
            return Response({'status': 'success', 'test_type': TestTypeSerializer(test_type).data, 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request):
        try:
            school = School.objects.get(id=request.data['school_id'], user=request.user)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'School not found'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            TestType.objects.get(id=request.data['test_type_id'], school=school).delete()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'Test Type not found'}, status=status.HTTP_400_BAD_REQUEST)



class SessionView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        serializer = SessionSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            session = serializer.save(created_by=request.user)
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        for field, errors in serializer.errors.items():
            for error in errors:
                if error.code == 'unique':
                    msg = "Session already exist"
        return Response({'status': 'error', 'error':msg}, status=status.HTTP_400_BAD_REQUEST)
    

    # @campus_admin_teacher_or_school_owner_check_decorator
    def put(self, request):
        session = Session.objects.get(id=request.data['session_id'])
        serializer = SessionSerializer(instance=session, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({'status': 'success'}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)


    def delete(self, request):
        try:
            school = School.objects.get(id=request.data['school_id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'School not found'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            Session.objects.get(id=request.data['session_id']).delete()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'Session not found'}, status=status.HTTP_400_BAD_REQUEST)



# class CreateTermView(APIView):
#     permission_classes = ([IsAuthenticated])

#     def post(self, request):
#         serializer = TermSerializer(data=request.data, partial = True)
#         if serializer.is_valid():
#             serializer.save(created_by=request.user)
#             return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
#         return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)
    
class ClassView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        serializer = SchoolClassSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            school_class = serializer.save(created_by=request.user)
            # classroom,_ = Classroom.objects.get_or_create(school_class = school_class,user = request.user,school = school_class.school, is_deleted = False)
            # classroom.name = f'{school_class.name} - {school_class.school.name or ''} '
            # classroom.save()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request):
        try:
            school = School.objects.get(id=request.data['school_id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'School not found'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            school_class = SchoolClass.objects.get(id=request.data['class_id'], school = school)
            # Classroom.objects.filter(school_class = school_class, is_deleted = False).delete()
            school_class.delete()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'Class not found'}, status=status.HTTP_400_BAD_REQUEST)


class FacultyView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        serializer = FacultySerializer(data=request.data, partial = True)
        if serializer.is_valid():
            serializer.save(created_by=request.user)
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request):
        try:
            school = School.objects.get(id=request.data['school_id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'School not found'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            Faculty.objects.get(id=request.data['faculty_id'], school = school).delete()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'Class not found'}, status=status.HTTP_400_BAD_REQUEST)


class DepartmentView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        serializer = DepartmentSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            serializer.save(created_by=request.user)
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request):
        try:
            school = School.objects.get(id=request.data['school_id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'School not found'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            Department.objects.get(id=request.data['department_id'], school = school).delete()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'Class not found'}, status=status.HTTP_400_BAD_REQUEST)



class AcademicCycleView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        serializer = AcademicCyleSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            serializer.save(created_by=request.user)
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)
    
    def put(self, request):
        session = Session.objects.get(id=request.data['session_id'])
        serializer = SessionSerializer(instance=session, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({'status': 'success'}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)


    def delete(self, request):
        try:
            school = School.objects.get(id=request.data['school_id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'School not found'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            AcademicCycle.objects.get(id=request.data['cycle_id']).delete()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'Ccademic cycle not found'}, status=status.HTTP_400_BAD_REQUEST)


class CreateSemesterView(APIView):
    permission_classes = ([IsAuthenticated])
# class CreateSemesterView(APIView):
#     permission_classes = ([IsAuthenticated])

#     def post(self, request):
#         serializer = SemesterSerializer(data=request.data, partial = True)
#         if serializer.is_valid():
#             serializer.save(created_by=request.user)
#             return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
#         return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)
    

class SchoolView(APIView):
    permission_classes = ([AllowAny])

    def get(self, request):
        school = SchoolSerializer(School.objects.get(slug = request.GET.get('school_slug'))).data
        return Response({'status': 'success', 'school': school}, status=status.HTTP_200_OK)
    

class SchoolSlugCheckView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        """
        If school_slug is provided as a GET param, return whether the school exists and its data.
        Example: GET ?school_slug=some-slug
        """
        slug = request.GET.get('school_slug')
        if not slug:
            return Response({'status': 'error', 'error': 'school_slug query parameter required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            school = School.objects.get(slug=slug)
            return Response({'status': 'success', 'exists': True, 'school': SchoolSerializer(school).data}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'success', 'exists': False}, status=status.HTTP_200_OK)


class UpdateSchoolSlugView(APIView):
    permission_classes = ([IsAuthenticated])

    def put(self, request):
        """
        Update a school's slug.
        Body: { "school_id": "<id>", "slug": "desired-slug" }
        Only the school owner can update the slug. Slug must be unique across schools.
        """
        school_id = request.data.get('school_id')
        raw_slug = request.data.get('slug') or request.data.get('school_slug')

        if not school_id or not raw_slug:
            return Response({'status': 'error', 'error': 'school_id and slug are required'}, status=status.HTTP_400_BAD_REQUEST)

        slug = slugify(raw_slug)

        try:
            school = School.objects.get(id=school_id, user=request.user)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'School not found or you are not the owner'}, status=status.HTTP_403_FORBIDDEN)

        if School.objects.filter(slug=slug).exclude(id=school_id).exists():
            return Response({'status': 'error', 'error': 'Slug already in use'}, status=status.HTTP_400_BAD_REQUEST)

        school.slug = slug
        try:
            school.save()
        except Exception as e:
            return Response({'status': 'error', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        return Response({'status': 'success', 'school': SchoolSerializer(school).data, 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)


class SuggestSchoolSlugView(APIView):
    permission_classes = ([AllowAny])

    def _initials(self, name):
        parts = [p for p in name.split() if p]
        initials = ''.join(p[0] for p in parts) if parts else ''
        return slugify(initials) or ''

    def _is_taken(self, candidate, current_school_id=None):
        qs = School.objects.filter(slug=candidate)
        if current_school_id:
            qs = qs.exclude(id=current_school_id)
        return qs.exists()

    def _generate_unique_slugs(self, base_slug, current_school_id=None, count=5):
        """
        Generate up to `count` unique slug suggestions using variations:
         - base_slug
         - initials
         - base + random numeric suffix
         - initials + random numeric suffix
         - base + timestamp fragment (fallback)
        """
        suggestions = []
        attempts = 0
        max_attempts = 200

        initials = self._initials(base_slug.replace('-', ' '))

        def try_add(candidate):
            if candidate and not self._is_taken(candidate, current_school_id) and candidate not in suggestions:
                suggestions.append(candidate)
                return True
            return False

        # first try sensible human-friendly options
        try_add(base_slug)
        try_add(initials)
        # also try a hyphenated initials+base if different
        try_add(f"{initials}-{base_slug}" if initials and initials != base_slug else "")

        # then random numeric variations
        while len(suggestions) < count and attempts < max_attempts:
            attempts += 1
            # vary suffix length to reduce collisions
            suffix_len = random.randint(3, 6)
            suffix = ''.join(random.choices('0123456789', k=suffix_len))
            candidate = f"{base_slug}-{suffix}"
            if try_add(candidate):
                continue
            # try initials variant
            if initials:
                candidate2 = f"{initials}-{suffix}"
                if try_add(candidate2):
                    continue
            # try smaller suffix if still needed
            suffix2 = ''.join(random.choices('0123456789', k=2))
            candidate3 = f"{base_slug}-{suffix2}"
            try_add(candidate3)

        # final fallback: timestamp fragments
        if len(suggestions) < count:
            ts = str(int(time()))[-6:]
            try_add(f"{base_slug}-{ts}")

        return suggestions[:count]

    def get(self, request):
        school_id = request.GET.get('school_id')
        if not school_id:
            return Response({'status': 'error', 'error': 'school_id query parameter is required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            school = School.objects.get(id=school_id)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'School not found'}, status=status.HTTP_404_NOT_FOUND)

        base = slugify(school.name or '')
        if not base:
            return Response({'status': 'error', 'error': 'Could not generate slug from school name'}, status=status.HTTP_400_BAD_REQUEST)

        suggested = self._generate_unique_slugs(base, current_school_id=school.id, count=5)
        return Response({'status': 'success', 'suggested_slugs': suggested}, status=status.HTTP_200_OK)

    def post(self, request):
        school_id = request.data.get('school_id')
        if not school_id:
            return Response({'status': 'error', 'error': 'school_id is required in request body'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            school = School.objects.get(id=school_id)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'School not found'}, status=status.HTTP_404_NOT_FOUND)

        # allow optional explicit base provided by client
        raw_base = request.data.get('base') or school.name or ''
        base = slugify(raw_base)
        if not base:
            return Response({'status': 'error', 'error': 'Could not generate slug from provided base'}, status=status.HTTP_400_BAD_REQUEST)

        suggested = self._generate_unique_slugs(base, current_school_id=school.id, count=5)
        return Response({'status': 'success', 'suggested_slugs': suggested}, status=status.HTTP_200_OK)



class SchoolsView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        schools = SchoolSerializer(School.objects.all(), many=True).data
        return Response({'status': 'success', 'profiles': schools}, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = SchoolSerializer(data=request.data, partial = True)
        serializer = SchoolSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            school = serializer.save(user=request.user)
            TeacherSchoolProfile.objects.create(school=school, user=request.user)
            return Response({'status': 'success', 'school': SchoolSerializer(school).data, 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        school = get_object_or_404(School, id=request.data['school_id'])
        serializer = SchoolSerializer(instance=school, data=request.data, partial=True)
        serializer = SchoolSerializer(instance=school, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)


    def delete(self, request):
        try:
            school = School.objects.get(id=request.data['school_id'], user=request.user)
            school.delete()
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'School not found'}, status=status.HTTP_404_NOT_FOUND)

        return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)


class RemoveClassFromSchoolView(APIView):
    permission_classes = ([IsAuthenticated])


    def put(self, request):
        try:
            school = School.objects.get(id=request.data['school_id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'School not found'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            SchoolClass.objects.get(id=request.data['class_id'], school = school).delete()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'Class not found'}, status=status.HTTP_400_BAD_REQUEST)

class RemoveSubjectFromSchoolView(APIView):
    permission_classes = ([IsAuthenticated])


    def put(self, request):
        try:
            school = School.objects.get(id=request.data['school_id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'School not found'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            school.subjects.remove(Subject.objects.get(id=request.data['subject_id']))
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'Subject not found'}, status=status.HTTP_400_BAD_REQUEST)

class RemoveSessionFromSchoolView(APIView):
    permission_classes = ([IsAuthenticated])


    def put(self, request):
        try:
            school = School.objects.get(id=request.data['school_id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'School not found'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            Session.objects.get(id=request.data['session_id']).delete()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'Session not found'}, status=status.HTTP_400_BAD_REQUEST)



class RemoveTermFromSchoolView(APIView):
    permission_classes = ([IsAuthenticated])


    def put(self, request):
        try:
            school = School.objects.get(id=request.data['school_id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'School not found'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            AcademicCycle.objects.get(id=request.data['subject_id']).delete()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error':'AcademicCycle not found'}, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------
# Terms / Session endpoints
# ---------------------------------------------------------
class TermsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        terms = AcademicCycle.objects.all().order_by('-start_date')
        serialized = TermSerializer(terms, many=True).data
        return Response({'status': 'success', 'terms': serialized}, status=status.HTTP_200_OK)
    

    def post(self, request):
        # only school owner should create
        school_id = request.data.get('school_id')
        try:
            school = School.objects.get(id=school_id)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'You are not authorized to create academic_cycle for this school'}, status=status.HTTP_403_FORBIDDEN)

        serializer = TermSerializer(data=request.data)
        if serializer.is_valid():
            academic_cycle = serializer.save()
            school.terms.add(academic_cycle)
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)


class AllSessionsView(APIView):
    permission_classes = ([AllowAny])

    def get(self, request):
        sessions = Session.objects.all().order_by('-start_date')
        serialized = SessionSerializer(sessions, many=True).data
        return Response({'status': 'success', 'sessions': serialized}, status=status.HTTP_200_OK)

   
# ---------------------------------------------------------
# StudentProfile & other helpers
# ---------------------------------------------------------
class StudentProfileView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        student_profile_id = request.GET.get('student_profile_id')
        school_id = request.GET.get('school_id')
        if not student_profile_id or not school_id:
            return Response({'status': 'error', 'error': 'Missing required parameters'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            if not Profile.objects.get(user=request.user).is_admin:
                TeacherSchoolProfile.objects.get(user=request.user, school=school_id, is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'You are not authorized to perform this action'}, status=status.HTTP_403_FORBIDDEN)

        try:
            ssp = StudentSchoolProfile.objects.get(id=student_profile_id, is_deleted=False)
            return Response({'status': 'success', 'student_profile': StudentSchoolProfileSerializer(ssp).data}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Student profile not found'}, status=status.HTTP_404_NOT_FOUND)


class SchoolProfilesView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)


class FeedbackView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        serializer = FeedbackSerializer(data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response({'status': 'success'}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)


class SchoolCampusTeachersView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school = School.objects.get(id=request.GET.get('school_id'))
            campus = Campus.objects.get(id=request.GET.get('campus_id'), school=school)
            teachers = TeacherCampusProfile.objects.filter(campus=campus, is_deleted=False).exclude(user=request.user)
            serialized = TeacherCampusProfileSerializer(teachers, many=True).data
            return Response({'status': 'success', 'teachers': serialized}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Campus not found'}, status=status.HTTP_404_NOT_FOUND)


class TeacherSchoolCampusProfileView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school = School.objects.get(id=request.GET.get('school_id'))
            campus = Campus.objects.get(id=request.GET.get('campus_id'), school=school)
            teacher_campus_profile = TeacherCampusProfile.objects.get(campus=campus, is_deleted=False, school=school, user=request.user)
            serialized_campus_profile = TeacherCampusProfileSerializer(teacher_campus_profile).data
            teacher_school_profile = TeacherSchoolProfile.objects.get(user=teacher_campus_profile.user, school=school, is_deleted=False)
            serialized_school_profile = TeacherSchoolProfileSerializer(teacher_school_profile).data
            serialized_campus_profile['school_profile'] = serialized_school_profile
            return Response({'status': 'success', 'profile': serialized_campus_profile}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Campus not found', 'profile': False}, status=status.HTTP_404_NOT_FOUND)


class TeacherClassProfileView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school_profile_id = request.GET.get('school_profile_id')
            campus_profile_id = request.GET.get('campus_profile_id')
            class_id = request.GET.get('class_id')
            if school_profile_id and campus_profile_id and class_id:
                teacher_campus_profile = TeacherCampusProfile.objects.get(id=campus_profile_id, is_deleted=False, user=request.user)
                teacher_class_profile = TeacherClassProfile.objects.get(school_class=class_id, campus=teacher_campus_profile.campus.id, user=teacher_campus_profile.user, is_deleted=False)
                serialized_class_profile = TeacherClassProfileSerializer(teacher_class_profile).data
                serialized_campus_profile = TeacherCampusProfileSerializer(teacher_campus_profile).data
                teacher_school_profile = TeacherSchoolProfile.objects.get(id=school_profile_id, user=teacher_campus_profile.user, is_deleted=False)
                serialized_school_profile = TeacherSchoolProfileSerializer(teacher_school_profile).data

                return Response({'status': 'success', 'profiles': {
                    'class_profile': serialized_class_profile,
                    'campus_profile': serialized_campus_profile,
                    'school_profile': serialized_school_profile
                }}, status=status.HTTP_200_OK)
            else:
                teacher_class_profiles = TeacherClassProfile.objects.filter( user=request.user, is_deleted=False)
                serialized_class_profiles = TeacherClassProfileSerializer(teacher_class_profiles, many = True).data
                teacher_class_profiles = []
                for cp in serialized_class_profiles:
                    try:
                        cp['campus'] = CampusSerializer(Campus.objects.get(id=cp['campus'])).data
                        cp['school'] = SchoolSerializer(School.objects.get(id=cp['school'])).data
                        teacher_class_profiles.append(cp)
                    except ObjectDoesNotExist:
                        pass
                return Response({'status': 'success', 'profiles': teacher_class_profiles}, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'status': 'error', 'error': 'Campus not found', 'profile': False}, status=status.HTTP_400_BAD_REQUEST)


class ClassProfileView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school_id = request.GET.get('school_id')
            campus_id = request.GET.get('campus_id')
            class_id = request.GET.get('class_id')
            student_profiles = StudentSchoolProfile.objects.filter(current_class=class_id,school=school_id,campus=campus_id, is_deleted=False)
            serialized_student_profiles = StudentSchoolProfileSerializer(student_profiles, many=True).data
            school_class = SchoolClass.objects.get(id=class_id)
            serialized_school_class = SchoolClassSerializer(school_class).data
            return Response({'status': 'success', 'profiles': {
                'students': serialized_student_profiles,'class':serialized_school_class
            }}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Class not found', 'profile': False}, status=status.HTTP_404_NOT_FOUND)
        

class TeacherCampusProfileView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school_id = request.GET.get('school_id')
            campus_id = request.GET.get('campus_id')
            campus_profile = TeacherCampusProfile(user=request.user,campus=campus_id,school=school_id,is_deleted = False)
            serialized_campus_profile = TeacherCampusProfileSerializer(campus_profile).data
            return Response({'status': 'success', 'profile':serialized_campus_profile}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Class not found', 'profile': False}, status=status.HTTP_404_NOT_FOUND)


# ---------------------------------------------------------
# Admin campuses endpoints (same as earlier)
# ---------------------------------------------------------

class CampusesView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        serializer = CampusSerializer(data=request.data)
        if serializer.is_valid():
            campus = serializer.save()
            # TeacherCampusProfile.objects.create(campus=campus, school=campus.school, user=request.user, is_admin=True)
            return Response({'status': 'success', 'campus': CampusSerializer(campus).data, 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    @campus_admin_teacher_or_school_owner_check_decorator
    def put(self, request):
        campus = get_object_or_404(Campus, id=request.data['campus_id'], is_deleted=False)
        serializer = CampusSerializer(instance=campus, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------
# Promotions & Rollover helper functions (used by views below)
# ---------------------------------------------------------
def assign_positions_for_term(academic_cycle_id):
    reports = Report.objects.filter(academic_cycle_id=academic_cycle_id).select_related('student_school_profile')
    grouped = defaultdict(list)
    for r in reports:
        cls = r.student_school_profile.current_class
        if cls:
            grouped[cls.id].append(r)

    for class_id, rlist in grouped.items():
        rlist_sorted = sorted(rlist, key=lambda x: float(x.average or 0), reverse=True)
        prev_avg = None
        position = 0
        for idx, rpt in enumerate(rlist_sorted, start=1):
            avg = float(rpt.average or 0)
            if prev_avg is not None and avg == prev_avg:
                rpt.position = position
            else:
                position = idx
                rpt.position = position
            prev_avg = avg
            rpt.save()


def auto_promote_school_students(school_id, last_term=None):
    """
    Promotion logic:
     - uses School.auto_promote_all flag
     - otherwise uses school.promotion_pass_mark and/or PromotionRule entries
    """
    school = School.objects.get(id=school_id)
    ssp_qs = StudentSchoolProfile.objects.filter(school=school, is_deleted=False).select_related('student', 'current_class')
    for ssp in ssp_qs:
        student = ssp.student
        current_class = ssp.current_class
        promote = False

        # global school setting
        if school.auto_promote_all:
            promote = True
        else:
            if last_term:
                rpt = Report.objects.filter(student_school_profile=ssp, academic_cycle=last_term).first()
                if rpt and rpt.average is not None and float(rpt.average) >= float(school.promotion_pass_mark):
                    promote = True

        # class specific rules (optional)
        try:
            rule = PromotionRule.objects.filter(school=school, current_class=current_class).first()
            if rule:
                if rule.criteria == PromotionRule.AUTO:
                    promote = True
                elif rule.criteria == PromotionRule.GRADE_BASED and rule.min_average is not None:
                    rpt = Report.objects.filter(student_school_profile=ssp, academic_cycle=last_term).first()
                    if rpt and rpt.average is not None and float(rpt.average) >= float(rule.min_average):
                        promote = True
                elif rule.criteria == PromotionRule.MANUAL:
                    promote = False
        except Exception:
            pass

        if promote and current_class:
            if current_class.next_class:
                to_class = current_class.next_class
                student.current_class = to_class
                student.save()
                ssp.current_class = to_class
                ssp.save()
                StudentPromotionHistory.objects.create(
                    student_school_profile=ssp,
                    from_class=current_class,
                    to_class=to_class,
                    promotion_type=StudentPromotionHistory.AUTO,
                    performed_by=None,
                    reason="Auto promotion on session rollover"
                )
            else:
                # graduate
                student.graduated = True
                student.current_class = None
                student.save()
                ssp.current_class = None
                ssp.save()
                StudentPromotionHistory.objects.create(
                    student_school_profile=ssp,
                    from_class=current_class,
                    to_class=None,
                    promotion_type=StudentPromotionHistory.AUTO,
                    performed_by=None,
                    reason="Graduated (final class reached)"
                )


# ---------------------------------------------------------
# Rollover (manual trigger) and promotion endpoints
# ---------------------------------------------------------
class RolloverView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        """
        Trigger rollover for a single school by creating the next Session and copying Terms,
        then run auto-promotion (uses school's settings).
        Body: { "school_id": "<id>" }
        """
        school_id = request.data.get('school_id')
        if not school_id:
            return Response({'status': 'error', 'error': 'school_id is required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            last = Session.objects.filter(school_id=school_id).order_by('-start_date').first()
            if not last:
                return Response({'status': 'error', 'error': 'No existing session for school'}, status=status.HTTP_400_BAD_REQUEST)

            # build new year string and shift dates by +1 year
            try:
                start_year, end_year = map(int, last.year.split('/'))
            except Exception:
                start_year = last.start_date.year
                end_year = start_year + 1

            new_start = last.start_date.replace(year=last.start_date.year + 1)
            new_end = last.end_date.replace(year=last.end_date.year + 1)
            new_session = Session.objects.create(
                school=last.school,
                start_date=new_start,
                end_date=new_end,
                start_year=start_year + 1,
                end_year=end_year + 1,
                year=f"{start_year+1}/{end_year+1}",
                calendar_type=last.calendar_type
            )

            # copy terms
            for academic_cycle in last.terms.all():
                AcademicCycle.objects.create(
                    session=new_session,
                    name=academic_cycle.name,
                    index=academic_cycle.index,
                    start_date=academic_cycle.start_date.replace(year=academic_cycle.start_date.year + 1),
                    end_date=academic_cycle.end_date.replace(year=academic_cycle.end_date.year + 1)
                )

            # run auto promotions using last academic_cycle as basis
            last_term = last.terms.order_by('-index').first()
            auto_promote_school_students(school_id, last_term)

            return Response({'status': 'success', 'message': 'Rollover complete'}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'status': 'error', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ManualPromotionView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        """
        Manual promotion endpoint.
        Body:
        {
          "student_school_profile_ids": ["...","..."],
          "next_class_id": "<optional>",
          "repeat": false,
          "reason": "optional reason"
        }
        """
        ids = request.data.get('student_school_profile_ids', [])
        next_class_id = request.data.get('next_class_id', None)
        repeat = request.data.get('repeat', False)
        reason = request.data.get('reason', 'Manual promotion')

        next_class = None
        if next_class_id:
            try:
                next_class = SchoolClass.objects.get(id=next_class_id)
            except Exception:
                return Response({'status': 'error', 'error': 'next_class not found'}, status=status.HTTP_400_BAD_REQUEST)

        updated_count = 0
        for ssp in StudentSchoolProfile.objects.filter(id__in=ids).select_related('student', 'current_class'):
            student = ssp.student
            from_class = ssp.current_class
            if repeat:
                to_class = from_class
            else:
                to_class = next_class or (from_class.next_class if from_class else None)

            if to_class is None:
                student.graduated = True
                student.current_class = None
                student.save()
                ssp.current_class = None
                ssp.save()
            else:
                student.current_class = to_class
                student.save()
                ssp.current_class = to_class
                ssp.save()

            StudentPromotionHistory.objects.create(
                student_school_profile=ssp,
                from_class=from_class,
                to_class=to_class,
                promotion_type=StudentPromotionHistory.MANUAL,
                performed_by=request.user,
                reason=reason
            )
            updated_count += 1

        return Response({'status': 'success', 'promoted_count': updated_count}, status=status.HTTP_200_OK)


class PromotionHistoryView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        # optional filter by school
        school_id = request.GET.get('school_id')
        qs = StudentPromotionHistory.objects.all()
        if school_id:
            qs = qs.filter(student_school_profile__school__id=school_id)
        serialized = AdminReportSerializer(qs, many=True).data  # reuse admin report serializer for structure? (if undesired, create PromotionHistorySerializer)
        # If you want a dedicated serializer, add PromotionHistorySerializer to serializers and use it
        return Response({'status': 'success', 'history': serialized}, status=status.HTTP_200_OK)


# ---------------------------------------------------------
# Report generation endpoints (single + academic_cycle)
# ---------------------------------------------------------
class GenerateReportView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        """
        Generate/refresh a report for a student_school_profile and a academic_cycle.
        Body: {"student_school_profile_id": "...", "academic_cycle_id": "..."}
        """
        ssp_id = request.data.get('student_school_profile_id')
        academic_cycle_id = request.data.get('academic_cycle_id')
        if not ssp_id or not academic_cycle_id:
            return Response({'status': 'error', 'error': 'student_school_profile_id and academic_cycle_id are required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            ssp = StudentSchoolProfile.objects.get(id=ssp_id)
            academic_cycle = AcademicCycle.objects.get(id=academic_cycle_id)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Student profile or academic_cycle not found'}, status=status.HTTP_404_NOT_FOUND)

        scores = Score.objects.filter(student_school_profile=ssp, academic_cycle=academic_cycle)
        report, _ = Report.objects.get_or_create(student_school_profile=ssp, academic_cycle=academic_cycle, defaults={'school_class': ssp.current_class})
        report.scores.set(scores)
        report.calculate_totals_and_average()

        # set grade example
        avg = float(report.average or 0)
        if avg >= 70:
            report.grade = "A"
        elif avg >= 60:
            report.grade = "B"
        elif avg >= 50:
            report.grade = "C"
        elif avg >= 40:
            report.grade = "D"
        else:
            report.grade = "F"
        report.save()
        return Response({'status': 'success', 'report': AdminReportSerializer(report).data}, status=status.HTTP_200_OK)


class GenerateReportsForTermView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        """
        Generate reports for all student_school_profiles in the academic_cycle.session.school.
        Body: { "academic_cycle_id": "<id>" }
        """
        academic_cycle_id = request.data.get('academic_cycle_id')
        if not academic_cycle_id:
            return Response({'status': 'error', 'error': 'academic_cycle_id required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            academic_cycle = AcademicCycle.objects.get(id=academic_cycle_id)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'academic_cycle not found'}, status=status.HTTP_404_NOT_FOUND)

        ssp_qs = StudentSchoolProfile.objects.filter(school=academic_cycle.session.school, is_deleted=False)
        for ssp in ssp_qs:
            scores = Score.objects.filter(student_school_profile=ssp, academic_cycle=academic_cycle)
            report, _ = Report.objects.get_or_create(student_school_profile=ssp, academic_cycle=academic_cycle, defaults={'school_class': ssp.current_class})
            report.scores.set(scores)
            report.calculate_totals_and_average()
            # basic grade mapping
            avg = float(report.average or 0)
            if avg >= 70:
                report.grade = "A"
            elif avg >= 60:
                report.grade = "B"
            elif avg >= 50:
                report.grade = "C"
            elif avg >= 40:
                report.grade = "D"
            else:
                report.grade = "F"
            report.save()

        # assign positions
        assign_positions_for_term(academic_cycle_id)
        return Response({'status': 'success', 'message': 'Reports generated and positions assigned'}, status=status.HTTP_200_OK)


# ---------------------------------------------------------
# Rankings endpoint
# ---------------------------------------------------------
class RankingsView(APIView):
    permission_classes = ([IsAuthenticated])
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        class_id = request.GET.get('class_id')
        academic_cycle_id = request.GET.get('academic_cycle_id')
        if not class_id or not academic_cycle_id:
            return Response({'status': 'error', 'error': 'class_id and academic_cycle_id required'}, status=status.HTTP_400_BAD_REQUEST)
        reports = Report.objects.filter(academic_cycle_id=academic_cycle_id, student_school_profile__current_class__id=class_id).order_by('-average')
        serialized = AdminReportSerializer(reports, many=True).data
        return Response({'status': 'success', 'rankings': serialized}, status=status.HTTP_200_OK)


class OrganizationView(APIView):
    permission_classes=[IsAuthenticated]
    authentication_classes=[JWTAuthentication]

    def get(self,request):
        try:
            organization=Organization.objects.filter(user=request.user)
            return Response({
                'data':OrganizationSerializer(organization, many=True).data
            },status=status.HTTP_200_OK)

        except ObjectDoesNotExist:
            return Response({
                'data':[],
                'messsage':'no data'
            },status=status.HTTP_204_NO_CONTENT)

    def post(self,request):
        try:
            serializer=OrganizationSerializer(data=request.data)
            if serializer.is_valid():
                
                serialized_data=serializer.save(user=request.user)
                
                return Response({
                'message':f'organization created',
                'data':OrganizationSerializer(serialized_data).data

                },status=status.HTTP_201_CREATED)  
            else:
              return Response({
                'message':f'invalid data'

            },status=status.HTTP_406_NOT_ACCEPTABLE)  
            
        
        except Exception as e:
            return Response({
                'message':f'error occured at {e}'

            },status=status.HTTP_400_BAD_REQUEST)
        

class AssignmentListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school_id = request.GET.get('school_id')
        assignments = Assignment.objects.filter(
            school=school_id).order_by('due_date')
        serializer = AssignmentSerializer(assignments, many=True).data
        school = SchoolSerializer(
            School.objects.get(id=school_id)).data
        return Response({"status": "success", "assignments": serializer, 'school': school}, status=status.HTTP_200_OK)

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
        assignment_id = request.data["id"]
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

class LessonListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school_id = request.GET.get('school_id')
        Lessons = Lesson.objects.filter(
            school=school_id).order_by('due_date')
        serializer = LessonSerializer(Lessons, many=True).data
        school = SchoolSerializer(
            school.objects.get(id=school_id)).data
        return Response({"status": "success", "Lessons": serializer, 'school': school}, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = LessonSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            lesson = serializer.save(created_by = request.user)
            school = school.objects.get(id=request.data['school_id'])
            school.lessons.add(lesson)   
            return Response(
                {"status": "success", "lesson": serializer.data, 'school':getschool(request.data['school_id'])},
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
                {"status": "success", "lesson": serializer.data, 'school':getschool(request.data['school_id'])},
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
            return Response({'status': 'success', 'school': getschool(request.data['school_id'])}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Lesson not found'}, status=status.HTTP_400_BAD_REQUEST)


class TopicListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school_id = request.GET.get('school_id')
        Lessons = Lesson.objects.filter(
            school=school_id).order_by('due_date')
        serializer = LessonSerializer(Lessons, many=True).data
        school = SchoolSerializer(
            school.objects.get(id=school_id)).data
        return Response({"status": "success", "Lessons": serializer, 'school': school}, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = TopicSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            topic = serializer.save(created_by = request.user)
            # school = school.objects.get(id=request.data['school_id'])
            # school.save()    
            return Response(
                {"status": "success", "topic": serializer.data},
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
                {"status": "success", "topic": serializer.data,'school':getschool(request.data['school_id'])},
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
            return Response({'status': 'success', 'school': getschool(request.data['school_id'])}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Topic not found'}, status=status.HTTP_400_BAD_REQUEST)


class ModuleListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ModuleSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            module = serializer.save(created_by = request.user)
            # school = school.objects.get(id=request.data['school_id'])
            # school.save()    
            return Response(
                {"status": "success", "module": serializer.data},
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
            serializer.save()
            # images = request.FILES.getlist("media[]")
            # for img in images:
            #     asset = MediaAsset.objects.create(
            #         file=img,
            #         media_type=MediaAsset.MediaType.IMAGE,
            #     )
            #     topic.media.add(asset)
            return Response(
                {"status": "success", "module": serializer.data},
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

        if request.user not in assignment.school.students.all():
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
        if request.user not in assignment.school.teachers.all():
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
            # if request.user not in assignment.school.teachers.all():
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
                school__in=user.teaching_classes.all())
        else:
            assignments = Assignment.objects.filter(
                school__in=user.enrolled_classes.all())

        serializer = AssignmentSerializer(assignments, many=True)
        return Response({"status": "success", "assignments": serializer.data})

    def post(self, request):
        """
        Create a new assignment in a school (teachers only)
        """
        user = request.user
        school_id = request.data.get("school")
        school = get_object_or_404(Class, id=school_id)

        if user not in school.teachers.all():
            return Response(
                {"status": "error",
                    "error": "Not authorized to create assignment in this class"},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = AssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(school=school)
        return Response({"status": "success", "assignment": serializer.data}, status=status.HTTP_201_CREATED)




class ClassMessagesView(APIView):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        school_id = request.GET.get('school_id')
        school_class_id = request.GET.get('school_class_id')

        # Validate required params
        if not school_id or not school_class_id:
            return Response({"error": "school_id and school_class_id are required."},
                            status=status.HTTP_400_BAD_REQUEST)

        # Check if the user is an active student in this class
        active_student = StudentClassProfile.objects.filter(
            user=user,
            school_id=school_id,
            school_class_id=school_class_id,
            is_current=True,
            is_deleted=False
        ).exists()

        # Check if user is a teacher in this class
        active_teacher = TeacherClassProfile.objects.filter(
            user=user,
            school_id=school_id,
            school_class_id=school_class_id,
            is_deleted=False
        ).exists()

        # Deny access if not a member
        if not (active_student or active_teacher):
            return Response({"error": "You are not a member of this class."},
                            status=status.HTTP_403_FORBIDDEN)

        # Fetch messages NOW that authorization is confirmed
        messages = Messages.objects.filter(
            school_id=school_id,
            school_class_id=school_class_id, is_deleted = False
        ).select_related("sender")  # optimization

        data = MessageSerializer(messages, many=True).data

        return Response({"status": "success", "messages": data}, status=status.HTTP_200_OK)


    def post(self, request):
        message = MessageSerializer(data=request.data)
        if message.is_valid():
            message = message.save(sender=request.user)
            messages = Messages.objects.filter(school=message.school, school_class = message.school_class)
            messages = MessageSerializer(messages, many=True).data
            return Response({'status': 'success', 'messages': messages}, status=status.HTTP_200_OK)
        else:
            return Response({'status': 'error', 'error': 'Invalid data'}, status=status.HTTP_400_BAD_REQUEST)

