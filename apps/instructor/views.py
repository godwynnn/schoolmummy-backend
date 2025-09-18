
import io
import threading
from django.shortcuts import render, redirect
from django.http import FileResponse, JsonResponse
from django.urls import reverse
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Q
from django.template.loader import render_to_string
from django.shortcuts import get_object_or_404
from django.contrib import messages
from django.views.generic.base import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from apps.academy.models import ProfessionalProfile, School
from apps.academy.serializers import SchoolSerializer
from apps.account.email_sender import EmailSender
from apps.account.threads import EmailThread
from rest_framework.response import Response
from apps.administrator.models import Administrator, TeacherInvite
from apps.authentication.serializers import UserSerializer
from apps.instructor.models import JoinRequest, Teacher, TeacherCampusProfile, TeacherClassProfile, TeacherSchoolProfile
from apps.instructor.serializer import CampusSerializer, JoinRequestSerializer, ProfessionalProfileSerializer, ReportSerializer, ScoreSerializer, StudentSchoolProfileSerializer, TeacherCampusProfileSerializer, TeacherClassProfileSerializer, TeacherInviteSerializer, TeacherSchoolProfileSerializer, TeacherSerializer
from apps.student.models import *
from apps.student.serializers import StudentSerializer
from apps.utils.email_sender import resend_sendmail
from sms import settings
from apps.authentication.models import User
from django.db.utils import IntegrityError
from rest_framework.views import APIView, status
import openpyxl
from rest_framework.permissions import IsAuthenticated,AllowAny
import pandas as pd
from django.conf import settings


class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'


def get_instructor(request):
    instructor = Teacher.objects.get(user=request.user)
    return instructor

class InstructorCheck():
    
    def __init__(self) -> None:
        pass

    def dispatch(self,request, *args, **kwargs):
        try:
            self.instructor = Teacher.objects.get(user=request.user)
            return super().dispatch(request, *args, **kwargs)        
        except ObjectDoesNotExist:
            messages.error(request,"You do not have teacher profile which is required to access the page you requested")
            return PermissionDenied().dispatch(request)    

def get_go_to(request):
    return request.META['QUERY_STRING']


def contextObj(request):

    data = {}
    data['session'] = Sessions.objects.get(is_current=True) 
    return data


def getAllTeacherSchoolProfiles(request):
    teacher_profiles = TeacherSchoolProfile.objects.filter(user=request.user,is_deleted=False)
    teacher_campuses = TeacherCampusProfile.objects.filter(user=request.user,is_deleted=False)
    class_profiles = TeacherClassProfile.objects.filter(user = request.user,is_deleted = False)
    campuses = []
    for campus in teacher_campuses:
        campuses.append(campus.campus)
    serialized_profiles = {}
    serialized_profiles['professional'] = {}
    try:
        serialized_profiles['professional']['profile'] = ProfessionalProfileSerializer(ProfessionalProfile.objects.get(user=request.user,is_deleted=False)).data
    except ObjectDoesNotExist:
        serialized_profiles['professional']['profile'] = False
    try:
        serialized_profiles['professional']['jobs'] = ProfessionalProfileSerializer(ProfessionalProfile.objects.get(user=request.user,is_deleted=False)).data
    except ObjectDoesNotExist:
        serialized_profiles['professional']['jobs'] = False
    serialized_profiles['school_profiles'] = TeacherSchoolProfileSerializer(teacher_profiles,many=True).data
    serialized_profiles['campus_profiles'] = TeacherCampusProfileSerializer(teacher_campuses,many=True).data
    serialized_profiles['class_profiles'] = TeacherClassProfileSerializer(class_profiles, many=True).data
    serialized_profiles['reports'] = ReportSerializer(Report.objects.filter(student_school_profile__campus__in=campuses, student_school_profile__is_deleted = False),many=True).data
    serialized_profiles['invitations'] = TeacherInviteSerializer(TeacherInvite.objects.filter(email=request.user.email).order_by('-date_time_added'),many=True).data
    return serialized_profiles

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
            messages.error(request, message="Existing application already exist. Kindly wait for our response")
            instructor_onboarding_notification_template = 'emails/instructor_onboarding_notification.html'
            context = {}
            context['user'] = user        
            context['instructor'] = instructor        
            message = render_to_string(instructor_onboarding_notification_template,context)
            subject= f"{course.name} instructor"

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
        message = render_to_string(instructor_onboarding_notification_template,context)
        subject= f"{course.name} instructor"

        EmailThread(EmailSender(['info.algoridm@gmail.com'],
                    settings.EMAIL_CREDENTIALS['academy'], message, message, subject)).start()
        return redirect('academy_dashboard')


class InstructorClassrooms(InstructorCheck, TemplateView):

    def get(self, request):
        html = 'instructor/classrooms.html'
        context = contextObj(request)
        classrooms  = ClassRooms.objects.filter(~Q(status='completed'),instructor=request.user)
        context['title'] = 'Classrooms | Algoridm Academy'
        context['classrooms'] = classrooms
        return render(request, html, context)
    

class Classes(InstructorCheck, TemplateView):

    def get(self, request):
        html = 'instructor/classes.html'
        context = contextObj(request)
        classes = Class.objects.filter(section = get_instructor(request).section)
        context['title'] = 'Classes | Algoridm Academy'
        context['classes'] = classes
        return render(request, html, context)
    

class ClassView(InstructorCheck, TemplateView):

    def get(self, request,class_id):
        html = 'instructor/class.html'
        context = contextObj(request)
        try:
            current_class = Class.objects.get(id = class_id)
            students = Student.objects.filter(current_class=current_class)
            context['students'] = students

        except ObjectDoesNotExist:
            current_class = ''
        context['title'] = 'Classes | Algoridm Academy'
        context['class'] = current_class
        return render(request, html, context)


class ClassStudentsView(InstructorCheck, TemplateView):

    def get(self, request,class_id):
        html = 'instructor/students.html'
        context = contextObj(request)
        
        try:
            current_class = Class.objects.get(id = class_id)
            students = Student.objects.filter(current_class=current_class,campus = self.instructor.campus)
            context['students'] = students
            context['title'] = f'Students {current_class.name} | Algoridm Academy'
        except ObjectDoesNotExist:
            current_class = ''
            context['title'] = f'Students | Algoridm Academy'

        context['class'] = current_class
        return render(request, html, context)


class ClassSubjectScoreView(InstructorCheck, TemplateView):

    def get(self, request,class_id,subject_id):
        template = 'instructor/score_contents.html'
        context = contextObj(request)
        term = Term.objects.get(is_current = True)
        current_class = Class.objects.get(id = class_id)
        try:
            subject = Subject.objects.get(teacher=request.user,id = subject_id)
            context['subject'] = subject
            scores = Score.objects.filter(subject = subject,term=term,student_class = current_class)
            context['scores'] = scores
        except ObjectDoesNotExist:
            current_class = ''
        context['term'] = term
        context['class'] = current_class
        scores_html  = render_to_string(template,context,request)
        return JsonResponse({'status':'success','message':"Score added successfully <i class='fa fa-check-circle'></i>",'html':scores_html})
        
    


class ClassScoreView(InstructorCheck, TemplateView):

    def get(self, request,class_id):
        html = 'instructor/scores.html'
        context = contextObj(request)
        term = Term.objects.get(is_current = True)
        try:
            current_class = Class.objects.get(id = class_id)

        except ObjectDoesNotExist:
            current_class = ''
            context['title'] = f'Students | Algoridm Academy'
            messages.error(request,"Class not found")
            return render(request, html, context)
        teacher_subjects = Subject.objects.filter(teacher=request.user,)
        default_subject = teacher_subjects.first()
        context['subject'] =  default_subject
        context['subjects'] = teacher_subjects
        scores = Score.objects.filter(subject = default_subject,term=term,student_class = current_class)
        context['scores'] = scores
        context['title'] = f' {current_class.name} Scores - {current_class.name} | Algoridm Academy'        
        context['term'] = term
        context['class'] = current_class
        return render(request, html, context)
    

class ClassScoreContentsView(InstructorCheck, TemplateView):

    def get(self, request,class_id):
        template = 'instructor/score_contents.html'
        context = contextObj(request)
        term = Term.objects.get(is_current = True)
        subject_id = request.GET.get('subject_id')
        try:
            current_class = Class.objects.get(id = class_id)

        except ObjectDoesNotExist:
            current_class = ''
            context['title'] = f'Students | Algoridm Academy'
            messages.error(request,"Class not found")
            return render(request, html, context)        
        teacher_subjects = Subject.objects.filter(teacher=request.user,)
        context['subjects'] = teacher_subjects
        if subject_id:
            try:
                subject = teacher_subjects.get(id=subject_id)
            except ObjectDoesNotExist:
                subject = ''
        else:
            subject = teacher_subjects.first()
        context['subject'] =  subject
        scores = Score.objects.filter(subject = subject,term=term,student_class = current_class)
        context['scores'] = scores
        context['term'] = term
        context['class'] = current_class
        html  = render_to_string(template,context,request)
        return JsonResponse({'html':html})
    


class Dashboard(APIView):

    permission_classes = ([IsAuthenticated])

    def get(self, request):
        invitations =  TeacherInviteSerializer(TeacherInvite.objects.filter(email= request.user.email).order_by('-date_time_added'),many=True).data
        school_profiles = TeacherSchoolProfile.objects.filter(user= request.user,is_deleted=False)
        serialized_school_profiles = TeacherSchoolProfileSerializer(school_profiles,many=True).data
        school_ids = []
        for profile in school_profiles:
            school_ids.append(profile.school)
        students = StudentSerializer(Student.objects.filter(campus__school__in= school_ids,is_deleted=False),many=True).data
        dashboard = {}
        dashboard['teacher_invitations'] = invitations
        dashboard['students'] = students
        dashboard['schools'] = serialized_school_profiles
        return Response( {'dashboard':dashboard, 'status':'success',},status=status.HTTP_202_ACCEPTED)
    


class Scores(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self,request):  
        term_id = request.GET.get('term_id')
        subject_id = request.GET.get('subject_id')
        class_id = request.GET.get('class_id')
        scores = ScoreSerializer(Score.objects.filter(term=term_id,student_class=class_id, student_school_profile__is_deleted = False),many=True).data
        return Response({'scores':scores,'status':'success'})
    
    def post(self,request):
        try:
            student_school_profile = StudentSchoolProfile.objects.get(id= request.data['student_school_profile_id'], campus=request.data['campus_id'], school=request.data['school_id'], is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Student School Profile not found'}, status=status.HTTP_404_NOT_FOUND)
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
                return Response({'status':'error','error':str(error)}, status=status.HTTP_400_BAD_REQUEST)
            report = Report.objects.get_or_create(student_school_profile=student_school_profile,term=score.term,student_class=score.student_class)[0]
            if score not in report.scores.all():
                report.scores.add(score)
            scores = ScoreSerializer(Score.objects.filter(student_class = score.student_class,term=score.term, student_school_profile__is_deleted = False),many=True).data
            return Response({'status':'success','scores':scores},status=status.HTTP_200_OK)
        else:
            print(score.errors)
            return Response({'status':'error','error':str(score.errors)}, status=status.HTTP_400_BAD_REQUEST)

    def put(self,request):
        score = Score.objects.get(id=request.data['id'])
        score = ScoreSerializer(instance = score, data=request.data)
        if score.is_valid():
            try:
                score = score.save()
            except Exception as e:
                if 'unique' in str(e).lower():
                    error = "Student's Score already added!"
                else:
                    error = str(e)
                return Response({'status':'error','error':error})
            scores = ScoreSerializer(Score.objects.filter(student_class = score.student_class,term=score.term, student_school_profile__is_deleted = False),many=True).data
            return Response({'status':'success','scores':scores})
        else:
            return Response({'status':'error','error':score.errors})
        
    def delete(self,request):
        try:
            score = Score.objects.get(id=request.data['id'])
            score.delete()
            scores = ScoreSerializer(Score.objects.filter(student_class = score.student_class,term=score.term, student_school_profile__is_deleted = False),many=True).data
            return Response({'status':'success','scores':scores})
        except ObjectDoesNotExist:
        
         return Response({'status':'error','error':'Score does not exist'})
       

        
    
class EditScore(InstructorCheck, APIView):

    def get(self,request,score_id):
        template = 'instructor/edit_score.html'
        context = contextObj(request)
        try:
            score = Score.objects.get(id = score_id)
        except ObjectDoesNotExist:
            return JsonResponse({'form':"<p class='text-danger'>Score record not found>/p>"})
        subjects = Subject.objects.filter(teacher = request.user)
        context['subjects'] = subjects
        context['score'] = score
        form  = render_to_string(template,context,request)
        return JsonResponse({'form':form})
    
    def post(self,request,score_id):
        context = contextObj(request)
        score_instance = ScoreSerializer(instance = Score.objects.get(id=score_id), data = request.POST)
    
        if score_instance.is_valid():
            try:
                score_instance.save()
            except IntegrityError as e:
                return JsonResponse({'status':'danger','message':"Score record already exist for this student"})
        else:
            return JsonResponse({'status':'danger','message':score_instance.errors})
        template = 'instructor/score_item.html'
        context['score'] = score_instance.instance
        score_html  = render_to_string(template,context,request)
        return JsonResponse({'status':'success','message':"Score edited successfully <i class='fa fa-check-circle'></i>",'html':score_html})
        
    def delete(self,request,score_id):
        try:
            score = Score.objects.get(id=score_id)
            score.delete()
            return JsonResponse({'status':'success','message':"Score deleted <i class='fa fa-check-circle'></i>"})
        except ObjectDoesNotExist:
            return JsonResponse({'status':'danger','message':'Score record not found'})        
       

class DownloadScoresTemplate( APIView):
    def get(self,request,subject_id,class_id):
        context = contextObj(request)
        campus = get_instructor(request).campus
        try:
            current_class = Class.objects.get(id = class_id)
        except ObjectDoesNotExist:
            return redirect('instructor_dashboard')
        students = Student.objects.filter(current_class=current_class)      
        subject = Subject.objects.get(teacher = request.user,id=subject_id)
        # Create a new Excel workbook
        workbook = openpyxl.Workbook()
        # Select the default sheet (usually named 'Sheet')
        sheet = workbook.active
        # Add data to the Excel sheet
        data = [
            ["ID","FIRST NAME", "LAST NAME", "CA","TEST","EXAM",'TOTAL'],
        ]
        column_counter = 2
        for student in students:
            data.append([student.sidn, student.user.first_name,student.user.last_name,'','','',f'=SUM(D{column_counter}+E{column_counter}+F{column_counter})'])
            column_counter +=1
        for row in data:
            sheet.append(row)
        # Save the workbook to a file
        workbook_name = "my_excel_file.xlsx"
        workbook.save(workbook_name)
        file =  open(workbook_name,'rb')
            # buffer = io.BytesIO(score_template)
        filename = f'{subject.name}-template'.replace(' ','')
        filename = f'{filename}.xlsx'
            # file_bytes =
            # with open(filename,'wb') as pdf_file:
            #     pdf_file.write(buffer.getbuffer())
        return FileResponse(file, as_attachment=True, filename=filename)


class UploadScores( APIView):
    def get(self,request,class_id,subject_id):
        template = 'instructor/upload_score_template.html'
        context = contextObj(request)
        try:
            current_class = Class.objects.get(id = class_id)
        except ObjectDoesNotExist:
            return JsonResponse({'form':"<p class='text-danger'>Class not found>/p>"})
        students = Student.objects.filter(current_class=current_class)
        context['students'] = students    
        context['class'] = current_class        
        subject = Subject.objects.get(teacher = request.user,id=subject_id)
        context['subject'] = subject
        context['term'] = Term.objects.get(is_current = True)
        form  = render_to_string(template,context,request)
        return JsonResponse({'form':form})


    def post(self,request,class_id,subject_id):
        context = contextObj(request)
        score_template = request.FILES.getlist('[]')[0]
        wb = openpyxl.load_workbook(score_template).active
        wb_data = list(wb.rows)[1:]
        subject = Subject.objects.get(id=subject_id)
        student_class =  Class.objects.get(id=class_id)
        term = Term.objects.get(is_current = True)
        context['term'] = term

        for row in wb_data:
            
            try:
                student = Student.objects.get(sidn = row[0].value)
                try:
                    score = Score.objects.get(student_class = student_class,term=term, subject= subject,student=student )
                    score.delete()
                    Score.objects.create(student_class = student_class,term=term, subject= subject, student=student,ca = row[3].value,
                                        test=row[4].value,exam=row[5].value)
                except ObjectDoesNotExist:
                    Score.objects.create(student_class = student_class,term=term, subject= subject, student=student,ca = row[3].value,
                                        test=row[4].value,exam=row[5].value)
            except ObjectDoesNotExist:
                pass
        term = Term.objects.get(is_current = True)
        scores = Score.objects.filter(student_class = class_id,subject = subject_id,term = term )
        context['scores'] = scores
        context['subject'] = subject
        context['class'] = student_class

        template = 'instructor/score_items.html'
        scores_html  = render_to_string(template,context,request)
        return JsonResponse({'status':'success','message':"Scores added successfully <i class='fa fa-check-circle'></i>",'html':scores_html})



class JoinRequestView(APIView):

    queryset = User.objects.all()
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        join_request = JoinRequestSerializer(id=request.data['id'],many=False).data
        return Response( {'request':join_request, 'status':'success',},status=status.HTTP_202_ACCEPTED)


    def post(self,request):
        try:
            JoinRequest.objects.get(school=request.data['school'],user=request.user,is_accepted=False,is_rejected=False,is_deleted = False)
            return Response( {'status':'error','error':'You already have a pending request'},status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            try:
                JoinRequest.objects.get(school=request.data['school'],user=request.user,is_accepted=True,is_deleted = False)
                return Response( {'status':'error','error':'Your request has been approved for this school'},status=status.HTTP_202_ACCEPTED)
            except ObjectDoesNotExist:
                try:
                    JoinRequest.objects.get(school=request.data['school'],user=request.user,is_rejected=True,is_deleted = False)
                    return Response( {'status':'error','error':'Sorry! Your request was rejected.'},status=status.HTTP_202_ACCEPTED)
                except ObjectDoesNotExist:
                    pass
        serializer = JoinRequestSerializer(data=request.data)
        if serializer.is_valid():
            join_request = serializer.save()
            join_email_template = 'instructor/join_request_email.html'
            context = {}
            context['teacher'] = join_request.user        
            school_admin = Administrator.objects.get(user=join_request.school.user).user
            context['school_admin'] = school_admin   
            context['url'] = f'{settings.HOST_URL}/join-request/{join_request.id}'
            message = render_to_string(join_email_template,context)
            subject= "Teacher Join Request"
            threading.Thread(target=resend_sendmail,args=(subject, [school_admin.email], message,)).start()
            return Response( {'status':'success',},status=status.HTTP_202_ACCEPTED)
        else:
            print(serializer.errors)
            return Response({'status':'error', 'error':str(serializer.error_messages)},status=status.HTTP_400_BAD_REQUEST)




class TeacherProfilesView(APIView):
    permission_classes=([IsAuthenticated])

    def get(self, request):
        return Response( { 'profiles':getAllTeacherSchoolProfiles(request), 'status':'success',},status=status.HTTP_202_ACCEPTED)
    
class StudentReport(APIView):
    permission_classes=([IsAuthenticated])

    def put(self,request):
        user_profile = Profile.objects.get(user=request.user)
        if user_profile.is_admin:
            try:
                admin_school = School.objects.get(user=request.user, id=request.data['school_id'])
            except ObjectDoesNotExist:
                return Response({'status':'error', 'error':'You are not authorized to perform this action'},status=status.HTTP_403_FORBIDDEN)
        else:
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(user = request.user, school = request.data['school_id'],is_deleted=False)
            except ObjectDoesNotExist:
                return Response({'status':'error', 'error':'You are not authorized to perform this action'},status=status.HTTP_403_FORBIDDEN)
        try:
            report =Report.objects.get(id=request.data['report_id'],student_school_profile = request.data['student_id'])
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Report not found'},status=status.HTTP_404_NOT_FOUND)
        report = ReportSerializer(instance = report, data=request.data)
        if report.is_valid():
            report = report.save()
            if user_profile.is_teacher:
                return Response({'status':'success','profiles':getAllTeacherSchoolProfiles(request)}, status=status.HTTP_200_OK)
            elif user_profile.is_admin:
                return Response({'status':'success'}, status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':str(report.errors)},status=status.HTTP_400_BAD_REQUEST)
        

class TeacherInviteView(APIView):

    queryset = TeacherInvite.objects.all()
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            invitation = TeacherInvite.objects.get(id=request.GET.get('invite_id'))
            serialized_invitation = TeacherInviteSerializer(invitation,many=False).data
            return Response( {'invitation':serialized_invitation, 'status':'success',},status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response( {'error':'Invitation not found', 'status':'error',},status=status.HTTP_404_NOT_FOUND)


    def post(self, request):
        action = request.data['action']
        try:
            invitation = TeacherInvite.objects.get(id=request.data['invite_id'],email = request.user.email,is_accepted=False,is_rejected=False,is_deleted = False)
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
        return Response( {'profiles':getAllTeacherSchoolProfiles(request), 'status':'success','is_accepted':action=='accept'},status=status.HTTP_202_ACCEPTED)
    


class InviteTeacherView(APIView):

    queryset = TeacherInvite.objects.all()
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        join_request = JoinRequestSerializer(id=request.data['id'],many=False).data
        return Response( {'request':join_request, 'status':'success',},status=status.HTTP_202_ACCEPTED)


    def post(self,request):

        email = str(request.data['teacher_email']).lower()
        # try:
        #     user = User.objects.get(email=email)
        #     teacher = Teacher.objects.get(user=user)
        # except ObjectDoesNotExist:
        #     return Response( {'status':'error','error':'Teacher with provided email address not found'},status=status.HTTP_404_NOT_FOUND)
        try:
            school_id = request.data['school_id']
            campus_id = request.data['campus_id']
            campus_profile = TeacherCampusProfile.objects.get(user=request.user, school=school_id,campus=campus_id,is_admin = True,is_deleted= False)
            school = campus_profile.school
        except ObjectDoesNotExist:
            return Response( {'status':'error','error':'School not found'},status=status.HTTP_404_NOT_FOUND)
        invite_email_template = 'administrator/teacher_invite_email.html'
        context = {}
        try:
            teacher_invite = TeacherInvite.objects.get(school=school_id,email=email,is_accepted=False,is_rejected=False,is_deleted = False)
            # context['teacher'] = teacher        
            context['school'] = school   
            context['url'] = f'{settings.HOST_URL}/sms/teacher/invite/{teacher_invite.id}'
            message = render_to_string(invite_email_template,context)
            subject= "School Invitation - SchoolMummy"
            threading.Thread(target=resend_sendmail,args=(subject, [email], message,)).start()
            return Response( {'status':'success'},status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            teacher_invite = TeacherInvite.objects.create(email=email,school=school,invited_by = request.user)
            # context['teacher'] = teacher        
            context['school'] = school   
            context['url'] = f'{settings.HOST_URL}/sms/teacher/invite/{teacher_invite.id}'
            message = render_to_string(invite_email_template,context)
            subject= "School Invitation - SchoolMummy"
            threading.Thread(target=resend_sendmail,args=(subject, [email], message,)).start()
            return Response( {'status':'success',},status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            return Response({'status':'error', 'error':str(e)},status=status.HTTP_400_BAD_REQUEST)




class StudentView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        return Response({'status':'success','profiles':getAllTeacherSchoolProfiles(request)},status=status.HTTP_200_OK)
    
    def post(self,request):

        user = UserSerializer(data=request.data)
        school_initials = ''
        school_name_words = Campus.objects.get(id = request.data['campus']).school.name.strip().split(' ')
        for word in school_name_words:
            school_initials+=word[0]
        current_class = Class.objects.get(id=request.data['current_class'])
        sidn = f'{school_initials}{current_class.index}{str(round(random.random() * 9999999999999999))[:5]}'.lower()
        password = str(round(random.random() * 9999999999999999))[:6]
        request.data['email'] = f'{sidn}@schoolmummy.com'
        request.data['username']= sidn
        request.data['is_active'] = 1
        request.data['password'] = password
        request.data['sidn'] = sidn
        user = UserSerializer(data=request.data)
        if user.is_valid():
            pass
        else:
            return Response({'status':'error','error':str(user.errors)},status=status.HTTP_400_BAD_REQUEST)

        # user.instance.set_password(password)
        user = user.save()
        request.data['user']= user.pk
        request.data['created_by'] = request.user.pk
        request.data['is_admin_created'] = True
        student = StudentSerializer(data=request.data)
        if student.is_valid():
            try:
                student.save()
            except Exception as e:
                user.delete()
                return Response({'status':'error','error':"An error occured. Try again later."},status=status.HTTP_400_BAD_REQUEST)

            student_profile = Profile.objects.get_or_create(user=user)[0]
            student_profile.is_student = True
            student_profile.save()
            student_school_profile = StudentSchoolProfile.objects.get_or_create(student=student.instance, 
                                                                                school=student.instance.campus.school,
                                                                                is_deleted=False, campus=student.instance.campus, current_class=current_class)
            return Response({'status':'success','profiles':getAllTeacherSchoolProfiles(request)},status=status.HTTP_200_OK)
        else:
            user.delete()
            return Response({'status':'error','error':str(student.errors)},status=status.HTTP_400_BAD_REQUEST)
        

    def put(self,request):
        student_school_profile = StudentSchoolProfile.objects.get(id=request.data['student_id'], school=request.data['school_id'])
        student = student_school_profile.student
        serialized_student = StudentSerializer(instance = student ,data=request.data, partial=True)
        serialized_student_profile = StudentSchoolProfileSerializer(instance = student_school_profile ,data=request.data, partial=True)
        user = student_school_profile.student.user
        serialized_user= UserSerializer(instance = user,data=request.data, partial=True)
        if not serialized_student.is_valid():
            return Response({'status':'error','error':str(serialized_student.errors)},status=status.HTTP_400_BAD_REQUEST)
        if not  serialized_user.is_valid():
            return Response({'status':'error','error':str(serialized_user.errors)},status=status.HTTP_400_BAD_REQUEST)
        if not serialized_student_profile.is_valid():
            return Response({'status':'error','error':str(serialized_student_profile.errors)},status=status.HTTP_400_BAD_REQUEST)
        serialized_student_profile.save()
        serialized_student.save()
        serialized_user.save()
        
        return Response({'status':'success','profiles':getAllTeacherSchoolProfiles(request)},status=status.HTTP_200_OK)




class RemoveStudentFromSchool(APIView):

    permission_classes = ([IsAuthenticated])


    def post(self, request):
        teacher_campus_profile = TeacherCampusProfile.objects.filter(user = request.user, school = request.data['school_id'],is_deleted=False)
        if not teacher_campus_profile.exists():
            return Response( {'error':'You are not authorized to perform this action', 'status':'error',},status=status.HTTP_403_FORBIDDEN)
        teacher_campus_profile = teacher_campus_profile[0]
        if not teacher_campus_profile.is_admin:
            return Response( {'error':'You are not authorized to perform this action', 'status':'error',},status=status.HTTP_403_FORBIDDEN)
        student_school_profiles = StudentSchoolProfile.objects.filter(id=request.data['student_id'], school__user = teacher_campus_profile.school.user, school = request.data['school_id'],is_deleted=False)
        if not student_school_profiles.exists():
            return Response( {'error':'Student not found', 'status':'error',},status=status.HTTP_404_NOT_FOUND)
        student_profile = student_school_profiles[0]
        if  student_profile.is_deleted:
            return Response( {'error':'Student already removed', 'status':'error',},status=status.HTTP_400_BAD_REQUEST)
        if not student_profile.student.user.is_active:
            return Response( {'error':'Student already removed', 'status':'error',},status=status.HTTP_400_BAD_REQUEST)
        other_school_student_active_student_profiles = StudentSchoolProfile.objects.filter(student=student_profile.student, is_deleted=False).exclude(school=student_profile.school)
        if student_profile.student.is_admin_created:
            if not other_school_student_active_student_profiles.exists():
                student_profile.student.is_deleted = True
                student_profile.save()
        else:
            return Response( {'error':'You cannot remove this student', 'status':'error',},status=status.HTTP_400_BAD_REQUEST)
        if not teacher_campus_profile.is_admin:
            return Response( {'error':'You cannot perform this action', 'status':'error',},status=status.HTTP_403_FORBIDDEN) 
        student_school_profiles.update(is_deleted=True)
        return Response( {'status':'success', 'profiles':getAllTeacherSchoolProfiles(request)},status=status.HTTP_202_ACCEPTED)



class TeacherView(APIView):
    permission_classes=([IsAuthenticated])

    def get(self, request):
        teacher_id = request.GET.get('teacher_id')
        campus_id = request.GET.get('campus_id')
        teacher_campus_profile = TeacherCampusProfile.objects.get(id=teacher_id,campus=campus_id, is_deleted=False)
        serialized_campus_profile = TeacherCampusProfileSerializer(teacher_campus_profile,many=False).data
        return Response( { 'profile':serialized_campus_profile, 'status':'success',},status=status.HTTP_202_ACCEPTED)    


class AssignTeacherToClass(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        teacher_id = request.data['teacher_id']
        class_ids = request.data['class_ids']
        campus_id = request.data['campus_id']
        school_id = request.data['school_id']
        try:
            campus_profile = TeacherCampusProfile.objects.get(user=request.user, school=school_id,campus=campus_id,is_admin = True,is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Sorry! You cannot perform this action'})
        try:
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(teacher = teacher_id, school= school_id,is_deleted=False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Teacher Profile not found for this teacher'})
            try:
                teacher_campus_profile = TeacherCampusProfile.objects.get(teacher = teacher_school_profile.user, school= school_id, campus = campus_id,is_deleted = False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Campus Profile not found for this teacher'})
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        existing_class_profiles = TeacherClassProfile.objects.filter(campus=campus_id,user=teacher_campus_profile.user,is_deleted=False)
        for existing_class_profile in existing_class_profiles:
            if existing_class_profile.id not in class_ids:
                existing_class_profile.delete()
        for class_id in class_ids:
            campus_class = Class.objects.get(id=class_id)
            TeacherClassProfile.objects.get_or_create(school=teacher_campus_profile.school, campus=teacher_campus_profile.campus,user=teacher_campus_profile.user,campus_class=campus_class,is_deleted=False)
        return Response({'status':'success'})



class AssignSubjectToTeacher(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        teacher_id = request.data['teacher_id']
        subject_ids = request.data['subject_ids']
        class_id = request.data['class_id']
        campus_id = request.data['campus_id']
        school_id = request.data['school_id']
        try:
            campus_profile = TeacherCampusProfile.objects.get(user=request.user, school=school_id,campus=campus_id,is_admin = True,is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Sorry! You cannot perform this action'}, status=status.HTTP_403_FORBIDDEN)
        try:
            # teacher = Teacher.objects.get(id=teacher_id)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(teacher = teacher_id, school= school_id,is_deleted=False )
            except ObjectDoesNotExist: 
                print(campus_id, school_id, teacher_id)
                return Response({'status':'error','error':'Teacher Profile not found for this teacher'}, status=status.HTTP_404_NOT_FOUND)
            try:
                teacher_campus_profile = TeacherCampusProfile.objects.get(teacher = teacher_school_profile.user, school= school_id, campus = campus_id,is_deleted = False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Campus Profile not found for this teacher'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        teacher_class = TeacherClassProfile.objects.get(campus=campus_id, campus_class=class_id, user=teacher_campus_profile.user,is_deleted=False)

        try:
            teacher_class.subjects.clear()
            for subject_id in subject_ids:
                teacher_class.subjects.add(Subject.objects.get(id=subject_id))
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        return Response({'status':'success'})



class RemoveTeacherFromSchool(APIView):

    permission_classes = ([IsAuthenticated])


    def post(self, request):
        campus_id = request.data['campus_id']
        school_id = request.data['school_id']
        teacher_id=request.data['teacher_id']
        try:
            campus_profile = TeacherCampusProfile.objects.get(user=request.user, school=school_id,campus=campus_id,is_admin = True,is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Sorry! You cannot perform this action'}, status=status.HTTP_403_FORBIDDEN)
        teacher = Teacher.objects.get(id=teacher_id)
        school = School.objects.get(id=school_id)
        teacher_school_profiles = TeacherSchoolProfile.objects.filter(user=teacher_id, school =school_id,is_deleted=False)
        teacher_campus_profiles = TeacherCampusProfile.objects.filter(user=teacher_id, campus =campus_id,is_deleted=False)
        teacher_class_profiles = TeacherClassProfile.objects.filter(user=teacher_id, campus =campus_id,is_deleted=False)
        for profile in teacher_school_profiles:
            profile.delete()
        for profile in teacher_campus_profiles:
            profile.delete()
        for profile in teacher_class_profiles:
            profile.delete()
        try:
            join_request = JoinRequest.objects.get(school = school, user=teacher.user,is_deleted=False)
            join_request.delete()
        except Exception:
            pass
        return Response( {'profiles':getAllTeacherSchoolProfiles(request), 'status':'success',},status=status.HTTP_202_ACCEPTED)

class TeacherProfessional(APIView):
    permission_classes=([IsAuthenticated])

    def get(self, request):
        return Response( { 'profiles':getAllTeacherSchoolProfiles(request), 'status':'success',},status=status.HTTP_202_ACCEPTED)


    def put(self,request):
        try:
            teacher =Teacher.objects.get(user=request.user,is_deleted = False)
            teacher = TeacherSerializer(instance = teacher, data=request.data,partial=True)
            if teacher.is_valid():
                teacher = teacher.save()
                return Response({'status':'success','profiles':getAllTeacherSchoolProfiles(request)}, status=status.HTTP_200_OK)
            else:
                return Response({'status':'error','error':str(teacher.errors)},status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
                
                return Response({'status':'error','error':'Teacher not found'},status=status.HTTP_404_NOT_FOUND)
        


class StudentReports(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self,request):
        try:
            teacher_school_profile = TeacherSchoolProfile.objects.get(user = request.user, school = request.GET.get('school_id'),is_deleted=False)
        except ObjectDoesNotExist:
            return Response({'status':'error', 'error':'You are not authorized to perform this action'},status=status.HTTP_403_FORBIDDEN)
        try:
            student_school_profile = StudentSchoolProfile.objects.get(id = request.GET.get('student_id'), is_deleted=False)
            reports = ReportSerializer(Report.objects.filter(student_school_profile = request.GET.get('student_id'),student_school_profile__school = request.GET.get('school_id')),many=True).data
            return Response( {'status':'success','reports':reports},status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response({'status':'error', 'error':'student not found'},status=status.HTTP_400_BAD_REQUEST)


class SchoolCampusTeachers(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school = School.objects.get(id=request.GET.get('school_id'))
            campus = Campus.objects.get(id=request.GET.get('campus_id'), school=school)
            teachers = TeacherCampusProfile.objects.filter(campus=campus, is_deleted=False).exclude(user = request.user)
            serialized_teachers = TeacherCampusProfileSerializer(teachers, many=True).data
            return Response({'status':'success','teachers':serialized_teachers}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Campus not found'}, status=status.HTTP_404_NOT_FOUND)
        

class TeacherSchoolCampusProfile(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school = School.objects.get(id=request.GET.get('school_id'))
            campus = Campus.objects.get(id=request.GET.get('campus_id'), school=school)
            teacher_campus_profile = TeacherCampusProfile.objects.get(campus=campus, is_deleted=False, school=school,user=request.user)
            serialized_teacher_campus_profile = TeacherCampusProfileSerializer(teacher_campus_profile).data
            teacher_school_profile = TeacherSchoolProfile.objects.get(user=teacher_campus_profile.user, school=school,is_deleted=False)
            serialized_teacher_school_profile = TeacherSchoolProfileSerializer(teacher_school_profile).data
            serialized_teacher_campus_profile['school_profile'] = serialized_teacher_school_profile
            return Response({'status':'success','profile':serialized_teacher_campus_profile}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Campus not found','profile':False}, status=status.HTTP_404_NOT_FOUND)
        

class TeacherClassProfileView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            school_profile_id = request.GET.get('school_profile_id')
            campus_profile_id = request.GET.get('campus_profile_id')
            class_id = request.GET.get('class_id')
            teacher_campus_profile = TeacherCampusProfile.objects.get(id=campus_profile_id, is_deleted=False,user=request.user)
            teacher_class_profile = TeacherClassProfile.objects.get(campus_class = class_id,campus=teacher_campus_profile.campus.id, user = teacher_campus_profile.user, is_deleted = False)
            serialized_teacher_class_profile = TeacherClassProfileSerializer(teacher_class_profile).data
            serialized_teacher_campus_profile = TeacherCampusProfileSerializer(teacher_campus_profile).data
            teacher_school_profile = TeacherSchoolProfile.objects.get(id=school_profile_id, user=teacher_campus_profile.user,is_deleted=False)
            serialized_teacher_school_profile = TeacherSchoolProfileSerializer(teacher_school_profile).data

            return Response({'status':'success','profiles':{
                'class_profile':serialized_teacher_class_profile,
                'campus_profile':serialized_teacher_campus_profile,
                'school_profile':serialized_teacher_school_profile
            }}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Campus not found','profile':False}, status=status.HTTP_404_NOT_FOUND)
        
