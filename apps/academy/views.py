# academy/views.py
import threading
import random
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.template.loader import render_to_string
from django.contrib import messages
from django.shortcuts import get_object_or_404
from django.db.models import Q
from apps.attendance.models import Attendance
from apps.attendance.serializer import AttendanceSerializer
from apps.staff.models import Role, Staff, StaffInvite
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from rest_framework import status
from django.core.paginator import Paginator
from django.utils.dateparse import parse_date
from .paginator import CustomSchoolPagination



# serializers & models used across your 3 parts
from apps.academy.serializers import (
    AcademicCyleSerializer, BrandingSerializer, CampusSerializer, FeedbackSerializer, SchoolClassSerializer, DepartmentSerializer, FacultySerializer, ReportSerializer, SchoolClassSerializer, SchoolSerializer,
    SectionSerializer, SessionSerializer, StudentSchoolProfileSerializer, SubjectSerializer, TeacherCampusProfileSerializer, TeacherClassProfileSerializer,
    TeacherInviteSerializer, TeacherSchoolProfileSerializer,
    TeacherInviteSerializer, TeacherSchoolProfileSerializer,
    CampusSerializer, SchoolClassSerializer, SchoolSerializer,
    SectionSerializer, SessionSerializer, StudentSchoolProfileSerializer, SubjectSerializer,
    TeacherInviteSerializer, TeacherSchoolProfileSerializer,
    TeacherInviteSerializer, TeacherSchoolProfileSerializer,
    StudentSerializer,OrganizationSerializer, TestTypeSerializer
)
from apps.administrator.serializers import (
    ReportPinSerializer, ReportSerializer as AdminReportSerializer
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

        except ObjectDoesNotExist:
            # fallback to campus admin
            try:
                TeacherSchoolProfile.objects.get(school=school_id,user=request.user, is_admin=True, is_deleted=False)
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'Unauthorized'}, status=status.HTTP_400_BAD_REQUEST)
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
            |
            Q(
               staff__user=request.user,
                staff__roles__code="ADMIN",
                staff__is_active=True,
            )
            |
            Q(
                teacher_school_profiles__user=request.user,
                teacher_school_profiles__is_deleted=False,
                teacher_school_profiles__is_admin=True,
            )
            |
            Q(
                teacher_school_profiles__campus_profile__user=request.user,
                teacher_school_profiles__campus_profile__is_deleted=False,
                teacher_school_profiles__campus_profile__is_admin=True,
                teacher_school_profiles__is_deleted=False,
            ),
            is_deleted=False
        ).distinct()

        return SchoolSerializer(schools, many=True).data

    except Exception as e:
        print("error is", e)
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
            serializer = StudentSchoolProfileSerializer(data=request.data, partial = True)
            if serializer.is_valid():
                serializer = serializer.save(user=user,
                school=school,
                password = password,
                sidn=sidn,
                campus=campus,
                is_admin_created = True,)
            else:
                user.delete()
                return Response({'status': 'error', 'error': "An error occurred. Try again later."}, status=status.HTTP_400_BAD_REQUEST)
            if school_class:
                school_class_profile,_ = StudentClassProfile.objects.get_or_create(
                    user=user,
                    school=school,
                    campus=campus,
                    is_current = True,
                    school_class=school_class
                )

            # StudentSchoolProfile.objects.get(
                
            #     department =Department.objects.get(id = request.data['department']) if request.data['department'] else None
            # )
            # student_school_profile,_ = StudentSchoolProfile.objects.get_or_create(
            #     user=user,
            #     school=school,
            #     password = password,
            #     sidn=sidn,
            #     campus=campus,
            #     is_admin_created = True,
            #     department =Department.objects.get(id = request.data['department']) if request.data['department'] else None
            # )
            return Response({'status': 'success', 'student_school_profile':StudentSchoolProfileSerializer(serializer).data, 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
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
                teacher_campus_profile = TeacherCampusProfile.objects.get(user=request.user, school_profile__school_id=school_id, is_admin = True, campus=request.data['campus_id'], is_deleted=False)
                school = teacher_campus_profile.school
            except ObjectDoesNotExist:
                return Response({'error': 'You are not authorized to perform this action', 'status': 'error'}, status=status.HTTP_400_BAD_REQUEST)

        student_profiles = StudentSchoolProfile.objects.filter(user=request.data['student_id'], school=school_id, is_deleted=False)
        if not student_profiles.exists():
            return Response({'error': 'Student not found', 'status': 'error'}, status=status.HTTP_404_NOT_FOUND)

        # ssp = student_profiles.first()
        # if ssp.is_deleted:
        #     return Response({'error': 'Student already removed', 'status': 'error'}, status=status.HTTP_400_BAD_REQUEST)
        # if not ssp.user.is_active:
        #     return Response({'error': 'Student already removed', 'status': 'error'}, status=status.HTTP_400_BAD_REQUEST)

        # # if student.created by admin and has no other active profiles -> mark student deleted, else remove profile
        # other_profiles = StudentSchoolProfile.objects.filter(user=ssp.user, is_deleted=False).exclude(school=ssp.school)
        # if ssp.is_admin_created and not other_profiles.exists():
        #     ssp.delete()

        student_profiles.delete()
        return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_202_ACCEPTED)


# ---------------------------------------------------------
# Remove student & teacher endpoints (merged)
# ---------------------------------------------------------


class RemoveTeacherFromSchool(APIView):
    permission_classes = ([IsAuthenticated])

    def delete(self, request):
        # permission: must be school owner/admin (original code had checks)
        try:
            teacher_school_profiles = TeacherSchoolProfile.objects.filter(user=request.data['teacher_id'], school__user=request.user, school_id=request.data['school_id'], is_deleted=False)
            Staff.objects.filter(user=request.data['teacher_id']).update(is_active = False)
            teacher_school_profiles.delete()
            return Response({'profile': SchoolSerializer(School.objects.get(id=request.data['school_id'])).data, 'status': 'success'}, status=status.HTTP_202_ACCEPTED)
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
            teacher_school_profile = TeacherSchoolProfile.objects.get(user=user_id, school=school, is_deleted=False)
            return Response({'error': 'Teacher already assigned to this school', 'status': 'error'}, status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            # remove previous assignments and create new ones
            TeacherSchoolProfile.objects.filter(school__user=request.user, user=user_id).delete()
            TeacherCampusProfile.objects.filter(school__user=request.user, user=user_id).delete()
            teacher_school_profile = TeacherSchoolProfile.objects.create(user=User.objects.get(id=user_id), school=school)
            for campus_id in campus_ids:
                campus = Campus.objects.get(id=campus_id)
                TeacherCampusProfile.objects.get_or_create(user=User.objects.get(id=user_id), school_profile=teacher_school_profile, is_deleted=False, campus=campus)
        return Response({'status': 'success', 'profiles': get_all_school_profiles(request)})


class AssignTeacherToCampus(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        campus_ids = request.data['campus_ids']
        teacher_id = request.data['teacher_id']
        school_id = request.data['school_id']
        try:
            teacher_school_profile = TeacherSchoolProfile.objects.get(user=teacher_id, school=school_id, is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Teacher Profile not found for this school'}, status=status.HTTP_404_NOT_FOUND)

        existing = TeacherCampusProfile.objects.filter(user=teacher_school_profile.user, school_profile=teacher_school_profile, is_deleted=False)
        # delete class assignments for campuses removed
        # TeacherClassProfile.objects.filter(campus__in=campus_ids, user=teacher_school_profile.user).delete()
        for cp in existing:
            if cp.id not in campus_ids:
                teacher_school_profile.campuses.remove(cp.campus)
                TeacherClassProfile.objects.filter(user=teacher_school_profile.user,campus=cp.campus.id).update(campus=None)
                cp.delete()
        for campus_id in campus_ids:
            try:
                campus = Campus.objects.get(id=campus_id)
                teacher_school_profile.campuses.add(campus)
                TeacherCampusProfile.objects.get_or_create(user=teacher_school_profile.user, campus=campus, school_profile=teacher_school_profile, is_deleted=False)
            except ObjectDoesNotExist:
                pass
        return Response({'status': 'success', 'profile': SchoolSerializer(teacher_school_profile.school).data
})


class AssignStudentToCampus(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        campus_id = request.data['campus_id']
        student_id = request.data['student_id']
        school_id = request.data['school_id']
        campus = Campus.objects.get(id=campus_id)
        try:
            student_school_profile = StudentSchoolProfile.objects.get(user=student_id, school=school_id, is_deleted=False)
            student_school_profile.campus_id = campus
            student_school_profile.save()
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'student Profile not found for this school'}, status=status.HTTP_404_NOT_FOUND)
        try:
            student_class_profile = StudentClassProfile.objects.get(user=student_school_profile.user, school=student_school_profile.school,is_current=True, is_deleted=False)
            student_class_profile.campus_id = campus
            student_class_profile.save()
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'No class profile for this student'}, status=status.HTTP_404_NOT_FOUND)

        school = SchoolSerializer(student_class_profile.school).data
        return Response({'status': 'success', 'profile': school})

class AssignStudentToClass(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        class_id = request.data['class_id']
        student_id = request.data['student_id']
        school_id = request.data['school_id']
        school_class = SchoolClass.objects.get(id=class_id, school=school_id)
        try:
            student_school_profile = StudentSchoolProfile.objects.get(user=student_id, school=school_id, is_deleted=False)
            student_school_profile.school_class = school_class
            student_school_profile.save()
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'student Profile not found for this school'}, status=status.HTTP_404_NOT_FOUND)
        student_class_profile,_ = StudentClassProfile.objects.get_or_create(user=student_school_profile.user, school=student_school_profile.school,is_current=True, is_deleted=False)
        student_class_profile.school_class = school_class
        student_class_profile.save()


        school = SchoolSerializer(student_class_profile.school).data
        return Response({'status': 'success', 'profile': school})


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
        TeacherCampusProfile.objects.filter(school_profile=teacher_school_profile, is_deleted=False).update(is_admin=False)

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


class MakeRevokeSchoolAdmin(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        teacher_id = request.data['teacher_id']
        school_id = request.data['school_id']
        action = request.data['action']

        try:
            teacher_school_profile = TeacherSchoolProfile.objects.get(user=teacher_id, school=school_id, is_deleted = False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Teacher Profile not found for this school'}, status=status.HTTP_404_NOT_FOUND)
        school_campuses = Campus.objects.filter(school=school_id)
        # clear previous admin flags
        if action == 'make':
            teacher_school_profile.is_admin = True
            teacher_school_profile.save()
            for campus in school_campuses:
                try:
                    
                    tcp = TeacherCampusProfile.objects.get(user=teacher_school_profile.user, campus=campus.id, is_deleted=False)
                    tcp.is_admin = True
                    tcp.save()
                    if teacher_school_profile.user not in campus.admins.all():
                        campus.admins.add(teacher_school_profile.user)
                except ObjectDoesNotExist:
                    pass
        elif action == 'revoke':
            for campus in school_campuses:
                if teacher_school_profile.user in campus.admins.all():
                    campus.admins.remove(teacher_school_profile.user)
            TeacherCampusProfile.objects.filter(user=teacher_school_profile.user, campus__school=school_id, is_deleted=False).update(is_admin=False)
            teacher_school_profile.is_admin = False
            teacher_school_profile.save()
        return Response({'status': 'success'})


class AssignTeacherToClass(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        teacher_id = request.data.get("teacher_id")
        class_ids = request.data.get("class_ids", [])
        campus_id = request.data.get("campus_id")
        school_id = request.data.get("school_id")

        try:
            school = School.objects.get(id=school_id)
        except School.DoesNotExist:
            return Response(
                {"status": "error", "error": "School not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        campus = None
        if campus_id:
            campus = Campus.objects.filter(id=campus_id).first()

        try:
            teacher_school_profile = TeacherSchoolProfile.objects.get(
                user=teacher_id,
                school=school,
                is_deleted=False,
            )
        except TeacherSchoolProfile.DoesNotExist:
            return Response(
                {"status": "error", "error": "Teacher profile not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        teacher = getUser(teacher_id)

        # -------------------------------------------------
        # 1. Delete only what is allowed
        # -------------------------------------------------
        delete_qs = TeacherClassProfile.objects.filter(
            user=teacher,
            school=school,
            is_deleted=False,
        )

        if campus:
            # Campus-specific update
            delete_qs = delete_qs.filter(campus=campus)
        else:
            # NO campus sent → ONLY touch orphan (NULL campus) profiles
            delete_qs = delete_qs.filter(campus__isnull=True)

        delete_qs.exclude(
            school_class_id__in=class_ids
        ).delete()

        # -------------------------------------------------
        # 2. Attach campus to orphaned profiles (NULL campus)
        # -------------------------------------------------
        if campus:
            TeacherClassProfile.objects.filter(
                user=teacher,
                school=school,
                campus__isnull=True,
                school_class_id__in=class_ids,
                is_deleted=False,
            ).update(campus=campus)

        # -------------------------------------------------
        # 3. Create missing class profiles
        # -------------------------------------------------
        existing_class_ids = set(
            TeacherClassProfile.objects.filter(
                user=teacher,
                school=school,
                school_class_id__in=class_ids,
                campus=campus if campus else None,
                is_deleted=False,
            ).values_list("school_class_id", flat=True)
        )

        new_class_ids = set(class_ids) - existing_class_ids

        for class_id in new_class_ids:
            TeacherClassProfile.objects.create(
                user=teacher,
                school=school,
                campus=campus,
                school_class_id=class_id,
                is_deleted=False,
            )
        if campus:
            teacher_school_profile.campuses.add(campus)

        return Response(
            {"status": "success", "profile": SchoolSerializer(school).data},
            status=status.HTTP_200_OK,
        )


class AssignSubjectToTeacher(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        teacher_id = request.data['teacher_id']
        campus_id = request.data.get('campus_id')
        subject_ids = request.data['subject_ids']
        school_class_id = request.data['school_class_id']
        school_id = request.data['school_id']

        try:
            teacher_school_profile = TeacherSchoolProfile.objects.get(user=teacher_id, school=school_id, is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Teacher school profile not found'}, status=status.HTTP_404_NOT_FOUND)
        try:
            teacher_class = TeacherClassProfile.objects.get(school_class=school_class_id,campus =campus_id, user=teacher_school_profile.user, is_deleted=False)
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
class VerifyStudentReportView(APIView):
    def get(self, request):
        # teacher view of student's reports
        try:
            report = ReportSerializer(Report.objects.get(id=request.GET.get('report_id'))).data
            return Response({'status': 'success', 'data': report}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'student not found'}, status=status.HTTP_404_NOT_FOUND)
        

class StudentReportsView(APIView):
    permission_classes = ([IsAuthenticated])


    # @campus_admin_teacher_or_school_owner_check_decorator

    def get(self, request):
        # teacher view of student's reports
        try:
            reports = ReportSerializer(Report.objects.filter(user=request.GET.get('student_id'), school=request.GET.get('school_id')), many=True).data
            return Response({'status': 'success', 'reports': reports}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'student not found'}, status=status.HTTP_400_BAD_REQUEST)



    def put(self, request):
        # update report (teacher or admin)
        try:
            School.objects.get(user=request.user, id=request.data['school_id'])
        except ObjectDoesNotExist:
            try:
                TeacherSchoolProfile.objects.get(user=request.user, school=request.data['school_id'],is_admin =True)
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'You are not authorized to perform this action'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            report = Report.objects.get(id=request.data['report_id'], user=request.data['student_id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Report not found'}, status=status.HTTP_404_NOT_FOUND)

        serializer = ReportSerializer(instance=report, data=request.data, partial=True)
        if serializer.is_valid():
            report = serializer.save()
            return Response({'status': 'success','report':ReportSerializer(report).data}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)



class StudentReportEditView(APIView):
    permission_classes = ([IsAuthenticated])

    def put(self, request):
        # update report (teacher or admin)
        user_profile = Profile.objects.get(user=request.user)
        if user_profile.is_admin:
            try:
                School.objects.get(user=request.user, id=request.data['school_id'])
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'You are not authorized to perform this action'}, status=status.HTTP_400_BAD_REQUEST)
        else:
            try:
                TeacherSchoolProfile.objects.get(user=request.user, school=request.data['school_id'], is_deleted=False)
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'You are not authorized to perform this action'}, status=status.HTTP_400_BAD_REQUEST)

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
        context = {'school': school, 'url': f'{settings.HOST_URL}/teacherworkspace/school/invite/{teacher_invite.id}'}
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
        context = {'school': school, 'url': f'{settings.HOST_URL}/studentarea/schools/invite/{student_invite.id}'}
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
    pagination_class = CustomSchoolPagination

    def get(self, request):
        queryset = School.objects.all()
        q = request.query_params.get('q')

        if q:
            queryset = queryset.filter(
                Q(name__icontains=q)
                | Q(motto__icontains=q)
                # | Q(code__icontains=q)
            )

        paginator = self.pagination_class()
        paginated_queryset = paginator.paginate_queryset(queryset, request)

        serializer = SchoolSerializer(paginated_queryset, many=True)
        return Response({'status': 'success', 
                         'profiles': serializer.data}, status=status.HTTP_200_OK)


class SchoolDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self,request,id):
        try:
            school=School.objects.get(id=id)
            return Response({'data':SchoolSerializer(school,many=False).data,
                             'status':'success'},status=status.HTTP_200_OK)

        except ObjectDoesNotExist:
            return Response({
                'data':[],
                'status':'error',
                'message':'Not Found'
                
            },status=status.HTTP_404_NOT_FOUND)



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
            return Response({'status': 'error', 'error': 'School not found or you are not the owner'}, status=status.HTTP_400_BAD_REQUEST)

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

    def post(self, request):
        serializer = SchoolSerializer(data=request.data, partial = True)
        if serializer.is_valid():
            school = serializer.save(user=request.user)
            admin_role, _ = Role.objects.get_or_create(code = 'ADMIN')
            staff = Staff.objects.create(school=school, user=request.user)
            staff.roles.set([admin_role])
            return Response({'status': 'success', 'school': SchoolSerializer(school).data, 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)
        return Response({'status': 'error', 'error': str(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        school = get_object_or_404(School, id=request.data['school_id'])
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
            return Response({'status': 'error', 'error': 'You are not authorized to create academic_cycle for this school'}, status=status.HTTP_400_BAD_REQUEST)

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

    def get(self, request):
        student_id = request.GET.get('student_id')
        school_id = request.GET.get('school_id')
        if not student_id or not school_id:
            return Response({'status': 'error', 'error': 'Missing required parameters'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            ssp = StudentSchoolProfile.objects.get(user=student_id, school=school_id, is_deleted=False)
            return Response({'status': 'success', 'profile': StudentSchoolProfileSerializer(ssp).data}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Student profile not found'}, status=status.HTTP_404_NOT_FOUND)

class SchoolStudentProfilsView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        school_id = request.GET.get('school_id')
        if not school_id:
            return Response({'status': 'error', 'error': 'Missing Schpol ID parameters'}, status=status.HTTP_400_BAD_REQUEST)
        ssps = StudentSchoolProfile.objects.filter(school=school_id, is_deleted=False)
        return Response({'status': 'success', 'profiles': StudentSchoolProfileSerializer(ssps,many=True).data}, status=status.HTTP_200_OK)

class SchoolProfilesView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        return Response({'status': 'success', 'profiles': get_all_school_profiles(request)}, status=status.HTTP_200_OK)


class FeedbackView(APIView):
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
            teacher_school_profile = TeacherSchoolProfile.objects.get(user=teacher_campus_profile.user, school=school, is_deleted=False)
            teacher_campus_profile = TeacherCampusProfile.objects.get(campus=campus, is_deleted=False, school_profile = teacher_school_profile)
            serialized_campus_profile = TeacherCampusProfileSerializer(teacher_campus_profile).data
            serialized_school_profile = TeacherSchoolProfileSerializer(teacher_school_profile).data
            serialized_campus_profile['school_profile'] = serialized_school_profile
            return Response({'status': 'success', 'profile': serialized_campus_profile}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Campus not found', 'profile': False}, status=status.HTTP_404_NOT_FOUND)
        
class SchoolTeacherCampusProfilesView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school = School.objects.get(id=request.GET.get('school_id'))
            teacher_campus_profile = TeacherCampusProfile.objects.filter(is_deleted=False, school=school)
            serialized_campus_profiles = TeacherCampusProfileSerializer(teacher_campus_profile, many=True).data
            return Response({'status': 'success', 'profiles': serialized_campus_profiles}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Campus not found', 'profile': False}, status=status.HTTP_404_NOT_FOUND)
        
class SchoolTeacherProfilesView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school = School.objects.get(id=request.GET.get('school_id'))
            teacher_school_profile = TeacherSchoolProfile.objects.filter(is_deleted=False, school=school)
            serialized_school_profiles = TeacherSchoolProfileSerializer(teacher_school_profile, many=True).data
            return Response({'status': 'success', 'profiles': serialized_school_profiles}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'school not found', 'profile': False}, status=status.HTTP_404_NOT_FOUND)
        

class SchoolProfileView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school = School.objects.get(id=request.GET.get('school_id'))
            profile = SchoolSerializer(school).data
            profile['campuses'] = CampusSerializer(
                Campus.objects.filter(school=school), many=True).data
            for campus in profile['campuses']:
                campus['students'] = StudentSchoolProfileSerializer(StudentSchoolProfile.objects.filter(campus=campus['id'],school = school.id), many=True).data
                campus['teachers'] = TeacherSchoolProfileSerializer(TeacherSchoolProfile.objects.filter(campuses=campus['id'],school = school.id), many=True).data
            profile['teacher_school_profiles'] = TeacherSchoolProfileSerializer(
                TeacherSchoolProfile.objects.filter(school=school, is_deleted=False), many=True).data
            profile['teacher_campus_profiles'] = TeacherCampusProfileSerializer(
                TeacherCampusProfile.objects.filter(school_profile__school=school, is_deleted=False), many=True).data
            profile['teacher_class_profiles'] = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(school = school,is_deleted = False), many=True).data
            profile['student_school_profiles'] = StudentSchoolProfileSerializer(
                StudentSchoolProfile.objects.filter(school=school, is_deleted=False), many=True).data
            return Response({'status': 'success', 'profile': profile}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'school not found', 'profile': False}, status=status.HTTP_404_NOT_FOUND)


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
            student_profiles = StudentSchoolProfile.objects.filter(school_class=class_id,school=school_id,campus=campus_id, is_deleted=False)
            serialized_student_profiles = StudentSchoolProfileSerializer(student_profiles, many=True).data
            school_class = SchoolClass.objects.get(id=class_id)
            serialized_school_class = SchoolClassSerializer(school_class).data
            return Response({'status': 'success', 'profiles': {
                'students': serialized_student_profiles,'class':serialized_school_class
            }}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Class not found', 'profile': False}, status=status.HTTP_404_NOT_FOUND)
        

class SchoolDetailView(APIView):
    permission_classes = ([AllowAny])

    def get(self, request):
        try:
            school_id = request.GET.get('school_id')
            school = School.objects.get(slug=school_id)
            return Response({'status': 'success', 'data':SchoolSerializer(school).data}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'School not found', 'profile': False}, status=status.HTTP_404_NOT_FOUND)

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
        cls = r.student_school_profile.school_class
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
    ssp_qs = StudentSchoolProfile.objects.filter(school=school, is_deleted=False).select_related('student', 'school_class')
    for ssp in ssp_qs:
        student = ssp.student
        school_class = ssp.school_class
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
            rule = PromotionRule.objects.filter(school=school, school_class=school_class).first()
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

        if promote and school_class:
            if school_class.next_class:
                to_class = school_class.next_class
                student.school_class = to_class
                student.save()
                ssp.school_class = to_class
                ssp.save()
                StudentPromotionHistory.objects.create(
                    student_school_profile=ssp,
                    from_class=school_class,
                    to_class=to_class,
                    promotion_type=StudentPromotionHistory.AUTO,
                    performed_by=None,
                    reason="Auto promotion on session rollover"
                )
            else:
                # graduate
                student.graduated = True
                student.school_class = None
                student.save()
                ssp.school_class = None
                ssp.save()
                StudentPromotionHistory.objects.create(
                    student_school_profile=ssp,
                    from_class=school_class,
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
        for ssp in StudentSchoolProfile.objects.filter(id__in=ids).select_related('student', 'school_class'):
            student = ssp.student
            from_class = ssp.school_class
            if repeat:
                to_class = from_class
            else:
                to_class = next_class or (from_class.next_class if from_class else None)

            if to_class is None:
                student.graduated = True
                student.school_class = None
                student.save()
                ssp.school_class = None
                ssp.save()
            else:
                student.school_class = to_class
                student.save()
                ssp.school_class = to_class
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
        report, _ = Report.objects.get_or_create(student_school_profile=ssp, academic_cycle=academic_cycle, defaults={'school_class': ssp.school_class})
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
            report, _ = Report.objects.get_or_create(student_school_profile=ssp, academic_cycle=academic_cycle, defaults={'school_class': ssp.school_class})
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
        reports = Report.objects.filter(academic_cycle_id=academic_cycle_id, student_school_profile__school_class__id=class_id).order_by('-average')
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
        




class SchoolAttendancesView(APIView):
    permission_classes = [IsAuthenticated]
    PAGE_SIZE = 20

    def get(self, request):
        school_id = request.GET.get("school_id")
        page_number = request.GET.get("page", 1)
        start_date = request.GET.get("start_date")
        end_date = request.GET.get("end_date")

        if not school_id:
            return Response(
                {"error": "school_id is required"},
                status=400
            )

        # ✅ Ensure school exists
        try:
            school = School.objects.get(id=school_id)
        except School.DoesNotExist:
            return Response(
                {"error": "School not found"},
                status=404
            )

        # ✅ Permission: owner OR admin
        # if not (
        #     school.user == request.user
        #     or school.admins.filter(id=request.user.id).exists()
        # ):
        #     return Response(
        #         {"error": "You do not have permission to view this school's attendance"},
        #         status=400
        #     )

        # ✅ Base queryset
        queryset = Attendance.objects.filter(
            school=school
        ).select_related(
            "user", "campus"
        ).order_by("-clock_in_date_time")

        # ✅ Date filtering (optional)
        if start_date:
            queryset = queryset.filter(
                clock_in_date_time__date__gte=parse_date(start_date)
            )

        if end_date:
            queryset = queryset.filter(
                clock_in_date_time__date__lte=parse_date(end_date)
            )

        # ✅ Pagination
        paginator = Paginator(queryset, self.PAGE_SIZE)
        page = paginator.get_page(page_number)

        serializer = AttendanceSerializer(page.object_list, many=True)

        return Response({'status':'success',
            "attendances": serializer.data,
            "pagination": {
                "current_page": page.number,
                "total_pages": paginator.num_pages,
                "page_size": self.PAGE_SIZE,
                "total_items": paginator.count,
                "has_next": page.has_next(),
                "has_previous": page.has_previous(),
            }
        }, status=status.HTTP_200_OK)

       

class SchoolBrandingView(APIView):
    """
    POST   → Create branding if it does not exist
    PUT    → Update branding
    """
    def get(self, request):
        school_id = request.GET.get('school_id')
        try:
            school = School.objects.get(id=school_id)
            serializer = BrandingSerializer(
                school.branding,
                data=request.data,
                partial=True,
            )
            serializer.is_valid(raise_exception=True)
            branding = serializer.save()

            return Response(
                {'status':'success','data': BrandingSerializer(branding).data},
                status=status.HTTP_200_OK,
            )
        except ObjectDoesNotExist:
            return Response(
                {"error": "Branding not found for this school."},
                status=status.HTTP_400_BAD_REQUEST,
            )
    

    def post(self, request):
        school_id = request.data['school_id']
        school = get_object_or_404(School, id=school_id)

        if hasattr(school, "branding"):
            return Response(
                {"error": "Branding already exists for this school."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = BrandingSerializer(
            data={**request.data, "school": school.id}
        )
        serializer.is_valid(raise_exception=True)
        branding = serializer.save()

        return Response(
           {'status':'success','data': BrandingSerializer(branding).data},
            status=status.HTTP_200_OK,
        )




    def put(self, request):
        school_id = request.data.get("school_id")
        school = get_object_or_404(School, id=school_id)

        branding, _ = Branding.objects.get_or_create(school=school)

        serializer = BrandingSerializer(
            branding,
            data=request.data,
            partial=True,
        )
        if serializer.is_valid():
            branding = serializer.save()

            return Response(
                {
                    "status": "success",
                    "data": BrandingSerializer(branding).data,
                },
                status=status.HTTP_200_OK,
            )
        else:
            print(request.data)
            print(serializer.errors)
            return Response(
                    {
                        "status": "error",
                        "error": serializer.error_messages,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )


class StaffUpdateDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        staff_id = request.data.get("staff_id")
        roles = request.data.get("roles")  # expected: ["ADMIN", "TEACHER"]
        is_active = request.data.get("is_active")

        try:
            staff =    Staff.objects.get(id=staff_id,
            school__user=request.user,
            is_active = True,
        )
        except ObjectDoesNotExist:
            return Response(
                    {"status": "error", "error": "Staff not found"},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # ---- Update roles (replace semantics) ----
        if roles is not None:
            role_qs = Role.objects.filter(code__in=roles)
            try:
                role_qs.get(code = 'TEACHER')
                teacher_exists = TeacherSchoolProfile.objects.filter(
                    user__email=staff.user.email,
                    school=staff.school,
                    is_deleted=False,
                ).exists()

                if not teacher_exists:
                    TeacherSchoolProfile.objects.get_or_create(
                        user=staff.user,
                        school=staff.school,
                        defaults={"is_deleted": False},
                    )
            except ObjectDoesNotExist:
                teacher_school_profiles = TeacherSchoolProfile.objects.filter(user=staff.user, school_id=staff.school.id, is_deleted=False)
                teacher_school_profiles.delete()
            if role_qs.count() != len(roles):
                return Response(
                    {"status": "error", "error": "One or more roles are invalid"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            staff.roles.set(role_qs)

        # ---- Update active state ----
        if is_active is not None:
            staff.is_active = bool(is_active)

        staff.save()

        return Response(
            {"status": "success"},
            status=status.HTTP_200_OK
        )

    def delete(self, request):
        staff_id = request.data.get("staff_id")

        staff = get_object_or_404(
            Staff,
            id=staff_id,
            school__user=request.user
        )

        # Soft delete
        staff.is_active = False
        staff.save(update_fields=["is_active"])

        return Response(
            {"status": "success"},
            status=status.HTTP_204_NO_CONTENT
        )  

class InviteStaffView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        email = str(request.data.get("email", "")).lower()
        roles = request.data.get("roles", [])
        school_id = request.data.get("school_id")

        if not email or not roles:
            return Response(
                {"status": "error", "error": "Email and roles are required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            school = School.objects.get(id=school_id, user=request.user)
        except ObjectDoesNotExist:
            return Response(
                {"status": "error", "error": "School not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        role_qs = Role.objects.filter(code__in=roles)
        if role_qs.count() != len(roles):
            return Response(
                {"status": "error", "error": "One or more roles are invalid"},
                status=status.HTTP_400_BAD_REQUEST
            )

        staff_invite, created = StaffInvite.objects.get_or_create(
            email=email,
            school=school,
            invited_by=request.user,
            is_accepted=False,
            is_rejected=False,
            is_deleted=False,
        )

        # Replace roles every time
        staff_invite.roles.set(role_qs)

        # ---- Email ----
        invite_email_template = "academy/staff_invite_email.html"
        context = {
            "school": school,
            "roles": ", ".join(r.get_code_display() for r in role_qs),
            "url": f"{settings.HOST_URL}/staff/invite/{staff_invite.id}",
        }

        message = render_to_string(invite_email_template, context)
        subject = "Staff Invitation – SchoolMummy"

        threading.Thread(
            target=resend_sendmail,
            args=(subject, [email], message),
        ).start()

        return Response(
            {"status": "success"},
            status=status.HTTP_202_ACCEPTED
        )

