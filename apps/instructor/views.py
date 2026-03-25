
import threading
from django.shortcuts import render, redirect
from django.http import FileResponse, JsonResponse
from django.core.exceptions import ObjectDoesNotExist
from django.template.loader import render_to_string
from django.contrib import messages
from django.views.generic.base import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.academy.models import Lesson, Module, School, StudentClassProfile, TeacherInvite, Topics
from apps.account.email_sender import EmailSender
from apps.account.threads import EmailThread
from apps.attendance.models import Attendance
from apps.attendance.serializer import AttendanceSerializer
from apps.classrooms.models import Assignment, AssignmentSubmission, Messages
from apps.classrooms.serializers import AssignmentSerializer, AssignmentSubmissionSerializer, MessageSerializer
from rest_framework.response import Response
from apps.administrator.models import Administrator
from apps.authentication.serializers import UserSerializer
from apps.instructor.models import JoinRequest, TeacherCampusProfile, TeacherClassProfile, TeacherSchoolProfile,Contract,TeacherInvoice
from apps.instructor.serializer import ( JoinRequestSerializer, LessonSerializer, ModuleSerializer, ReportSerializer, 
                                       SchoolSerializer, ScoreSerializer, StudentClassProfileSerializer,
                                         StudentSchoolProfileSerializer, ContractSerializer,
                                         TeacherCampusProfileSerializer, TeacherClassProfileSerializer,
                                           TeacherInviteSerializer, TeacherSchoolProfileSerializer, TopicSerializer,TeacherInvoiceSerializer)
from apps.student.models import *
from apps.student.serializers import StudentSerializer
from apps.utils.email_sender import resend_sendmail
from sms import settings
from apps.authentication.models import User
from rest_framework.views import APIView, status
import openpyxl
from rest_framework.permissions import IsAuthenticated,AllowAny
from django.conf import settings
from django.utils import timezone
from django.db import transaction
from django.db.models import Q
from django.core.paginator import Paginator
from django.utils.dateparse import parse_date
from apps.pay.models import(Invoice,Payment,PaymentAttempt)
from apps.aps.tasks import send_invoice_reminder,send_invoice_email,teacher_payment_invoice,resend_or_approve_teacher_payment_invoice
from rest_framework_simplejwt.authentication import JWTAuthentication
from apps.account.models import ProfessionalProfile
from apps.account.serializers import ProfessionalProfileSerializer
from apps.parents.serializers import ParentChildSerializer
from apps.parents.models import ParentChild
from apps.pay.models import Wallets,Transaction
from datetime import timedelta
import datetime
from apps.pay.paystackUtils import get_banks



class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'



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


def get_instructor(request):
    instructor = Teacher.objects.get(user=request.user)
    return instructor


class InstructorCheck():

    def __init__(self) -> None:
        pass

    def dispatch(self, request, *args, **kwargs):
        try:
            self.instructor = Teacher.objects.get(user=request.user)
            return super().dispatch(request, *args, **kwargs)
        except ObjectDoesNotExist:
            messages.error(
                request, "You do not have teacher profile which is required to access the page you requested")
            return PermissionDenied().dispatch(request)


def get_go_to(request):
    return request.META['QUERY_STRING']


def contextObj(request):

    data = {}
    data['session'] = Session.objects.get(is_current=True)
    return data


def school_teacher_check_decorator(func):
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
                TeacherSchoolProfile.objects.get(
                    school=school_id, user=request.user, is_admin=True, is_deleted=False)
            except Exception:
                return Response({'status': 'error', 'error': 'Unauthorized'}, status=status.HTTP_404_NOT_FOUND)
        return func(self, request, *args, **kwargs)
    return wrapper


def getAllTeacherSchoolProfiles(request):
    # try:
    teacher_profiles = TeacherSchoolProfileSerializer(TeacherSchoolProfile.objects.filter(school__is_deleted = False,
        user=request.user, is_deleted=False), many=True).data
    return teacher_profiles

def getAllTeacherClassProfiles(request):
    # try:
    teacher_profiles = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(school__is_deleted = False,
        user=request.user, is_deleted=False), many=True).data
    return teacher_profiles


def getTeacherSchoolProfile(request):
    # try:
    teacher_profile = TeacherSchoolProfileSerializer(TeacherSchoolProfile.objects.get(
        user=request.user, id=request.data['school_profile_id'], is_deleted=False)).data
    return teacher_profile
    # except Exception as e:
    #     print(e)
    #     return []

def getSchool(request):
    try:
        school = SchoolSerializer(School.objects.get(
            id=request.data['school_id'], is_deleted=False)).data
        return school
    except ObjectDoesNotExist:
        return False


class TeachACourse(InstructorCheck, TemplateView):
    def get(self, request):
        html = 'instructor/teach.html'

        context = contextObj(request)

        courses = list(Courses.objects.all())
        context['courses'] = courses

        daysperweek = DaysPerWeek.objects.all()
        context['daysperweek'] = daysperweek
        try:
            context['title'] = 'Add a course | algoridm platforms limited'
        except AttributeError:
            pass
        return render(request, html, context)

    def post(self, request):

        user = request.user
        cv = request.FILES['cv']
        appraisal_link = request.POST['appraisal_link']

        try:
            days = DaysPerWeek.objects.get(id=request.POST['days-per-week'])
        except Exception:
            messages.error(request, message="Selected days not available")
            return self.get(request)
        course = request.POST['course']
        try:
            course = Courses.objects.get(id=course)

        except ObjectDoesNotExist:
            messages.error(request, message="Selected course not found")
            return self.get(request)

        try:
            instructor = Instructors.objects.get(
                user=user, course=course, )
            messages.error(
                request, message="Existing application already exist. Kindly wait for our response")
            instructor_onboarding_notification_template = 'emails/instructor_onboarding_notification.html'
            context = {}
            context['user'] = user
            context['instructor'] = instructor
            message = render_to_string(
                instructor_onboarding_notification_template, context)
            subject = f"{course.name} instructor"

            EmailThread(EmailSender(['info.algoridm@gmail.com'],
                                    settings.EMAIL_CREDENTIALS['academy'], message, message, subject)).start()
            return self.get(request)
        except ObjectDoesNotExist:
            instructor = Instructors.objects.create(
                user=user, course=course, days=days, cv=cv, appraisal_video_link=appraisal_link)

        messages.success(request, message="""Congratulations, your application was successfully submitted and is being reviewed.
                          We would get back to you with the status of your application.""")
        instructor_onboarding_notification_template = 'emails/instructor_onboarding_notification.html'
        context = {}
        context['user'] = user
        context['instructor'] = instructor
        message = render_to_string(
            instructor_onboarding_notification_template, context)
        subject = f"{course.name} instructor"

        EmailThread(EmailSender(['info.algoridm@gmail.com'],
                    settings.EMAIL_CREDENTIALS['academy'], message, message, subject)).start()
        return redirect('academy_dashboard')


class Dashboard(APIView):

    permission_classes = ([IsAuthenticated])

    def get(self, request):
        invitations = TeacherInviteSerializer(TeacherInvite.objects.filter(
            email=request.user.email).order_by('-date_time_added'), many=True).data
        school_profiles = TeacherSchoolProfile.objects.filter(
            user=request.user, is_deleted=False)
        serialized_school_profiles = TeacherSchoolProfileSerializer(
            school_profiles, many=True).data
        school_ids = []
        for profile in school_profiles:
            school_ids.append(profile.school)
        students = StudentSerializer(Student.objects.filter(
            campus__school__in=school_ids, is_deleted=False), many=True).data
        dashboard = {}
        dashboard['teacher_invitations'] = invitations
        dashboard['students'] = students
        dashboard['schools'] = serialized_school_profiles
        return Response({'dashboard': dashboard, 'status': 'success', }, status=status.HTTP_202_ACCEPTED)


class Scores(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        term_id = request.GET.get('term_id')
        subject_id = request.GET.get('subject_id')
        class_id = request.GET.get('class_id')
        scores = ScoreSerializer(Score.objects.filter(
            term=term_id, school_class=class_id, student_school_profile__is_deleted=False), many=True).data
        return Response({'scores': scores, 'status': 'success'})

    def post(self, request):
        try:
            student_school_profile = StudentSchoolProfile.objects.get(
                id=request.data['student_school_profile_id'], campus=request.data['campus_id'], school=request.data['school_id'], is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Student School Profile not found'}, status=status.HTTP_404_NOT_FOUND)
        request.data['student_school_profile'] = student_school_profile.id
        score = ScoreSerializer(data=request.data)
        if score.is_valid():
            try:

                score = score.save()
            except Exception as e:
                if 'unique' in str(e).lower():
                    error = "Student's Score already added!"
                else:
                    error = str(e)
                return Response({'status': 'error', 'error': str(error)}, status=status.HTTP_400_BAD_REQUEST)
            report = Report.objects.get_or_create(
                user=student_school_profile.user,  student_school_profile=student_school_profile, term=score.term, school_class=score.school_class)[0]
            if score not in report.scores.all():
                report.scores.add(score)
            scores = ScoreSerializer(Score.objects.filter(
                school_class=score.school_class, term=score.term, student_school_profile__is_deleted=False), many=True).data
            return Response({'status': 'success', 'scores': scores}, status=status.HTTP_200_OK)
        else:
            print(score.errors)
            return Response({'status': 'error', 'error': str(score.errors)}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        score = Score.objects.get(id=request.data['id'])
        score = ScoreSerializer(instance=score, data=request.data)
        if score.is_valid():
            try:
                score = score.save()
            except Exception as e:
                if 'unique' in str(e).lower():
                    error = "Student's Score already added!"
                else:
                    error = str(e)
                return Response({'status': 'error', 'error': error})
            scores = ScoreSerializer(Score.objects.filter(
                school_class=score.school_class, term=score.term, student_school_profile__is_deleted=False), many=True).data
            return Response({'status': 'success', 'scores': scores})
        else:
            return Response({'status': 'error', 'error': score.errors})

    def delete(self, request):
        try:
            score = Score.objects.get(id=request.data['id'])
            score.delete()
            scores = ScoreSerializer(Score.objects.filter(
                school_class=score.school_class, term=score.term, student_school_profile__is_deleted=False), many=True).data
            return Response({'status': 'success', 'scores': scores})
        except ObjectDoesNotExist:

            return Response({'status': 'error', 'error': 'Score does not exist'})


class DownloadScoresTemplate(APIView):
    def get(self, request, subject_id, class_id):
        context = contextObj(request)
        campus = get_instructor(request).campus
        try:
            school_class = SchoolClass.objects.get(id=class_id)
        except ObjectDoesNotExist:
            return redirect('instructor_dashboard')
        students = Student.objects.filter(school_class=school_class)
        subject = Subject.objects.get(teacher=request.user, id=subject_id)
        # Create a new Excel workbook
        workbook = openpyxl.Workbook()
        # Select the default sheet (usually named 'Sheet')
        sheet = workbook.active
        # Add data to the Excel sheet
        data = [
            ["ID", "FIRST NAME", "LAST NAME", "CA", "TEST", "EXAM", 'TOTAL'],
        ]
        column_counter = 2
        for student in students:
            data.append([student.sidn, student.user.first_name, student.user.last_name,
                        '', '', '', f'=SUM(D{column_counter}+E{column_counter}+F{column_counter})'])
            column_counter += 1
        for row in data:
            sheet.append(row)
        # Save the workbook to a file
        workbook_name = "my_excel_file.xlsx"
        workbook.save(workbook_name)
        file = open(workbook_name, 'rb')
        # buffer = io.BytesIO(score_template)
        filename = f'{subject.name}-template'.replace(' ', '')
        filename = f'{filename}.xlsx'
        # file_bytes =
        # with open(filename,'wb') as pdf_file:
        #     pdf_file.write(buffer.getbuffer())
        return FileResponse(file, as_attachment=True, filename=filename)


class UploadScores(APIView):
    def get(self, request, class_id, subject_id):
        template = 'instructor/upload_score_template.html'
        context = contextObj(request)
        try:
            school_class = SchoolClass.objects.get(id=class_id)
        except ObjectDoesNotExist:
            return JsonResponse({'form': "<p class='text-danger'>SchoolClass not found>/p>"})
        students = Student.objects.filter(school_class=school_class)
        context['students'] = students
        context['class'] = school_class
        subject = Subject.objects.get(teacher=request.user, id=subject_id)
        context['subject'] = subject
        context['term'] = Term.objects.get(is_current=True)
        form = render_to_string(template, context, request)
        return JsonResponse({'form': form})

    def post(self, request, class_id, subject_id):
        context = contextObj(request)
        score_template = request.FILES.getlist('[]')[0]
        wb = openpyxl.load_workbook(score_template).active
        wb_data = list(wb.rows)[1:]
        subject = Subject.objects.get(id=subject_id)
        school_class = SchoolClass.objects.get(id=class_id)
        term = Term.objects.get(is_current=True)
        context['term'] = term

        for row in wb_data:

            try:
                student = Student.objects.get(sidn=row[0].value)
                try:
                    score = Score.objects.get(
                        school_class=school_class, term=term, subject=subject, student=student)
                    score.delete()
                    Score.objects.create(school_class=school_class, term=term, subject=subject, student=student, ca=row[3].value,
                                         test=row[4].value, exam=row[5].value)
                except ObjectDoesNotExist:
                    Score.objects.create(school_class=school_class, term=term, subject=subject, student=student, ca=row[3].value,
                                         test=row[4].value, exam=row[5].value)
            except ObjectDoesNotExist:
                pass
        term = Term.objects.get(is_current=True)
        scores = Score.objects.filter(
            school_class=class_id, subject=subject_id, term=term)
        context['scores'] = scores
        context['subject'] = subject
        context['class'] = school_class

        template = 'instructor/score_items.html'
        scores_html = render_to_string(template, context, request)
        return JsonResponse({'status': 'success', 'message': "Scores added successfully <i class='fa fa-check-circle'></i>", 'html': scores_html})


class JoinRequestView(APIView):

    queryset = User.objects.all()
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        join_request = JoinRequestSerializer(
            id=request.data['id'], many=False).data
        return Response({'request': join_request, 'status': 'success', }, status=status.HTTP_202_ACCEPTED)

    def post(self, request):
        try:
            JoinRequest.objects.get(
                school=request.data['school'], user=request.user, is_accepted=False, is_rejected=False, is_deleted=False)
            return Response({'status': 'error', 'error': 'You already have a pending request'}, status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            try:
                JoinRequest.objects.get(
                    school=request.data['school'], user=request.user, is_accepted=True, is_deleted=False)
                return Response({'status': 'error', 'error': 'Your request has been approved for this school'}, status=status.HTTP_202_ACCEPTED)
            except ObjectDoesNotExist:
                try:
                    JoinRequest.objects.get(
                        school=request.data['school'], user=request.user, is_rejected=True, is_deleted=False)
                    return Response({'status': 'error', 'error': 'Sorry! Your request was rejected.'}, status=status.HTTP_202_ACCEPTED)
                except ObjectDoesNotExist:
                    pass
        serializer = JoinRequestSerializer(data=request.data)
        if serializer.is_valid():
            join_request = serializer.save()
            join_email_template = 'instructor/join_request_email.html'
            context = {}
            context['teacher'] = join_request.user
            school_admin = Administrator.objects.get(
                user=join_request.school.user).user
            context['school_admin'] = school_admin
            context['url'] = f'{settings.HOST_URL}/join-request/{join_request.id}'
            message = render_to_string(join_email_template, context)
            subject = "Teacher Join Request"
            threading.Thread(target=resend_sendmail, args=(
                subject, [school_admin.email], message,)).start()
            return Response({'status': 'success', }, status=status.HTTP_202_ACCEPTED)
        else:
            print(serializer.errors)
            return Response({'status': 'error', 'error': str(serializer.error_messages)}, status=status.HTTP_400_BAD_REQUEST)


class TeacherProfilesView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        return Response({'profiles': getAllTeacherSchoolProfiles(request), 'status': 'success', }, status=status.HTTP_202_ACCEPTED)
    
    
class TeacherClassProfilesView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        return Response({'profiles': getAllTeacherClassProfiles(request), 'status': 'success', }, status=status.HTTP_202_ACCEPTED)


class StudentReport(APIView):
    permission_classes = ([IsAuthenticated])

    def put(self, request):
        user_profile = Profile.objects.get(user=request.user)
        if user_profile.is_admin:
            try:
                admin_school = School.objects.get(
                    user=request.user, id=request.data['school_id'])
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'You are not authorized to perform this action'}, status=status.HTTP_403_FORBIDDEN)
        else:
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(
                    user=request.user, school=request.data['school_id'], is_deleted=False)
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'You are not authorized to perform this action'}, status=status.HTTP_403_FORBIDDEN)
        try:
            report = Report.objects.get(
                id=request.data['report_id'], student_school_profile=request.data['student_id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Report not found'}, status=status.HTTP_404_NOT_FOUND)
        report = ReportSerializer(instance=report, data=request.data)
        if report.is_valid():
            report = report.save()
            if user_profile.is_teacher:
                return Response({'status': 'success', 'profiles': getAllTeacherSchoolProfiles(request)}, status=status.HTTP_200_OK)
            elif user_profile.is_admin:
                return Response({'status': 'success'}, status=status.HTTP_200_OK)
        else:
            return Response({'status': 'error', 'error': str(report.errors)}, status=status.HTTP_400_BAD_REQUEST)


class TeacherInviteView(APIView):

    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            invitation = TeacherInvite.objects.get(
                id=request.GET.get('invite_id'))
            serialized_invitation = TeacherInviteSerializer(
                invitation, many=False).data
            return Response({'invitation': serialized_invitation, 'status': 'success', }, status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response({'error': 'Invitation not found', 'status': 'error', }, status=status.HTTP_404_NOT_FOUND)

    def post(self, request):
        action = request.data['action']
        try:
            invitation = TeacherInvite.objects.get(
                id=request.data['invite_id'], email=request.user.email, is_accepted=False, is_rejected=False, is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'error': 'Invitation not found', 'status': 'error', }, status=status.HTTP_404_NOT_FOUND)

        if action == 'accept':
            invitation.is_accepted = True
            # teacher = Teacher.objects.get(user__email=invitation.email)
            try:
                TeacherSchoolProfile.objects.get(
                    user__email=invitation.email, school=invitation.school, is_deleted=False)
                return Response({'error': 'Teacher already added', 'status': 'error', }, status=status.HTTP_202_ACCEPTED)
            except ObjectDoesNotExist:
                school_profile,_ = TeacherSchoolProfile.objects.get_or_create(
                    user=request.user, school=invitation.school)
                join_email_template = 'instructor/invitation_accepted_email.html'
                context = {}
                context['teacher'] = request.user
                context['admin'] = invitation.school.user
                context['url'] = f'{settings.HOST_URL}/teacher/{invitation.school.id}/{school_profile.id}'
                message = render_to_string(join_email_template, context)
                subject = "Invitation Accepted - SchoolMummy"
                threading.Thread(target=resend_sendmail, args=(
                    subject, [invitation.school.user.email], message,)).start()

        elif action == 'reject':
            invitation.is_rejected = True
            join_email_template = 'instructor/invitation_rejected_email.html'
            context = {}
            context['teacher'] = UserSerializer(request.user).data
            context['admin'] = invitation.school.user
            message = render_to_string(join_email_template, context)
            subject = "Invitation Rejected - SchoolMummy"
            threading.Thread(target=resend_sendmail, args=(
                subject, [invitation.school.user.email], message,)).start()
        invitation.save()
        return Response({'profiles': (request), 'status': 'success', 'is_accepted': action == 'accept'}, status=status.HTTP_202_ACCEPTED)


class InviteTeacherView(APIView):

    permission_classes = ([IsAuthenticated])

    def get(self, request):
        join_request = JoinRequestSerializer(
            id=request.data['id'], many=False).data
        return Response({'request': join_request, 'status': 'success', }, status=status.HTTP_202_ACCEPTED)

    def post(self, request):

        email = str(request.data['teacher_email']).lower()
        # try:
        #     user = User.objects.get(email=email)
        #     teacher = Teacher.objects.get(user=user)
        # except ObjectDoesNotExist:
        #     return Response( {'status':'error','error':'Teacher with provided email address not found'},status=status.HTTP_404_NOT_FOUND)
        try:
            school_id = request.data['school_id']
            campus_id = request.data['campus_id']
            campus_profile = TeacherCampusProfile.objects.get(
                user=request.user, school_profile__school=school_id, campus=campus_id, is_admin=True, is_deleted=False)
            school = campus_profile.school
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'School not found'}, status=status.HTTP_404_NOT_FOUND)
        invite_email_template = 'administrator/teacher_invite_email.html'
        context = {}
        try:
            teacher_invite = TeacherInvite.objects.get(
                school=school_id, email=email, is_accepted=False, is_rejected=False, is_deleted=False)
            # context['teacher'] = teacher
            context['school'] = school
            context['url'] = f'{settings.HOST_URL}/sms/teacher/invite/{teacher_invite.id}'
            message = render_to_string(invite_email_template, context)
            subject = "School Invitation - SchoolMummy"
            threading.Thread(target=resend_sendmail, args=(
                subject, [email], message,)).start()
            return Response({'status': 'success'}, status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            teacher_invite = TeacherInvite.objects.create(
                email=email, school=school, invited_by=request.user)
            # context['teacher'] = teacher
            context['school'] = school
            context['url'] = f'{settings.HOST_URL}/sms/teacher/invite/{teacher_invite.id}'
            message = render_to_string(invite_email_template, context)
            subject = "School Invitation - SchoolMummy"
            threading.Thread(target=resend_sendmail, args=(
                subject, [email], message,)).start()
            return Response({'status': 'success', }, status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            return Response({'status': 'error', 'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StudentView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        return Response({'status': 'success', 'profiles': getAllTeacherSchoolProfiles(request)}, status=status.HTTP_200_OK)

    def post(self, request):

        user = UserSerializer(data=request.data)
        school_initials = ''
        school_name_words = Campus.objects.get(
            id=request.data['campus']).school.name.strip().split(' ')
        for word in school_name_words:
            school_initials += word[0]
        school_class = SchoolClass.objects.get(id=request.data['school_class'])
        sidn = f'{school_initials}{school_class.index}{str(round(random.random() * 9999999999999999))[:5]}'.lower(
        )
        password = str(round(random.random() * 9999999999999999))[:6]
        request.data['email'] = f'{sidn}@schoolmummy.com'
        request.data['username'] = sidn
        request.data['is_active'] = 1
        request.data['password'] = password
        request.data['sidn'] = sidn
        user = UserSerializer(data=request.data)
        if user.is_valid():
            pass
        else:
            return Response({'status': 'error', 'error': str(user.errors)}, status=status.HTTP_400_BAD_REQUEST)

        # user.instance.set_password(password)
        user = user.save()
        request.data['user'] = user.pk
        request.data['created_by'] = request.user.pk
        request.data['is_admin_created'] = True
        student = StudentSerializer(data=request.data)
        if student.is_valid():
            try:
                student.save()
            except Exception as e:
                user.delete()
                return Response({'status': 'error', 'error': "An error occured. Try again later."}, status=status.HTTP_400_BAD_REQUEST)

            student_profile = Profile.objects.get_or_create(user=user)[0]
            student_profile.is_student = True
            student_profile.save()
            student_school_profile = StudentSchoolProfile.objects.get_or_create(student=student.instance,
                                                                                school=student.instance.campus.school,
                                                                                is_deleted=False, campus=student.instance.campus, school_class=school_class)
            return Response({'status': 'success', 'profiles': getAllTeacherSchoolProfiles(request)}, status=status.HTTP_200_OK)
        else:
            user.delete()
            return Response({'status': 'error', 'error': str(student.errors)}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        student_school_profile = StudentSchoolProfile.objects.get(
            id=request.data['student_id'], school=request.data['school_id'])
        student = student_school_profile.student
        serialized_student = StudentSerializer(
            instance=student, data=request.data, partial=True)
        serialized_student_profile = StudentSchoolProfileSerializer(
            instance=student_school_profile, data=request.data, partial=True)
        user = student_school_profile.student.user
        serialized_user = UserSerializer(
            instance=user, data=request.data, partial=True)
        if not serialized_student.is_valid():
            return Response({'status': 'error', 'error': str(serialized_student.errors)}, status=status.HTTP_400_BAD_REQUEST)
        if not serialized_user.is_valid():
            return Response({'status': 'error', 'error': str(serialized_user.errors)}, status=status.HTTP_400_BAD_REQUEST)
        if not serialized_student_profile.is_valid():
            return Response({'status': 'error', 'error': str(serialized_student_profile.errors)}, status=status.HTTP_400_BAD_REQUEST)
        serialized_student_profile.save()
        serialized_student.save()
        serialized_user.save()

        return Response({'status': 'success', 'profiles': getAllTeacherSchoolProfiles(request)}, status=status.HTTP_200_OK)


class RemoveStudentFromSchool(APIView):

    permission_classes = ([IsAuthenticated])

    def post(self, request):
        teacher_campus_profile = TeacherCampusProfile.objects.filter(
            user=request.user, school=request.data['school_id'], is_deleted=False)
        if not teacher_campus_profile.exists():
            return Response({'error': 'You are not authorized to perform this action', 'status': 'error', }, status=status.HTTP_403_FORBIDDEN)
        teacher_campus_profile = teacher_campus_profile[0]
        if not teacher_campus_profile.is_admin:
            return Response({'error': 'You are not authorized to perform this action', 'status': 'error', }, status=status.HTTP_403_FORBIDDEN)
        student_school_profiles = StudentSchoolProfile.objects.filter(
            id=request.data['student_id'], school__user=teacher_campus_profile.school.user, school=request.data['school_id'], is_deleted=False)
        if not student_school_profiles.exists():
            return Response({'error': 'Student not found', 'status': 'error', }, status=status.HTTP_404_NOT_FOUND)
        student_profile = student_school_profiles[0]
        if student_profile.is_deleted:
            return Response({'error': 'Student already removed', 'status': 'error', }, status=status.HTTP_400_BAD_REQUEST)
        if not student_profile.student.user.is_active:
            return Response({'error': 'Student already removed', 'status': 'error', }, status=status.HTTP_400_BAD_REQUEST)
        other_school_student_active_student_profiles = StudentSchoolProfile.objects.filter(
            student=student_profile.student, is_deleted=False).exclude(school=student_profile.school)
        if student_profile.student.is_admin_created:
            if not other_school_student_active_student_profiles.exists():
                student_profile.student.is_deleted = True
                student_profile.save()
        else:
            return Response({'error': 'You cannot remove this student', 'status': 'error', }, status=status.HTTP_400_BAD_REQUEST)
        if not teacher_campus_profile.is_admin:
            return Response({'error': 'You cannot perform this action', 'status': 'error', }, status=status.HTTP_403_FORBIDDEN)
        student_school_profiles.update(is_deleted=True)
        return Response({'status': 'success', 'profiles': getAllTeacherSchoolProfiles(request)}, status=status.HTTP_202_ACCEPTED)


class TeacherView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        teacher_id = request.GET.get('teacher_id')
        campus_id = request.GET.get('campus_id')
        teacher_campus_profile = TeacherCampusProfile.objects.get(
            id=teacher_id, campus=campus_id, is_deleted=False)
        serialized_campus_profile = TeacherCampusProfileSerializer(
            teacher_campus_profile, many=False).data
        return Response({'profile': serialized_campus_profile, 'status': 'success', }, status=status.HTTP_202_ACCEPTED)


class AssignTeacherToClass(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        teacher_id = request.data['teacher_id']
        class_ids = request.data['class_ids']
        campus_id = request.data['campus_id']
        school_id = request.data['school_id']
        try:
            campus_profile = TeacherCampusProfile.objects.get(
                user=request.user, school=school_id, campus=campus_id, is_admin=True, is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Sorry! You cannot perform this action'})
        try:
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(
                    teacher=teacher_id, school=school_id, is_deleted=False)
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'Teacher Profile not found for this teacher'})
            try:
                teacher_campus_profile = TeacherCampusProfile.objects.get(
                   school_profile = teacher_school_profile, campus=campus_id, is_deleted=False)
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'Campus Profile not found for this teacher'})
        except Exception as e:
            return Response({'status': 'error', 'error': str(e)})
        existing_class_profiles = TeacherClassProfile.objects.filter(
            campus=campus_id, user=teacher_campus_profile.user, is_deleted=False)
        for existing_class_profile in existing_class_profiles:
            if existing_class_profile.id not in class_ids:
                existing_class_profile.delete()
        for class_id in class_ids:
            school_class = SchoolClass.objects.get(id=class_id)
            TeacherClassProfile.objects.get_or_create(school=teacher_campus_profile.school, campus=teacher_campus_profile.campus,
                                                      user=teacher_campus_profile.user, school_class=school_class, is_deleted=False)
        return Response({'status': 'success'})


class AssignSubjectToTeacher(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        teacher_id = request.data['teacher_id']
        subject_ids = request.data['subject_ids']
        class_id = request.data['class_id']
        campus_id = request.data['campus_id']
        school_id = request.data['school_id']
        try:
            campus_profile = TeacherCampusProfile.objects.get(
                user=request.user, school_profile__school=school_id, campus=campus_id, is_admin=True, is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Sorry! You cannot perform this action'}, status=status.HTTP_403_FORBIDDEN)
        try:
            # teacher = Teacher.objects.get(id=teacher_id)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(
                    teacher=teacher_id, school=school_id, is_deleted=False)
            except ObjectDoesNotExist:
                print(campus_id, school_id, teacher_id)
                return Response({'status': 'error', 'error': 'Teacher Profile not found for this teacher'}, status=status.HTTP_404_NOT_FOUND)
            try:
                teacher_campus_profile = TeacherCampusProfile.objects.get(
                    school_profile = teacher_school_profile, campus=campus_id, is_deleted=False)
            except ObjectDoesNotExist:
                return Response({'status': 'error', 'error': 'Campus Profile not found for this teacher'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'status': 'error', 'error': str(e)})
        teacher_class = TeacherClassProfile.objects.get(
            campus=campus_id, school_class=class_id, user=teacher_campus_profile.user, is_deleted=False)

        try:
            teacher_class.subjects.clear()
            for subject_id in subject_ids:
                teacher_class.subjects.add(Subject.objects.get(id=subject_id))
        except Exception as e:
            return Response({'status': 'error', 'error': str(e)})
        return Response({'status': 'success'})


class RemoveTeacherFromSchool(APIView):

    permission_classes = ([IsAuthenticated])

    def post(self, request):
        campus_id = request.data['campus_id']
        school_id = request.data['school_id']
        teacher_id = request.data['teacher_id']
        try:
            campus_profile = TeacherCampusProfile.objects.get(
                user=request.user, school_profile__school=school_id, campus=campus_id, is_admin=True, is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Sorry! You cannot perform this action'}, status=status.HTTP_403_FORBIDDEN)
        teacher = Teacher.objects.get(id=teacher_id)
        school = School.objects.get(id=school_id)
        teacher_school_profiles = TeacherSchoolProfile.objects.filter(
            user=teacher_id, school=school_id, is_deleted=False)
        teacher_campus_profiles = TeacherCampusProfile.objects.filter(
            user=teacher_id, campus=campus_id, is_deleted=False)
        teacher_class_profiles = TeacherClassProfile.objects.filter(
            user=teacher_id, campus=campus_id, is_deleted=False)
        for profile in teacher_school_profiles:
            profile.delete()
        for profile in teacher_campus_profiles:
            profile.delete()
        for profile in teacher_class_profiles:
            profile.delete()
        try:
            join_request = JoinRequest.objects.get(
                school=school, user=teacher.user, is_deleted=False)
            join_request.delete()
        except Exception:
            pass
        return Response({'profiles': getAllTeacherSchoolProfiles(request), 'status': 'success', }, status=status.HTTP_202_ACCEPTED)


class TeacherProfessional(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        return Response({'profiles': getAllTeacherSchoolProfiles(request), 'status': 'success', }, status=status.HTTP_202_ACCEPTED)

    def put(self, request):
        try:
            teacher = Teacher.objects.get(user=request.user, is_deleted=False)
            teacher = TeacherSerializer(
                instance=teacher, data=request.data, partial=True)
            if teacher.is_valid():
                teacher = teacher.save()
                return Response({'status': 'success', 'profiles': getAllTeacherSchoolProfiles(request)}, status=status.HTTP_200_OK)
            else:
                return Response({'status': 'error', 'error': str(teacher.errors)}, status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:

            return Response({'status': 'error', 'error': 'Teacher not found'}, status=status.HTTP_404_NOT_FOUND)


class StudentReports(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            teacher_school_profile = TeacherSchoolProfile.objects.get(
                user=request.user, school=request.GET.get('school_id'), is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'You are not authorized to perform this action'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            student_school_profile = StudentSchoolProfile.objects.get(user=request.GET.get(
                'student_id'), school=request.GET.get('school_id'), is_deleted=False)
            reports = ReportSerializer(Report.objects.filter(student_school_profile=student_school_profile,
                                       student_school_profile__school=request.GET.get('school_id')), many=True).data
            return Response({'status': 'success', 'reports': reports}, status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'student not found'}, status=status.HTTP_400_BAD_REQUEST)


class SchoolCampusTeachers(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school = School.objects.get(id=request.GET.get('school_id'))
            campus = Campus.objects.get(
                id=request.GET.get('campus_id'), school=school)
            teachers = TeacherCampusProfile.objects.filter(
                campus=campus, is_deleted=False).exclude(user=request.user)
            serialized_teachers = TeacherCampusProfileSerializer(
                teachers, many=True).data
            return Response({'status': 'success', 'teachers': serialized_teachers}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Campus not found'}, status=status.HTTP_404_NOT_FOUND)


class TeacherSchoolCampusProfile(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school = School.objects.get(id=request.GET.get('school_id'))
            campus = Campus.objects.get(
                id=request.GET.get('campus_id'), school=school)
            teacher_campus_profile = TeacherCampusProfile.objects.get(
                campus=campus, is_deleted=False, school_profile__school=school, user=request.user)
            serialized_teacher_campus_profile = TeacherCampusProfileSerializer(
                teacher_campus_profile).data
            teacher_school_profile = TeacherSchoolProfile.objects.get(
                user=teacher_campus_profile.user, school=school, is_deleted=False)
            serialized_teacher_school_profile = TeacherSchoolProfileSerializer(
                teacher_school_profile).data
            serialized_teacher_campus_profile['school_profile'] = serialized_teacher_school_profile
            return Response({'status': 'success', 'profile': serialized_teacher_campus_profile}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Campus not found', 'profile': False}, status=status.HTTP_404_NOT_FOUND)


class TeacherClassProfileView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school_profile_id = request.GET.get('school_profile_id')
            campus_profile_id = request.GET.get('campus_profile_id')
            class_id = request.GET.get('class_id')
            teacher_campus_profile = TeacherCampusProfile.objects.get(
                id=campus_profile_id, is_deleted=False, user=request.user)
            teacher_class_profile = TeacherClassProfile.objects.get(
                school_class=class_id, campus=teacher_campus_profile.campus.id, user=teacher_campus_profile.user, is_deleted=False)
            serialized_teacher_class_profile = TeacherClassProfileSerializer(
                teacher_class_profile).data
            serialized_teacher_campus_profile = TeacherCampusProfileSerializer(
                teacher_campus_profile).data
            teacher_school_profile = TeacherSchoolProfile.objects.get(
                id=school_profile_id, user=teacher_campus_profile.user, is_deleted=False)
            serialized_teacher_school_profile = TeacherSchoolProfileSerializer(
                teacher_school_profile).data

            return Response({'status': 'success', 'profiles': {
                'class_profile': serialized_teacher_class_profile,
                'campus_profile': serialized_teacher_campus_profile,
                'school_profile': serialized_teacher_school_profile
            }}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Campus not found', 'profile': False}, status=status.HTTP_404_NOT_FOUND)


class AssignmentListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school = request.GET.get('school')
        school_class = request.GET.get('school_class')
        campus_id = request.GET.get('campus_id')
        assignments = Assignment.objects.filter(
            school=school, school_class=school_class)
        if campus_id:
            assignments = assignments.filter(campus = campus_id)
        assignments = assignments.order_by('due_date')
        serializer = AssignmentSerializer(assignments, many=True).data
        return Response({"status": "success", "data": serializer, }, status=status.HTTP_200_OK)

    def post(self, request):
        user = request.user
        serializer = AssignmentSerializer(data=request.data, partial=True)

        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response({"status": "success", "data": serializer.data, }, status=status.HTTP_200_OK)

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
                # campus=campus_id,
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
        school_class_id = request.GET.get("school_class_id")
        lesson_id = request.GET.get("lesson_id")

        if not school_class_id:
            return Response(
                {"status": "error", "error": "class_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        # Fetch the class (ensures it exists)
        school_class = SchoolClass.objects.get(id=school_class_id)

        # Base queryset: lessons belonging to this class only
        lessons_qs = school_class.lessons.all().order_by("index")

        # If a specific lesson is requested, narrow it down
        serializer = LessonSerializer(lessons_qs, many=True).data
        if lesson_id:
            lessons_qs = lessons_qs.get(id=lesson_id)
            serializer = LessonSerializer(lessons_qs).data

        return Response(
            {
                "status": "success",
                "data": serializer,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = LessonSerializer(data=request.data, partial=True)
        if serializer.is_valid():
            lesson = serializer.save(created_by=request.user)
            school_class = SchoolClass.objects.get(
                id=request.data['school_class_id'])
            school_class.lessons.add(lesson)
            return Response(
                {"status": "success", "lesson": serializer.data,
                    'profile': getTeacherSchoolProfile(request)},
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
                {"status": "success", "data": serializer.data, },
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
            return Response({'status': 'success', 'school': getSchool(request)}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Lesson not found'}, status=status.HTTP_400_BAD_REQUEST)





class ClassroomLessonListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        classroom_id = request.GET.get("classroom_id")
        lesson_id = request.GET.get("lesson_id")

        if not classroom_id:
            return Response(
                {"status": "error", "error": "class_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        # Fetch the class (ensures it exists)
        classroom = Classroom.objects.get(id=classroom_id)

        # Base queryset: lessons belonging to this class only
        lessons_qs = classroom.lessons.all().order_by("index")

        # If a specific lesson is requested, narrow it down
        serializer = LessonSerializer(lessons_qs, many=True).data
        if lesson_id:
            lessons_qs = lessons_qs.get(id=lesson_id)
            serializer = LessonSerializer(lessons_qs).data

        return Response(
            {
                "status": "success",
                "data": serializer,
            },
            status=status.HTTP_200_OK,
        )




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
        serializer = TopicSerializer(data=request.data, partial=True)
        if serializer.is_valid():
            topic = serializer.save(created_by=request.user)
            # school = school.objects.get(id=request.data['school_id'])
            # school.save()
            return Response(
                {"status": "success", "data": serializer.data,
                    'profile': getTeacherSchoolProfile(request)},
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
            serializer.save()
            return Response(
                {"status": "success", "topic": serializer.data,
                    'data': LessonSerializer(topic.lesson).data},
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
            return Response({'status': 'success', 'profile': getTeacherSchoolProfile(request)}, status=status.HTTP_200_OK)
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
            return Response(
                {"status": "success", "data": LessonSerializer(module.topic.lesson).data},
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
            campus_id = request.data.get('campus_id')
            assignment = Assignment.objects.get(pk=assignment_pk)
            if campus_id:
                teacher_class_profile = TeacherClassProfile.objects.filter(campus=campus_id,
                    user=request.user, school=assignment.school, school_class=assignment.school_class, is_deleted=False).first()
            else:
                teacher_class_profile = TeacherClassProfile.objects.filter(
                    user=request.user, school=assignment.school, school_class=assignment.school_class, is_deleted=False).first()
                # try:
                # except ObjectDoesNotExist:
                #     return Response({"status": "error", "error": "Not authorized"}, status=status.HTTP_403_FORBIDDEN)

            submission = AssignmentSubmission.objects.get(
                assignment_id=assignment_pk, pk=submission_pk)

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
        school = SchoolClass.objects.get(id=school_id)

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


class ClassTeachersView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school_id = request.GET.get('school_id')
        school_class_id = request.GET.get('school_class_id')

        # Validate required params
        if not school_id or not school_class_id:
            return Response({"error": "school_id and school_class_id are required."},
                            status=status.HTTP_400_BAD_REQUEST)

        # Check if the user is an active student in this class
        teachers = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(
            school=school_id,
            school_class=school_class_id,
            is_deleted=False
        ), many=True).data
        return Response({"status": "success", "profiles": teachers}, status=status.HTTP_200_OK)



class ClassStudentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school_id = request.GET.get('school_id')
        campus_id = request.GET.get('campus_id')
        school_class_id = request.GET.get('school_class_id')


        # Validate required params
        if not school_id or not school_class_id:
            return Response({"error": "school_id and school_class_id are required."},
                            status=status.HTTP_400_BAD_REQUEST)

        # Check if the user is an active student in this class
        students = StudentClassProfile.objects.filter(
            school=school_id,
            school_class=school_class_id,
            is_deleted=False,
            is_graduated = False
        )

        students = StudentClassProfileSerializer(students, many=True).data
        return Response({"status": "success", "profiles": students}, status=status.HTTP_200_OK)
    
class ClassStudentView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school_id = request.GET.get('school_id')
        school_class_id = request.GET.get('school_class_id')
        student_id = request.GET.get('student_id')

        # Validate required params
        if not school_id or not school_class_id or not student_id:
            return Response({"error": "school_id, student_id and school_class_id are required."},
                            status=status.HTTP_400_BAD_REQUEST)

        # Check if the user is an active student in this class
        student = StudentSchoolProfileSerializer(StudentSchoolProfile.objects.get(
            user = student_id,
            school=school_id,
            is_deleted=False
        )).data
        return Response({"status": "success", "profile": student}, status=status.HTTP_200_OK)
    

class StudentReportsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school_id = request.GET.get('school_id')
        school_class_id = request.GET.get('school_class_id')
        student_id = request.GET.get('student_id')
        # Validate required params
        if not school_id or not school_class_id or not student_id:
            return Response({"error": "school_id, student_id and school_class_id are required."},
                            status=status.HTTP_400_BAD_REQUEST)

        # Check if the user is an active student in this class
        reports = ReportSerializer(Report.objects.filter(
            user = student_id,
            school=school_id,
            school_class=school_class_id),many=True).data
        return Response({"status": "success", "reports": reports}, status=status.HTTP_200_OK)


class ClassMessagesView(APIView):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        school_id = request.GET.get('school_id')
        campus_id = request.GET.get('campus_id')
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
        )

        # Check if user is a teacher in this class
        active_teacher = TeacherClassProfile.objects.filter(
            user=user,
            school_id=school_id,
            school_class_id=school_class_id,
            is_deleted=False
        )
        if campus_id:
            active_teacher = active_teacher.filter(campus=campus_id).exists()
            active_student = active_student.filter(campus=campus_id).exists()
        else:
            active_teacher = active_teacher.exists()
            active_student = active_student.exists() 

        # Deny access if not a member
        if not (active_student or active_teacher):
            return Response({"error": "You are not a member of this class."},
                            status=status.HTTP_403_FORBIDDEN)

        # Fetch messages NOW that authorization is confirmed
        messages = Messages.objects.filter(
            school_id=school_id,
            school_class_id=school_class_id, is_deleted=False
        ).select_related("sender")  # optimization
        if campus_id:
            messages = messages.filter(campus=campus_id)
        data = MessageSerializer(messages, many=True).data

        return Response({"status": "success", "messages": data}, status=status.HTTP_200_OK)

    def post(self, request):
        message = MessageSerializer(data=request.data)
        if message.is_valid():
            message = message.save(sender=request.user)
            messages = Messages.objects.filter(
                school=message.school, school_class=message.school_class)
            messages = MessageSerializer(messages, many=True).data
            return Response({'status': 'success', 'messages': messages}, status=status.HTTP_200_OK)
        else:
            return Response({'status': 'error', 'error': 'Invalid data'}, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------
# Scores CRUD (your original "Scores" class merged & cleaned)
# ---------------------------------------------------------

class UpdateScorePublishStatusView(APIView):
    permission_classes = ([IsAuthenticated])

    def put(self, request):
        academic_cycle_id = request.data['academic_cycle_id']
        school_class = request.data['school_class']
        subject_id = request.data['subject_id']
        school_id = request.data['school_id']
        publish_status = request.data['publish_status']
        qs = Score.objects.filter(school_class=school_class,school=school_id, academic_cycle=academic_cycle_id, subject=subject_id).filter(~Q(user=None))
        qs.update(is_published = True if publish_status == 'publish' else False)

        serialized = ScoreSerializer(qs, many=True).data
        return Response({'scores': serialized, 'status': 'success'})


class ScoresView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        academic_cycle_id = request.GET.get('academic_cycle_id')
        school_id = request.GET.get('school_id')
        school_class = request.GET.get('school_class')
        subject_id = request.GET.get('subject_id')
        campus_id = request.GET.get('campus_id')
        qs = Score.objects.filter(school_class=school_class, school=school_id).filter(~Q(user=None))
        if campus_id:
            qs= qs.filter(campus = campus_id)

        if academic_cycle_id:
            qs = qs.filter(academic_cycle=academic_cycle_id)
        if subject_id:
            qs = qs.filter(subject=subject_id)

        serialized = ScoreSerializer(qs, many=True).data
        return Response({'scores': serialized, 'status': 'success'})

    def post(self, request):
        # validate student_school_profile exists for school & campus
        try:
            ssp = StudentClassProfile.objects.get(
                user=request.data['user'],
                school=request.data['school_id'],
                is_deleted=False
            )
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Student class Profile not found'}, status=status.HTTP_404_NOT_FOUND)

        # attach correct PK in payload expected by serializer
        serializer = ScoreSerializer(data=request.data)
        if serializer.is_valid():
            try:
                score = serializer.save()
            except Exception as e:
                err_text = "Student's Score already added!" if 'unique' in str(
                    e).lower() else str(e)
                return Response({'status': 'error', 'error': err_text}, status=status.HTTP_400_BAD_REQUEST)

            # ensure report links the score
            report, _ = Report.objects.get_or_create(user = ssp.user,
                school=ssp.school, academic_cycle=score.academic_cycle, school_class=score.school_class)
            if score not in report.scores.all():
                report.scores.add(score)

            scores = ScoreSerializer(Score.objects.filter(school_class=score.school_class,campus=score.campus, academic_cycle=score.academic_cycle,
                                     subject=score.subject).filter(~Q(user=None)), many=True).data
            return Response({'status': 'success', 'scores': scores}, status=status.HTTP_200_OK)
        err_text = "Student's Score already added!" if 'unique' in str(
            serializer.errors).lower() else str(serializer.errors)
        return Response({'status': 'error', 'error':  err_text}, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        try:
            score = Score.objects.get(id=request.data['id'])
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Score not found'}, status=status.HTTP_404_NOT_FOUND)

        serializer = ScoreSerializer(
            instance=score, data=request.data, partial=True)
        if serializer.is_valid():
            try:
                score = serializer.save()
            except Exception as e:
                err_text = "Student's Score already added!" if 'unique' in str(
                    e).lower() else str(e)
                return Response({'status': 'error', 'error': err_text})
            scores = ScoreSerializer(Score.objects.filter(school_class=score.school_class,campus=score.campus, academic_cycle=score.academic_cycle,
                                     subject=score.subject).filter(~Q(user=None)), many=True).data
            return Response({'status': 'success', 'scores': scores})
        return Response({'status': 'error', 'error': serializer.errors})

    def delete(self, request):
        try:
            score = Score.objects.get(id=request.data['id'])
            school_class = score.school_class
            academic_cycle = score.academic_cycle
            score.delete()
            scores = ScoreSerializer(Score.objects.filter(school_class=school_class, academic_cycle=academic_cycle,
                                     subject=score.subject).filter(~Q(user=None)), many=True).data
            return Response({'status': 'success', 'scores': scores})
        except ObjectDoesNotExist:
            return Response({'status': 'error', 'error': 'Score does not exist'})


# class StudentReportsView(APIView):
#     permission_classes = ([IsAuthenticated])

#     def get(self, request):
#         # teacher view of student's reports

#         try:
#             ssp = StudentSchoolProfile.objects.get(
#                 user=request.GET.get('user'), is_deleted=False)
#             reports = ReportSerializer(Report.objects.filter(
#                 student_school_profile=ssp.id, student_school_profile__school=request.GET.get('school_id')), many=True).data
#             return Response({'status': 'success', 'reports': reports}, status=status.HTTP_200_OK)
#         except ObjectDoesNotExist:
#             return Response({'status': 'error', 'error': 'student not found'}, status=status.HTTP_400_BAD_REQUEST)



class StudentPromotionView(APIView):
    """
    Promote or demote students using SchoolClass.index ordering
    without assuming sequential indexes.
    """

    def post(self, request):
        school_id = request.data.get("school_id")
        action = request.data.get("action")  # promote | demote
        student_id = request.data.get("student_id")
        student_ids = request.data.get("student_ids", [])
        if not school_id or action not in ("promote", "demote"):
            return Response(
                {"error": "school_id and valid action are required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not student_id and not student_ids:
            return Response(
                {"error": "student_id or student_ids is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if student_id:
            student_ids = [student_id]

        try:
            school = School.objects.get(id=school_id)
        except School.DoesNotExist:
            return Response(
                {"error": "Invalid school_id"},
                status=status.HTTP_404_NOT_FOUND,
            )

        updated = []
        skipped = []

        with transaction.atomic():
            for user_id in student_ids:
                try:
                    profile = (
                        StudentClassProfile.objects
                        .select_related("school_class")
                        .get(
                            user_id=user_id,
                            school=school,
                            is_current=True,
                            is_deleted=False,
                        )
                    )
                except StudentClassProfile.DoesNotExist:
                    skipped.append(
                        {"user_id": user_id, "reason": "No active class profile"}
                    )
                    continue

                current_class = profile.school_class
                current_index = current_class.index

                # -------- Find target class safely --------
                if action == "promote":
                    target_class = (
                        SchoolClass.objects.filter(
                            school=school,
                            index__gt=current_index,
                        )
                        .order_by("index")
                        .first()
                    )
                else:  # demote
                    target_class = (
                        SchoolClass.objects.filter(
                            school=school,
                            index__lt=current_index,
                        )
                        .order_by("-index")
                        .first()
                    )

                # -------- Graduation --------
                if action == "promote" and not target_class:
                    profile.is_graduated = True
                    profile.is_current = False
                    profile.awaiting_acceptance = False
                    profile.save(
                        update_fields=[
                            "is_graduated",
                            "is_current",
                            "awaiting_acceptance",
                        ]
                    )

                    updated.append(
                        {
                            "user_id": user_id,
                            "from": current_class.name,
                            "to": None,
                            "action": "graduated",
                        }
                    )
                    continue

                # -------- Invalid demotion --------
                if action == "demote" and not target_class:
                    skipped.append(
                        {
                            "user_id": user_id,
                            "reason": "No lower class available",
                        }
                    )
                    continue

                # -------- Apply move --------
                profile.school_class = target_class
                profile.is_graduated = False
                profile.is_current = True
                profile.awaiting_acceptance = True
                profile.save(
                    update_fields=[
                        "school_class",
                        "is_graduated",
                        "is_current",
                        "awaiting_acceptance",
                    ]
                )

                updated.append(
                    {
                        "user_id": user_id,
                        "from": current_class.name,
                        "to": target_class.name,
                        "action": action,
                        "awaiting_acceptance": True,
                    }
                )

        return Response(
            {
                "status": "success",
                "updated_count": len(updated),
                "updated": updated,
                "skipped": skipped,
            },
            status=status.HTTP_200_OK,
        )



class StudentAcceptanceView(APIView):
    """
    Promote or demote students using SchoolClass.index ordering
    without assuming sequential indexes.
    """

    def post(self, request):
        school_id = request.data.get("school_id")
        action = request.data.get("action")  # promote | demote
        student_id = request.data.get("student_id")
        student_ids = request.data.get("student_ids", [])
        if not school_id or action not in ("accept", "reject"):
            return Response(
                {"error": "school_id and valid action are required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not student_id and not student_ids:
            return Response(
                {"error": "student_id or student_ids is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if student_id:
            student_ids = [student_id]

        try:
            school = School.objects.get(id=school_id)
        except School.DoesNotExist:
            return Response(
                {"error": "Invalid school_id"},
                status=status.HTTP_404_NOT_FOUND,
            )

        with transaction.atomic():
            for user_id in student_ids:
                try:
                    profile = (
                        StudentClassProfile.objects
                        .select_related("school_class")
                        .get(
                            user_id=user_id,
                            awaiting_acceptance = True,
                            school=school,
                            is_current=True,
                            is_deleted=False,
                        )
                    )
                except StudentClassProfile.DoesNotExist:
                    pass
     
                profile.awaiting_acceptance = False
                profile.save(
                    update_fields=[
                        "awaiting_acceptance",
                    ]
                )   
        students = StudentClassProfileSerializer(StudentClassProfile.objects.filter(
            school=school_id,
            user = student_ids,
            is_deleted=False,
            is_graduated = False
        ), many=True).data              
        return Response(
            {
                "status": "success",
                'profiles': students
            },
            status=status.HTTP_200_OK,
        )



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
    

    

class ClassAttendancesView(APIView):
    permission_classes = [IsAuthenticated]
    PAGE_SIZE = 20

    def get(self, request):
        school_id = request.GET.get("school_id")
        school_class_id = request.GET.get("school_class_id")
        campus_id = request.GET.get("campus_id")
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
            school=school, school_class = school_class_id
        ).select_related(
            "user", "campus"
        ).order_by("-clock_in_date_time")

        # ✅ Date filtering (optional)
        if start_date:
            queryset = queryset.filter(
                clock_in_date_time__date__gte=parse_date(start_date)
            )

        if campus_id:
            queryset = queryset.filter(campus=campus_id)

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


class TeacherServiceView(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]
    def get(self,request):
        try:
            service_status = request.GET.get("status")
            services=Contract.objects.filter(teacher=request.user)
            if service_status != 'all':
                services=services.filter(status=service_status)
            services=services.order_by('-date_time_created')

            return Response({
                'data':ContractSerializer(services,many=True).data,
                'status':'success',

            },status=status.HTTP_200_OK)
                

        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)
       

    def post(self,request):
        try:
            teacher_id=request.data.get('teacher')
            
            duration=request.data.get('duration')
            hourly_rate=request.data.get('hourly_rate')
            amount=request.data.get('amount')
            # students = [t.strip() for t in str(request.data.get('students')).split(',') if t.strip()]
            students=request.data.get('students')

            try:
                teacher=User.objects.get(id=teacher_id)
            except ObjectDoesNotExist:
                return Response({
                    'data':[],
                    'status':'error',
                    'message':'teacher not found'
                },status=status.HTTP_404_NOT_FOUND)
            services=[]
            for student_id in students:
                service,created=Contract.objects.get_or_create(
                    teacher=teacher,
                    parent=request.user,
                    child=User.objects.get(id=student_id),
                    proposed_rate=hourly_rate,
                    amount=amount
                )
                if created:
                    
                    service.duration=duration
                    
                    service.save()

                services.append(service)

            return Response({
                'data':ContractSerializer(services,many=True).data,
                'status':'success',

            },status=status.HTTP_200_OK)
        
        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)





class TeacherServiceRequestStatus(APIView):
    permission_classes = [IsAuthenticated]
    # authentication_classes=[JWTAuthentication]
    def put(self,request,id):
        try:
            service_status=request.data.get('service_status')
            # print(service_status)
            try:
                contract=Contract.objects.get(id=id)
            except ObjectDoesNotExist:
                return Response({
                    'data':[],
                    'status':'error',
                    'message':'service not found'
                },status=status.HTTP_404_NOT_FOUND)
            
            if service_status == 'accepted':
                payment=Payment.objects.create(
                    amount=contract.proposed_rate,
                    user=contract.parent
                )
                invoice=Invoice.objects.create(
                    payment=payment,user=contract.parent,
                    amount=(contract.amount)
                )
                contract.requested_start_date=timezone.now()
                contract.requested_end_date=timezone.now() + timedelta(hours=contract.duration)
                contract.invoice=invoice
                send_invoice_email(invoice=invoice,template_path="aps/contract_invoice_created.html")

            contract.status=service_status
            contract.save()

            return Response({
                'data':ContractSerializer(contract).data,
                'status':'success',

            },status=status.HTTP_200_OK)
        
        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)

        
class TutorsView(APIView):
    permission_classes=[AllowAny]
    def get(self,request):
        try:
            tutors=ProfessionalProfile.objects.filter(is_visible=True)
            return Response({
                'data':ProfessionalProfileSerializer(tutors,many=True).data,
                'status':'success',
            },status=status.HTTP_200_OK)

        except ObjectDoesNotExist:
            return Response({
                'data':[],
                'status':'success',
            },status=status.HTTP_204_NO_CONTENT)

        
        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)


class TutorDetailView(APIView):
    def get(self,request,id):
        try:
            tutor=ProfessionalProfile.objects.get(id=id)

            serializer=ProfessionalProfileSerializer(tutor).data
            try:
                serializer['children']=ParentChildSerializer(ParentChild.objects.filter(parent=request.user),
                                                          many=True).data
            except ParentChild.DoesNotExist:
                serializer['children']=[]
            return Response({
                'data':serializer,
                'status':'success',
            },status=status.HTTP_200_OK)

        except ObjectDoesNotExist:
            return Response({
                'data':[],
                'status':'success',
            },status=status.HTTP_204_NO_CONTENT)

        
        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)




class TutorPaymentRequest(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request,id):
        try:
            try:
                contract=Contract.objects.get(id=id,teacher=request.user) #take note to check if contract is accepted,completed or cancelled on the client 
                return Response({
                    'data':ContractSerializer(contract,many=False).data,
                    'status':'success',
                    'service_fee':settings.SERVICE_CHARGE
                },status=status.HTTP_200_OK)

            except ObjectDoesNotExist:
                return Response({
                    'data':[],
                    'status':'success',
                },status=status.HTTP_204_NO_CONTENT)
            
        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)
         
    def post(self,request,id):
        try:
            duration=request.data.get('duration')
            amount_to_receive=request.data.get('receive')
            amount_to_requested=request.data.get('requested')
            contract=Contract.objects.get(id=id,teacher=request.user)
            now=timezone.now()
            start_date = contract.requested_start_date
            # If start_date is naive, make it aware
            if timezone.is_naive(start_date):
                start_date = timezone.make_aware(
                    start_date,
                    timezone.get_current_timezone()
                )
            # print(now)
            # print(start_date)
            # print((now- start_date).total_seconds()/3600)

            if contract.invoice.payment.is_paid == True:
                if contract.status in ['accepted','completed']:
                    # if (((now - start_date).total_seconds() / 3600) >= int(duration)):
                        if (amount_to_requested) <= contract.amount:
                            invoice=TeacherInvoice.objects.create(
                                user=request.user,
                                contract=contract,
                                duration=duration,
                                amount_received=amount_to_receive,
                                amount_requested=amount_to_requested
                            )
                            teacher_payment_invoice(invoice)

                            return Response({
                                'data':TeacherInvoiceSerializer(invoice).data,
                                'status':'success',

                            },status=status.HTTP_200_OK)
                        else:
                            return Response({
                                'data':[],
                                'status':'error',
                                'message':f'Balance is insufficient'
                            },status=status.HTTP_406_NOT_ACCEPTABLE)
                    # else:
                    #         return Response({
                    #             'data':[],
                    #             'status':'error',
                    #             'message':f'Must be  within completed duration limit'
                    #         },status=status.HTTP_406_NOT_ACCEPTABLE)

                        
                else:
                    return Response({
                    'data':[],
                    'status':'error',
                    'message':f'can\'t request payment from a non-accepted contract'
                },status=status.HTTP_406_NOT_ACCEPTABLE)

            else:
                return Response({
                    'data':[],
                    'status':'error',
                    'message':f'No Payment deposit made for this contract by parent, contact support for help'
                },status=status.HTTP_406_NOT_ACCEPTABLE)



        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)


class ApproveTutorPaymentRequest(APIView):
    permission_classes=[IsAuthenticated]
    def post(self,request,id):
        try:
            invoice=TeacherInvoice.objects.get(id=id,contract__parent=request.user)
            invoice.status='approved'
            wallet,_=Wallets.objects.get_or_create(
                user=invoice.contract.teacher
            )
            invoice.contract.amount-=invoice.amount_requested

            wallet.balance+=invoice.amount_received
            invoice.contract.save()
            wallet.save()
            invoice.save()

            Transaction.objects.create(user=invoice.contract.teacher,transaction_type='deposit',
                                        status="completed", amount=invoice.amount_requested,
                                        description=f"""Tuition Fee Payment from
                                          {invoice.contract.parent.first_name} {invoice.contract.parent.last_name} 
                                            for child/ward {invoice.contract.child.first_name}
                                        """
                                    )
            

            return Response({
                    'data':TeacherInvoiceSerializer(invoice).data,
                    'status':'success',

                },status=status.HTTP_200_OK)
        
        except ObjectDoesNotExist:
            return Response({
                'data':[],
                'status':'error',
                'message':f'No Data'
            },status=status.HTTP_404_NOT_FOUND)
        


        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)
        



class RejectTutorPaymentRequest(APIView):
    permission_classes=[IsAuthenticated]
    def post(self,request,id):
        try:
            invoice=TeacherInvoice.objects.get(id=id,contract__parent=request.user)
            invoice.status='cancelled'
            invoice.save()

            return Response({
                    'data':TeacherInvoiceSerializer(invoice).data,
                    'status':'success',

                },status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({
                'data':[],
                'status':'error',
                'message':f'No Data'
            },status=status.HTTP_404_NOT_FOUND)
        

        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)



class TeacherInvoiceView(APIView):
    def get(self,request,id):
        try:
            invoice=TeacherInvoice.objects.get(id=id,contract__parent=request.user)

            return Response({
                    'data':TeacherInvoiceSerializer(invoice).data,
                    'status':'success',

                },status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({
                'data':[],
                'status':'error',
                'message':f'not found'
            },status=status.HTTP_400_BAD_REQUEST)


class EarningsView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request):
        try:
            currency=request.data.get('currency')
            banks=get_banks()

            return Response({
                    'data':banks,
                    'status':'success',

                },status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({
                'data':[],
                'status':'error',
                'message':f'No Data'
            },status=status.HTTP_404_NOT_FOUND)
        

        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)

    def post(self,request):
        try:
            hourly_rate=request.data.get('hourly_rate')

            profile=ProfessionalProfile.objects.get(user=request.user)
            profile.hourly_rate=hourly_rate
            profile.save()

            return Response({
                    'data':ProfessionalProfileSerializer(profile).data,
                    'status':'success',

                },status=status.HTTP_200_OK)


        except ObjectDoesNotExist:
            return Response({
                'data':[],
                'status':'error',
                'message':f'No Data'
            },status=status.HTTP_404_NOT_FOUND)
        

        except Exception as e:
            return Response({
                'data':[],
                'status':'error',
                'message':f'error occured at {e}'
            },status=status.HTTP_400_BAD_REQUEST)


        

