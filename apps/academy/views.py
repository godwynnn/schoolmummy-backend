import base64
import os
import re
import threading
from django.http import FileResponse, JsonResponse
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated,AllowAny
from rest_framework.views import APIView,status
from rest_framework.response import Response
from django.core.exceptions import ObjectDoesNotExist
from django.template.loader import render_to_string
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic.base import TemplateView
import random
from apps.academy.serializers import CampusSerializer, ClassSerializer, FeedbackSerializer, SchoolSerializer, SectionSerializer, StudentSchoolProfileSerializer, SubjectSerializer, TeacherClassProfileSerializer, TeacherSchoolProfileSerializer, TermSerializer
from apps.administrator.models import TeacherInvite
from apps.administrator.serializers import ReportPinSerializer, ReportSerializer, ScoreSerializer, TeacherCampusProfileSerializer
from apps.authentication.models import Profile
from apps.authentication.serializers import UserSerializer
from apps.instructor.models import JoinRequest, Teacher, TeacherCampusProfile, TeacherClassProfile, TeacherSchoolProfile
from apps.instructor.serializer import JoinRequestSerializer
from apps.student.models import Report, ReportPin, Score, Student, StudentSchoolProfile
from apps.academy.serializers import StudentSerializer
from apps.utils.email_sender import resend_sendmail
from .models import *
from sms import settings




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


def campus_admin_teacher_or_school_owner_check_decorator(func):
    def wrapper(self, request, *args, **kwargs):
        if request.method == "GET":
            school_id = request.GET.get('school_id')
            campus_id = request.GET.get('campus_id')
        else:
            school_id = request.data['school_id']
            campus_id = request.data['campus_id']
        try:
            school = School.objects.get(id=school_id,user=request.user)
        except ObjectDoesNotExist:
            try:
                teacher_campus_profile = TeacherCampusProfile.objects.get(campus__school = school_id, campus = campus_id, user = request.user,is_admin=True,is_deleted=False)
            except ObjectDoesNotExist:
                return Response({'status':'error','error':'Unathorized'},status=status.HTTP_400_BAD_REQUEST)
      
        return func(self, request, *args, **kwargs)
    return wrapper


def get_admin(request):
    admin = Profile.objects.get(user=request.user,is_admin = True)
    return admin


def get_all_students(request):
        try:
            campus_id = request.data['campus_id']
            students = Student.objects.filter(campus = campus_id)
        except KeyError:
            school_id = request.data['school_id']
            students = Student.objects.filter(campus__school = school_id)
        serialized_students = StudentSerializer(students,many=True).data
        return serialized_students


def get_all_school_profiles(request):
        # user_schools = list(School.objects.filter(user=request.user))
        profiles = TeacherSchoolProfile.objects.filter(user=request.user)
        # for school in other_schools:
        #     user_schools.append(school.school)
        # serialized_schools = SchoolSerializer(user_schools,many=True).data
        serialized_profiles = TeacherSchoolProfileSerializer(profiles,many=True).data
        return serialized_profiles


class AdminCheck():
    
    def __init__(self) -> None:
        pass

    def dispatch(self,request, *args, **kwargs):
        try:
            self.admin = get_admin
            try:
                self.school = School.objects.get(user=request.user)
            except ObjectDoesNotExist:
                self.school = False
            return super().dispatch(request, *args, **kwargs)        
        except ObjectDoesNotExist:
            messages.error(request,"You do not have teacher profile which is required to access the page you requested")
            return PermissionDenied().dispatch(request)    


def create_pdf(html:str):
    image_paths = ""
    image_paths += ""
    # print(image_paths)
    old_paths = image_paths
    for image_path in image_paths:
        # print(image_path)
        ext = image_path.split('.')[-1]
        old_path = image_path
        image_path = os.path.normpath(image_path)
        image_path = str(image_path).replace('\\media\\','')
        image_path = str(image_path).replace('media\\','')        
        image_path = os.path.normpath(image_path)
        # print(image_path)

        # image_path = '../'+image_path
        with open( os.path.normpath(os.path.join(settings.MEDIA_ROOT,image_path)), 'rb') as f:
            base64_png = f'data:image/{ext};base64, ' + base64.b64encode(f.read()).decode('ascii')
        html = html.replace(old_path, base64_png)
    # print(image_paths,old_paths)
    hti = Html2Image(size=(210*20,297*20))
    image = hti.screenshot(html_str= html,)
    image_path = image[0]
    image = Image.open(image_path)
    # image.save(fp='new.png', quality=1)

    pdf_bytes = img2pdf.convert(image.filename) 
    # os.remove(image_path)
    return pdf_bytes




class CustomLoginRequiredMixin(LoginRequiredMixin):
    redirect_field_name = 'go_to'


def get_redirect_url(request):
    return request.META['QUERY_STRING']


class ClassesView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        classes =ClassSerializer(Class.objects.all(),many=True).data
        return Response({'status':'success','classes':classes},status=status.HTTP_200_OK)



class SectionsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        classes =SectionSerializer(Section.objects.all(),many=True).data
        return Response({'status':'success','sections':classes},status=status.HTTP_200_OK)
    

class SubjectsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        subjects =SubjectSerializer(Subject.objects.all(),many=True).data
        return Response({'status':'success','subjects':subjects},status=status.HTTP_200_OK)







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
        return Response( { 'profiles':get_all_school_profiles(request), 'status':'success',},status=status.HTTP_202_ACCEPTED)
    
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
                return Response({'status':'success','profiles':get_all_school_profiles(request)}, status=status.HTTP_200_OK)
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
        return Response( {'profiles':g(request), 'status':'success','is_accepted':action=='accept'},status=status.HTTP_202_ACCEPTED)
    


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
        return Response({'status':'success','profiles':get_all_school_profiles(request)},status=status.HTTP_200_OK)
    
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
            return Response({'status':'success','profiles':get_all_school_profiles(request)},status=status.HTTP_200_OK)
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
        
        return Response({'status':'success','profiles':get_all_school_profiles(request)},status=status.HTTP_200_OK)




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
        return Response( {'status':'success', 'profiles':get_all_school_profiles(request)},status=status.HTTP_202_ACCEPTED)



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
        return Response( {'profiles':get_all_school_profiles(request), 'status':'success',},status=status.HTTP_202_ACCEPTED)

class TeacherProfessional(APIView):
    permission_classes=([IsAuthenticated])

    def get(self, request):
        return Response( { 'profiles':get_all_school_profiles(request), 'status':'success',},status=status.HTTP_202_ACCEPTED)


    def put(self,request):
        try:
            teacher =Teacher.objects.get(user=request.user,is_deleted = False)
            teacher = TeacherSerializer(instance = teacher, data=request.data,partial=True)
            if teacher.is_valid():
                teacher = teacher.save()
                return Response({'status':'success','profiles':get_all_school_profiles(request)}, status=status.HTTP_200_OK)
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
        


class StudentView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        return Response({'status':'success','students':get_all_students(request)},status=status.HTTP_200_OK)
    
    def post(self,request):

        user = UserSerializer(data=request.data)
        school_initials = ''
        school_name_words = Campus.objects.get(id = request.data['campus']).school.name.strip().split(' ')
        for word in school_name_words:
            school_initials+=word[0]
        current_class = Class.objects.get(id=request.data['current_class'])
        sidn = f'{school_initials}{current_class.index}{str(round(random() * 9999999999999999))[:5]}'.lower()
        password = str(round(random() * 9999999999999999))[:6]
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
            return Response({'status':'success','profiles':get_all_school_profiles(request)},status=status.HTTP_200_OK)
        else:
            user.delete()
            return Response({'status':'error','error':str(student.errors)},status=status.HTTP_400_BAD_REQUEST)
        

    def put(self,request):
        student_school_profile = StudentSchoolProfile.objects.get(id=request.data['student_id'], school=request.data['school_id'])
        student = student_school_profile.student
        serialized_student = StudentSerializer(instance = student ,data=request.data)
        serialized_student_profile = StudentSchoolProfileSerializer(instance = student_school_profile ,data=request.data)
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
        
        return Response({'status':'success','profiles':get_all_school_profiles(request)},status=status.HTTP_200_OK)



class AdminAddCampus(AdminCheck, TemplateView):

    def get(self, request):
        template = 'academy/add_campus.html'
        context = contextObj(request)
        try:
            context['title'] = 'Add campus | Algoridm Academy'
        except AttributeError:
            pass

        html  = render_to_string(template,context,request)
        context['form'] = html
        return JsonResponse(context)
    

    def post(self,request):
        template = 'academy/campus_items.html'
        name = request.POST['campus-name']
        latitude = request.POST['latitude']
        address = request.POST['address']
        context = contextObj(request)
        longitude = request.POST['longitude']
        school = self.school
        campus = Campus.objects.create(school = school,address=address, name = name,latitude = latitude,longitude=longitude)
        campuses = Campus.objects.filter(school = school)
        context['campuses'] = campuses
        html  = render_to_string(template,context,request)
        response = {}
        response['message'] = f'Campus <b>{name} was added successfully'
        response['html'] = html
        response['status'] = 'success'
        return JsonResponse(response)


class AdminCampuses(APIView):
    
    def post(self,request):
        campus  = CampusSerializer(data=request.data)
        if campus.is_valid():
            campus = campus.save()
            print("Campus created")
            TeacherCampusProfile.objects.create(campus=campus,school=campus.school, user=request.user,is_admin = True)
            return Response({'status':'success','campus':CampusSerializer(campus,many=False).data,'profiles':get_all_school_profiles(request)},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':campus.errors},status=status.HTTP_400_BAD_REQUEST)
        
    @campus_admin_teacher_or_school_owner_check_decorator
    def put(self,request):

        campus = Campus.objects.get(id=request.data['campus_id'],is_deleted = False)
        campus  = CampusSerializer(instance=campus, data=request.data)
        if campus.is_valid():
            campus.save()
            return Response({'status':'success','profiles':get_all_school_profiles(request)},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':campus.errors},status=status.HTTP_400_BAD_REQUEST)



class AdminCampusDetails( AdminCheck,TemplateView):

    def get(self, request,id):
        template = 'academy/campus_details.html'
        context = contextObj(request)
        school = self.school
        campus = Campus.objects.get(id=id, school = school)
        context['campus'] = campus
        context['students'] = Student.objects.filter(campus = campus).count()
        context['classes'] = Class.objects.filter(campus = campus).count()
        context['teachers'] = Teacher.objects.filter(campus = campus).count()

        try:
            context['title'] = 'Campus | Algoridm Academy'
        except AttributeError:
            pass
        # html  = render_to_string(template,context,request)
        # context['html'] = html
        return render(request, template, context)


class AdminClasses(AdminCheck, TemplateView):

    def get(self, request,campus_id):
        html = 'academy/classes.html'
        context = contextObj(request)
        school = self.school
        campus = Campus.objects.get(id=campus_id, school = school)
        classes = Class.objects.filter(campus =campus)
        context['title'] = 'Classes | Algoridm Academy'
        context['classes'] = classes
        return render(request, html, context)
    

class AdminClassDetails(AdminCheck, TemplateView):

    def get(self, request, class_id):
        html = 'academy/class.html'
        context = contextObj(request)
        school = self.school
        current_class = Class.objects.get(id =class_id,campus__school = school)
        students = Student.objects.filter(current_class=class_id)
        context['students'] = students
        context['title'] = 'Classes | Algoridm Academy'
        context['class'] = current_class
        return render(request, html, context)
    

class AdminClassContentsView(AdminCheck, TemplateView):

    def get(self, request,class_id):
        template = 'academy/class_contents.html'
        context = contextObj(request)
        try:
            current_class = Class.objects.get(id = class_id,campus__school = self.school)
            context['class'] = current_class
            context['campus'] = current_class.campus
            context['students'] = Student.objects.filter(current_class = class_id)        
        except ObjectDoesNotExist:
            current_class = ''
        html  = render_to_string(template,context,request)
        return JsonResponse({'html':html})

    
class AdminStudentProfile(AdminCheck, TemplateView):

    def get(self, request, student_id):
        html = 'academy/student_profile.html'
        context = contextObj(request)
        school = self.school
        student = Student.objects.get(id=student_id,campus__school = school)
        core_subjects = ['mathematics','english','science','reading','writing','chemistry','biology','quantitative','verbal','government','literature','economics','christian','physics']
        student_scores = Score.objects.filter(student=student)
        core_subject_scores = []
        for score in student_scores:
            for core_sub in core_subjects:
                if core_sub in score.subject.name.lower():
                    core_subject_scores.append(score)
        context['student'] = student
        context['core_subject_scores'] = core_subject_scores
        context['title'] = f'Student profile | {school.name}'
        return render(request, html, context)
    


# class PlanView(APIView):

#     queryset = User.objects.all()
#     permission_classes = ([IsAuthenticated])

#     def get(self,request):

#         plans = ChosenPlan.objects.filter(user=request.user).order_by('date_time_added')
#         plan=''
#         if plans:
#             plan = plans.last()
#             plan = AdminChosenPlanSerializer(plan,many=False).data
#         return Response({'plan':plan,'status':'success'},status=status.HTTP_200_OK)

#     def post(self,request):
#         try:
#             # plan = AdminPlan.objects.get(name=str(request.data['name']).lower())
#             chosen_plan = ChosenPlan.objects.create(user=request.user,name=request.data['name'])
#             serialized_plan = AdminChosenPlanSerializer(chosen_plan,many=False).data
#             return Response({'plan':serialized_plan,'status':'success'},status=status.HTTP_200_OK)
#         except ObjectDoesNotExist:
#             return Response({'status':'error','error':'Plan not found'},status=status.HTTP_200_OK)
  

class JoinRequestView(APIView):

    queryset = User.objects.all()
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            join_request = JoinRequest.objects.get(id=request.GET.get('id'),school__user = request.user,is_deleted=False)
            serialized_request =  JoinRequestSerializer(join_request,many=False).data
        except ObjectDoesNotExist:
            return Response( {'error':'Request not found', 'status':'error',},status=status.HTTP_404_NOT_FOUND)
        return Response( {'request':serialized_request, 'status':'success',},status=status.HTTP_202_ACCEPTED)

    def post(self, request):
        action = request.data['action']
        join_request = JoinRequest.objects.get(id=request.data['id'],school__user = request.user)
        if action == 'accept':
            join_request.is_accepted = True
            teacher = Teacher.objects.get(user=join_request.user)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(user =join_request.user, school=join_request.school,is_deleted= False )
                return Response( {'error':'Teacher already added', 'status':'error',},status=status.HTTP_202_ACCEPTED)
            except ObjectDoesNotExist:
                teacher_school_profile = TeacherSchoolProfile.objects.create(teacher = teacher, school=join_request.school )
                join_email_template = 'administrator/join_request_accepted_email.html'
                context = {}
                context['teacher'] = join_request.user        
                context['url'] = f'{settings.HOST_URL}/teacher/school/{join_request.school.id}'
                message = render_to_string(join_email_template,context)
                subject= "Join Request Accepted"
                threading.Thread(target=resend_sendmail,args=(subject, [teacher.user.email], message,)).start()   

        elif action == 'reject':
            join_request.is_rejected = True
            join_email_template = 'administrator/join_request_rejected_email.html'
            context = {}
            context['teacher'] = join_request.user        
            context['url'] = f'{settings.HOST_URL}/teacher/join-school'
            message = render_to_string(join_email_template,context)
            subject= "Join Request Rejected"
            threading.Thread(target=resend_sendmail,args=(subject, [join_request.user.email], message,)).start()    
        join_request.save()
        return Response( {'profiles':get_all_school_profiles(request), 'status':'success',},status=status.HTTP_202_ACCEPTED)



class RemoveTeacherFromSchool(APIView):

    permission_classes = ([IsAuthenticated])


    def post(self, request):
        teacher_school_profiles = TeacherSchoolProfile.objects.filter(id=request.data['teacher_id'], school__user = request.user,school_id = request.data['school_id'],is_deleted=False)
        teacher_school_profiles.delete()
        return Response( {'profiles':get_all_school_profiles(request), 'status':'success',},status=status.HTTP_202_ACCEPTED)


class RemoveStudentFromSchool(APIView):

    permission_classes = ([IsAuthenticated])


    def post(self, request):
        student_profile = StudentSchoolProfile.objects.get(id=request.data['student_id'])
        if not student_profile.student.is_admin_created:
            return Response( {'error':'You cannot remove this student', 'status':'error',},status=status.HTTP_400_BAD_REQUEST)
        student_school_profile = StudentSchoolProfile.objects.filter(id=request.data['student_id'], school__user = request.user,school = request.data['school_id'],is_deleted=False)
        student_school_profile.update(is_deleted=True)
        return Response( {'status':'success',},status=status.HTTP_202_ACCEPTED)



class AssignTeacherToSchool(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        school_id = request.data['school_id']
        campus_ids= request.data['campus_ids']
        user_id = request.data['user_id']
        # class_ids = request.data['class_ids']
        try:
            school = School.objects.get(id=school_id,user=request.user)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(user =user_id, school=school,is_deleted=False )
                return Response( {'error':'Teacher already assigned to this school', 'status':'error',},status=status.HTTP_202_ACCEPTED)
            except ObjectDoesNotExist:
                TeacherSchoolProfile.objects.filter(school__user = request.user,user=user_id).delete()
                TeacherCampusProfile.objects.filter(school__user = request.user,user=user_id).delete()
                # try:
                #     teacher = Teacher.objects.get(id=teacher_id)
                # except ObjectDoesNotExist:
                #                 return Response({'status':'error','error':'Teacher Profile not found'})
                teacher_school_profile = TeacherSchoolProfile.objects.create(user = User.objects.get(id=user_id), school= school)
            
                for campus_id in campus_ids:
                    campus = Campus.objects.get(id=campus_id)
                    teacher_campus_profile = TeacherCampusProfile.objects.get_or_create(user=User.objects.get(id=user_id), school=school,is_deleted=False, campus=campus )
                    
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        return Response({'status':'success','profiles':get_all_school_profiles(request)})
    

class AssignTeacherToCampus(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        campus_ids = request.data['campus_ids']
        teacher_id = request.data['teacher_id']
        school_id = request.data['school_id']
        try:
            school = School.objects.get(id=school_id)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(id = teacher_id, school= school,is_deleted=False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Teacher Profile not found for this school'})
            
            exsiting_teacher_campus_profiles = TeacherCampusProfile.objects.filter(user=teacher_school_profile.user, school=teacher_school_profile.school,is_deleted=False )
            
            TeacherClassProfile.objects.filter(campus__in=campus_ids,user=teacher_school_profile.user).delete()
            for campus in exsiting_teacher_campus_profiles:
                if campus.id not in campus_ids:
                    campus.delete()
            for campus_id in campus_ids:
                try:
                    campus = Campus.objects.get(id=campus_id)
                    TeacherCampusProfile.objects.get_or_create(user=teacher_school_profile.user, campus=campus, school=teacher_school_profile.school,is_deleted=False )
                except ObjectDoesNotExist:
                   pass 
            # for campus_id in campus_ids:
            #     campus = Campus.objects.get(id=campus_id,school=school_id)
            #     for existing_campus in teacher_school_profile.campuses.all():
            #         if existing_campus.id not in campus_ids:
            #             teacher_school_profile.campuses.remove(existing_campus)
            #     if not campus in teacher_school_profile.campuses.all():
            #         teacher_school_profile.campuses.add(campus)

        except Exception as e:
            return Response({'status':'error','error':str(e)}, status=status.HTTP_400_BAD_REQUEST)
        # try:
        #     teacher_school_profile.classes.clear()
        #     for class_id in class_ids:
        #         teacher_school_profile.classes.add(Class.objects.get(id=class_id))
        # except Exception as e:
        #     return Response({'status':'error','error':str(e)})
        return Response({'status':'success','profiles':get_all_school_profiles(request)})
    

class MakeAdminCampus(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        campus_ids = request.data['campus_ids']
        teacher_id = request.data['teacher_id']
        school_id = request.data['school_id']
        try:
            # teacher = Teacher.objects.get(id=teacher_id)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(id = teacher_id, school= school_id )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Teacher Profile not found for this school'},status=status.HTTP_404_NOT_FOUND)
            
            school_campuses = Campus.objects.filter(school=teacher_school_profile.school.id)
            for campus in school_campuses:
                if teacher_school_profile.user in campus.admins.all():
                    campus.admins.remove(teacher_school_profile.user)
            teacher_campus_profiles = TeacherCampusProfile.objects.filter(user=teacher_school_profile.user,campus__school=school_id,is_deleted=False)
            for profile in teacher_campus_profiles:
                profile.is_admin = False
                profile.save()
            for campus_id in campus_ids:
                campus = Campus.objects.get(id=campus_id,school=school_id)
                try:
                    teacher_campus_profile = TeacherCampusProfile.objects.get(user=teacher_school_profile.user,campus=campus_id,is_deleted=False)
                except ObjectDoesNotExist:
                    return Response({'status':'error','error':'Teacher campus Profile not found for this school'},status=status.HTTP_404_NOT_FOUND)

                teacher_campus_profile.is_admin = True
                teacher_campus_profile.save()
                if not teacher_school_profile.user in campus.admins.all():
                    campus.admins.add(teacher_school_profile.user)
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        return Response({'status':'success','profiles':get_all_school_profiles(request)})
    

class AssignTeacherToClass(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        teacher_id = request.data['teacher_id']
        class_ids = request.data['class_ids']
        campus_id = request.data['campus_id']
        school_id = request.data['school_id']
        try:
            # teacher = Teacher.objects.get(id=teacher_id)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(id = teacher_id, school= school_id,is_deleted=False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Teacher Profile not found for this teacher'})
            try:
                teacher_campus_profile = TeacherCampusProfile.objects.get(user = teacher_school_profile.user, school= school_id, campus = campus_id,is_deleted = False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Campus Profile not found for this teacher'})
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        TeacherClassProfile.objects.filter(campus=campus_id,user=teacher_campus_profile.user).delete()
        
        for class_id in class_ids:
            campus_class = Class.objects.get(id=class_id)
            TeacherClassProfile.objects.create(school=teacher_campus_profile.school, campus=teacher_campus_profile.campus,user=teacher_campus_profile.user,campus_class=campus_class)
        return Response({'status':'success','profiles':get_all_school_profiles(request)})



class AssignSubjectToTeacher(APIView):
    permission_classes=([IsAuthenticated])

    def post(self,request):
        teacher_id = request.data['teacher_id']
        subject_ids = request.data['subject_ids']
        class_id = request.data['class_id']
        campus_id = request.data['campus_id']
        school_id = request.data['school_id']
        try:
            # teacher = Teacher.objects.get(id=teacher_id)
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(id = teacher_id, school= school_id,is_deleted=False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Teacher Profile not found for this teacher'})
            try:
                teacher_campus_profile = TeacherCampusProfile.objects.get(user = teacher_school_profile.user, school= school_id, campus = campus_id,is_deleted = False )
            except ObjectDoesNotExist: 
                return Response({'status':'error','error':'Campus Profile not found for this teacher'})
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        teacher_class = TeacherClassProfile.objects.get(campus=campus_id, campus_class=class_id, user=teacher_campus_profile.user,is_deleted=False)

        try:
            teacher_class.subjects.clear()
            for subject_id in subject_ids:
                teacher_class.subjects.add(Subject.objects.get(id=subject_id))
        except Exception as e:
            return Response({'status':'error','error':str(e)})
        return Response({'status':'success','profiles':get_all_school_profiles(request)})





class ReportPinView(APIView):

    queryset = ReportPin.objects.all()
    permission_classes = ([IsAuthenticated])

    @campus_admin_teacher_or_school_owner_check_decorator
    def get(self, request):
        pins = ReportPin.objects.filter(campus=request.GET.get('campus_id'), campus__school = request.GET.get('school_id'), is_used = False)
        serialized_pin =  ReportPinSerializer(pins,many=True).data
        return Response( {'pins':serialized_pin, 'status':'success',},status=status.HTTP_202_ACCEPTED)

    @campus_admin_teacher_or_school_owner_check_decorator
    def post(self, request):
        campus_id = request.data['campus_id']
        number = int(request.data['number'])
        for x in range(number):
            ReportPin.objects.create(campus = Campus.objects.get(id=campus_id))
        pins = ReportPin.objects.filter(campus=campus_id,is_used = False)
        serialized_pin =  ReportPinSerializer(pins,many=True).data
        return Response( {'pins':serialized_pin, 'status':'success',},status=status.HTTP_202_ACCEPTED)



class Dashboard(APIView):

    permission_classes = ([IsAuthenticated])

    def get(self, request):
        join_requests =  JoinRequestSerializer(JoinRequest.objects.filter(school__user= request.user).order_by('-date_time_added'),many=True).data
        teachers = TeacherSchoolProfileSerializer(TeacherSchoolProfile.objects.filter(school__user= request.user,is_deleted=False),many=True).data
        students = StudentSerializer(Student.objects.filter(campus__school__user= request.user,is_deleted=False),many=True).data
        schools = SchoolSerializer(School.objects.filter(user= request.user,is_deleted=False),many=True).data
        dashboard = {}
        dashboard['teacher_join_requests'] = join_requests
        dashboard['students'] = students
        dashboard['teachers'] = teachers
        dashboard['profiles'] = schools
        return Response( {'dashboard':dashboard, 'status':'success',},status=status.HTTP_202_ACCEPTED)
    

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
            school = School.objects.get(id=school_id,user=request.user)
        except ObjectDoesNotExist:
            return Response( {'status':'error','error':'School not found'},status=status.HTTP_404_NOT_FOUND)
        try:
            TeacherInvite.objects.get(school=school_id,email=email,is_accepted=False,is_rejected=False,is_deleted = False)
            return Response( {'status':'error','error':'You sent an invite already'},status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:

            teacher_invite = TeacherInvite.objects.create(email=email,school=school,invited_by = request.user)
            invite_email_template = 'administrator/teacher_invite_email.html'
            context = {}
            # context['teacher'] = teacher        
            context['school'] = school   
            context['url'] = f'{settings.HOST_URL}/schools/invite/{teacher_invite.id}'
            message = render_to_string(invite_email_template,context)
            subject= "School Invitation - SchoolMummy"
            threading.Thread(target=resend_sendmail,args=(subject, [email], message,)).start()
            return Response( {'status':'success',},status=status.HTTP_202_ACCEPTED)
        except Exception as e:
            return Response({'status':'error', 'error':str(e)},status=status.HTTP_400_BAD_REQUEST)


class StudentReports(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self,request):
        try:
            student_id = StudentSchoolProfile.objects.get(id=request.GET.get('student_id'))
            reports = ReportSerializer(Report.objects.filter(student_school_profile=student_id),many=True).data
            return Response( {'status':'success','reports':reports},status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response({'status':'error', 'error':'student not found'},status=status.HTTP_400_BAD_REQUEST)

class StudentReport(APIView):
    permission_classes=([IsAuthenticated])

    def put(self,request):
        try:
            report =Report.objects.get(id=request.data['report_id'],student_school_profile = request.data['student_id'])
            report = ReportSerializer(instance = report, data=request.data)
            if report.is_valid():
                report = report.save()
                return Response({'status':'success'}, status=status.HTTP_200_OK)
            else:
                return Response({'status':'error','error':str(report.errors)},status=status.HTTP_400_BAD_REQUEST)
        except ObjectDoesNotExist:
                
                return Response({'status':'error','error':'Report not found'},status=status.HTTP_404_NOT_FOUND)
        


class SchoolCampusProfile(APIView):
    permission_classes = ([IsAuthenticated])

    @campus_admin_teacher_or_school_owner_check_decorator
    def get(self, request):
        try:
            school = School.objects.get(id=request.GET.get('school_id'))
            campus = Campus.objects.get(id=request.GET.get('campus_id'), school=school)
            user_profile = Profile.objects.get(user=request.user)
            serialized_campus_profile = {}
            # if user_profile.is_teacher:
            #     teacher_campus_profile = TeacherCampusProfile.objects.get(campus=campus, is_deleted=False, school=school,user=request.user)    
            #     serialized_campus_profile = TeacherCampusProfileSerializer(teacher_campus_profile).data
            #     teacher_school_profile = TeacherSchoolProfile.objects.get(user=teacher_campus_profile.user, school=school,is_deleted=False)
            #     serialized_teacher_school_profile = TeacherSchoolProfileSerializer(teacher_school_profile).data
            #     serialized_campus_profile['school_profile'] = serialized_teacher_school_profile
            # else:
            serialized_campus_profile['campus'] = CampusSerializer(campus).data
            try:
                serialized_campus_profile['school'] = SchoolSerializer(school).data
            except Exception as e:
                print(e)
            return Response({'status':'success','profile':serialized_campus_profile}, status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Campus not found','profile':False}, status=status.HTTP_404_NOT_FOUND)
           

class AllSchoolsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        schools =SchoolSerializer(School.objects.all(),many=True).data
        return Response({'status':'success','profiles':schools},status=status.HTTP_200_OK)
    


class SchoolsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        schools =SchoolSerializer(School.objects.all(),many=True).data
        return Response({'status':'success','profiles':schools},status=status.HTTP_200_OK)

    def post(self,request):
        school = SchoolSerializer(data=request.data)
        if school.is_valid():
            school=school.save()
            TeacherSchoolProfile.objects.create(school=school, user=request.user)
            # TeacherCampusProfile.objects.create(school=school,user=request.user,is_admin = True)
            return Response({'status':'success','school':SchoolSerializer(school,many=False).data, 'profiles':get_all_school_profiles(request)},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':str(school.errors)},status=status.HTTP_400_BAD_REQUEST)


    def put(self,request):
        school = School.objects.get(id=request.data['school_id'])
        school = SchoolSerializer(instance=school, data=request.data)
        if school.is_valid():
            school.save()
            return Response({'status':'success','profiles':get_all_school_profiles(request)},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':str(school.errors)},status=status.HTTP_400_BAD_REQUEST)
       



class TermsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        terms =TermSerializer(Term.objects.all(),many=True).data
        return Response({'status':'success','terms':terms},status=status.HTTP_200_OK)



class StudentProfileView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        student_profile_id = request.GET.get('student_profile_id', None)
        school_id = request.GET.get('school_id', None)
        if not student_profile_id or not school_id:
            return Response({'status':'error', 'error':'Missing required parameters'}, status=status.HTTP_400_BAD_REQUEST)
        user_profile = Profile.objects.get(user=request.user)
        if user_profile.is_admin:
            try:
                admin_school = School.objects.get(user=request.user, id=school_id)
            except ObjectDoesNotExist:
                return Response({'status':'error', 'error':'You are not authorized to perform this action'},status=status.HTTP_403_FORBIDDEN)
        else:
            try:
                teacher_school_profile = TeacherSchoolProfile.objects.get(user = request.user, school = school_id,is_deleted=False)
            except ObjectDoesNotExist:
                return Response({'status':'error', 'error':'You are not authorized to perform this action'},status=status.HTTP_403_FORBIDDEN)
        try:
            student_profile = StudentSchoolProfile.objects.get(id=student_profile_id, is_deleted=False)
            student_data = StudentSchoolProfileSerializer(student_profile).data
            return Response({'status':'success','student_profile':student_data},status=status.HTTP_200_OK)
        except ObjectDoesNotExist:
            return Response({'status':'error','error':'Student profile not found'},status=status.HTTP_404_NOT_FOUND)
        


class SchoolProfilesView(APIView):
    permission_classes = ([IsAuthenticated])
    def get(self, request):
        return Response({'status':'success','profiles':get_all_school_profiles(request)},status=status.HTTP_200_OK)

    
class FeedbackView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self,request):
        feedback = FeedbackSerializer(data=request.data, partial=True)
        if feedback.is_valid():
            feedback=feedback.save(user=request.user)
            return Response({'status':'success'},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':str(feedback.errors)},status=status.HTTP_400_BAD_REQUEST)
        


class TeacherView(APIView):
    permission_classes=([IsAuthenticated])

    def get(self, request):
        teacher_id = request.GET.get('teacher_id')
        school_id = request.GET.get('school_id')
        teacher_school_profile = TeacherSchoolProfile.objects.get(id=teacher_id,school=school_id, is_deleted=False)
        serialized_school_profile = TeacherSchoolProfileSerializer(teacher_school_profile,many=False).data
        return Response( { 'profile':serialized_school_profile, 'status':'success',},status=status.HTTP_202_ACCEPTED)    



class CampusesView(APIView):
    
    def post(self,request):
        campus  = CampusSerializer(data=request.data)
        if campus.is_valid():
            campus = campus.save()
            TeacherCampusProfile.objects.create(campus=campus,school=campus.school, user=request.user,is_admin = True)
            return Response({'status':'success','campus':CampusSerializer(campus,many=False).data,'profiles':get_all_school_profiles(request)},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':campus.errors},status=status.HTTP_200_OK)
        
    @campus_admin_teacher_or_school_owner_check_decorator
    def put(self,request):

        campus = Campus.objects.get(id=request.data['campus_id'],is_deleted = False)
        campus  = CampusSerializer(instance=campus, data=request.data)
        if campus.is_valid():
            campus.save()
            return Response({'status':'success','profiles':get_all_school_profiles(request)},status=status.HTTP_200_OK)
        else:
            return Response({'status':'error','error':campus.errors},status=status.HTTP_400_BAD_REQUEST)