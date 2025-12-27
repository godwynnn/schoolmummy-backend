import calendar
import io
import threading
from apps.academy.serializers import StudentClassProfileSerializer
from apps.authentication.serializers import UserSerializer
from apps.classrooms.serializers import LessonSerializer
from apps.utils.email_sender import resend_sendmail
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import render, redirect
from django.core.exceptions import ObjectDoesNotExist
from django.urls import reverse
from django.template.loader import render_to_string
from django.db.models import Count, Q, F

from django.contrib import messages
from django.http import FileResponse, JsonResponse
from django.views.generic.base import TemplateView
from apps.academy.models import Module, Section, StudentClassProfile, StudentInvite, Topics
from apps.classrooms.models import Assignment
from apps.pay.models import PartnerCommisions
from apps.student.serializers import (
    ApplicationSerializer,
    AssignmentSerializer,
    AssignmentSubmissionSerializer,
    ReportSerializer,
    StudentInviteSerializer,
    StudentSchoolProfileSerializer,
)
from .models import *
from sms import settings
from apps.authentication.models import User
from rest_framework.response import Response
from rest_framework.views import APIView, status
import base64


def get_go_to(request):
    return request.META["QUERY_STRING"]


def contextObj(request):
    data = {}
    data["platform"] = "academy"
    return data


class SchoolView(APIView):

    def get(self, request):
        school_profiles = StudentSchoolProfile.objects.filter(user=request.user,is_deleted = False)
        serialized_school_profiles = StudentSchoolProfileSerializer(school_profiles,many=True).data
        return Response({'status':'success','profiles':serialized_school_profiles},status=status.HTTP_200_OK)
    

class StudentCheck:

    def dispatch(self, request, *args, **kwargs):
        try:
            student = Student.objects.get(user=request.user)
        except ObjectDoesNotExist:
            messages.error(
                request,
                "You do not have student profile which is required to access the page you requested",
            )
            return PermissionDenied().dispatch(request)
        return super().dispatch(request, *args, **kwargs)


class CourseDetails( APIView):
    def get(self, request):
        html = "student/course_details.html"
        context = contextObj(request)
        try:
            next_session = Session.objects.filter(
                start_date__gt=datetime.today()
            ).order_by("-start_date")[0]
            context["next_session"] = next_session
        except Exception:
            pass

        course_id = request.GET.get("id")
        course = Courses.objects.get(id=course_id)
        student_course_applications = list(
            Applications.objects.filter(user=request.user, course=course)
        )
        modules = Modules.objects.filter(course=course)
        topics = Topics.objects.filter(module__course=course)
        student_pending_applications = list(
            Applications.objects.filter(user=request.user)
        )
        pending_application = list(
            filter(lambda x: x.status != "completed", student_pending_applications)
        )
        if pending_application:
            context["pending"] = pending_application

        else:
            student_pending_courses = list(
                StudentCourses.objects.filter(user=request.user)
            )
            pending_courses = list(
                filter(lambda x: x.status != "completed", student_pending_courses)
            )
            if pending_courses:
                context["pending"] = pending_courses

        context["course"] = course
        context["modules"] = modules
        context["topics"] = topics
        context["course_applications"] = student_course_applications
        context["in_progress"] = list(
            filter(lambda x: x.status != "completed", student_course_applications)
        )

        daysperweek = DaysPerWeek.objects.all()
        context["daysperweek"] = daysperweek
        try:
            context["title"] = f"{course.name} | algoridm Academy"
        except AttributeError:
            pass
        return render(request, html, context)


class FindCourse( APIView):
    def get(self, request):
        html = "student/courses.html"
        # courses_and_categories = requests.get('https://algoridmacademy.com/courses-categories-list').json()
        # courses = list(courses_and_categories['courses'])
        # categories = list(courses_and_categories['categories'])
        # for category in categories:
        #     category['pk']=category['id']
        #     try:
        #         Categories.objects.get(name = category['name'])
        #     except ObjectDoesNotExist:
        #         Categories.objects.get_or_create(**category)
        # for course in courses:
        #     try:
        #         Courses.objects.get(name = course['name'])
        #     except ObjectDoesNotExist:
        #         course['pk']=course['id']
        #         del course['categories']
        #         del course['levels']
        #         Courses.objects.get_or_create(**course)
        context = contextObj(request)

        courses = list(Courses.objects.all())
        context["courses"] = courses
        context["title"] = "Courses | algoridm Academy"

        return render(request, html, context)


class CategoryCourses( APIView):
    def get(self, request):
        html = "student/courses.html"
        category_id = request.GET.get("id")
        category = Categories.objects.get(id=category_id)
        context = contextObj(request)
        courses = list(Courses.objects.filter(categories__id=category_id))
        context["courses"] = courses
        context["category"] = category
        context["title"] = f"{category.name} Courses | algoridm Academy"
        return render(request, html, context)


class AddCourse(APIView):
    def get(self, request):
        html = "student/add_course.html"
        try:
            next_session = Session.objects.filter(
                start_date__gt=datetime.today()
            ).order_by("-start_date")[0]
        except Exception:
            messages.error(
                request,
                message="Ooops! We do not have an upcoming session yet. Kindly check back later or watch out for announcements",
            )
        context = contextObj(request)
        try:
            course_id = request.GET.get("id")
            course = Courses.objects.get(id=course_id)
        except ObjectDoesNotExist:
            messages.error(
                request, message="The course you are looking for does not exist"
            )

            return redirect("student_courses")
        if not course.is_foundation:

            context["next_session"] = next_session

            student_course_applications = list(
                Applications.objects.filter(user=request.user, course=course)
            )
            student_course_levels = []
            if student_course_applications:
                for application in student_course_applications:
                    student_course_levels.append(application.level)
            student_course_levels.sort(key=lambda x: x.number)
            context["course"] = course
            context["course_applications"] = student_course_applications
            context["in_progress"] = list(
                filter(lambda x: x.status != "completed", student_course_applications)
            )
            required_foundation_course = Courses.objects.filter(
                categories__in=course.categories.all(), is_foundation=True
            ).first()
            try:
                taken_foundation_course = Applications.objects.get(
                    course=required_foundation_course, status="completed"
                )
                context["foundation_course_taken"] = True
                context["foundation_course_required"] = True

            except ObjectDoesNotExist:
                context["foundation_course_required"] = True
                context["foundation_course_taken"] = False
                context["required_foundation_course"] = required_foundation_course
            if not required_foundation_course:
                context["foundation_course_required"] = False

            try:
                next_level = list(
                    Levels.objects.filter(number__gt=student_course_levels[0].number)
                )
            except IndexError:
                next_level = list(course.levels.all())

            next_level.sort(key=lambda x: x.number)
            try:
                context["next_level"] = next_level[0]

            except Exception:
                pass
            daysperweek = DaysPerWeek.objects.all()
            context["daysperweek"] = daysperweek
        context["course"] = course
        try:
            user_id = request.GET.get("ref_code")
            partner = User.objects.get(user_id=user_id)
            try:
                context["ref_code"] = user_id
            except Exception:
                pass
        except ObjectDoesNotExist:
            pass

        try:
            context["title"] = "Add course | algoridm Academy"
        except AttributeError:
            pass
        return render(request, html, context)

    def post(self, request):
        data = {}
        try:
            referral_code = str(request.POST["ref_code"]).strip()
        except Exception:
            referral_code = None
        user = request.user
        try:
            daysperweek = request.POST["days-per-week"]
            days = DaysPerWeek.objects.get(id=daysperweek)
        except Exception:
            data["error"] = True
            data["message"] = "Selected day is not found"
        try:
            level = request.POST["level"]
            level = Levels.objects.get(id=level)
        except Exception:
            data["error"] = True
            data["message"] = "Selected level is not found"
        try:
            course = request.POST["course"]
            course = Courses.objects.get(id=course)
        except Exception:
            data["error"] = True
            data["message"] = "Course not found"
        try:
            error_occured = data["error"]
            data["error"] = True
            message = f"Hi admin, a student is attempting to apply for {course.name} but <b> {data['message']} </b> occured"
            subject = f"A fatal error during application for {course.name}"

            EmailThread(
                EmailSender(
                    ["info.algoridm@gmail.com"],
                    settings.EMAIL_CREDENTIALS["academy"],
                    message,
                    message,
                    subject,
                )
            ).start()
            return Response(data)
        except KeyError:
            pass

        try:
            next_session = Session.objects.filter(
                start_date__gt=datetime.today()
            ).order_by("-start_date")[0]
        except Exception:
            data["error"] = True
            data["message"] = (
                "Ooops! We do not have an upcoming session yet. Kindly check back later or watch out for announcements"
            )
            context = {}
            context["user"] = user
            message = f"Hi admin, a student is attempting to apply for {course.name} but no upcoming session is available"
            subject = f"No upcoming session {course.name}"

            EmailThread(
                EmailSender(
                    ["info.algoridm@gmail.com"],
                    settings.EMAIL_CREDENTIALS["academy"],
                    message,
                    message,
                    subject,
                )
            ).start()
        try:
            application = Applications.objects.get(
                user=user, course=course, level=level
            )
        except ObjectDoesNotExist:

            application = Applications.objects.create(
                level=level, user=user, course=course, days=days, session=next_session
            )

        required_foundation_course = Courses.objects.filter(
            categories__in=course.categories.all(), is_foundation=True
        ).first()
        try:
            taken_foundation_course = Applications.objects.get(
                course=required_foundation_course, status="completed"
            )
        except ObjectDoesNotExist:
            foundation_course_application = Applications.objects.create(
                user=user,
                course=required_foundation_course,
                days=days,
                session=next_session,
                status="not started",
            )

        payment = Payment.objects.create(
            amount=next_session.tuition_fee,
            service="Academy",
            user=user,
            purpose=f"{application.course.name}, {calendar.month_name[application.session.start_date.month]} {application.session.start_date.year} Session",
        )
        application.payment = payment
        application.save()
        if user.referred_by:
            referral_code = user.referred_by
        if referral_code:
            # print(referral_code)
            try:
                partner = User.objects.get(user_id=referral_code)
                application.referred_by = partner
                application.save()
                try:
                    partner_commission = PartnerCommisions.objects.get(
                        user=partner, payment=payment
                    )

                except ObjectDoesNotExist:
                    partner_commission = PartnerCommisions.objects.create(
                        user=partner,
                        service="academy",
                        purpose="Course referral",
                        payment=payment,
                        amount=3000,
                    )
                    if user.referred_by:
                        pass
                    else:
                        user.referred_by = referral_code
                        user.save()
            except ObjectDoesNotExist:
                pass
        data["go_to"] = redirect("complete_payment", pay_id=payment.payment_id).url
        data["success"] = True
        data["message"] = (
            "Congratulations, your application was successful. <b> Proceed to make payment to save your spot </b>"
        )

        message = f"Hi admin, a student {user.get_full_name()} applied for {course.name} {days}"
        subject = f"New application - {course.name}"

        EmailThread(
            EmailSender(
                ["info.algoridm@gmail.com"],
                settings.EMAIL_CREDENTIALS["academy"],
                message,
                message,
                subject,
            )
        ).start()

        return Response(data)


class MyCourses( TemplateView):

    def get(self, request):
        html = "student/my_courses.html"
        context = contextObj(request)
        try:
            context["title"] = "My courses | Algoridm Academy"
        except AttributeError:
            pass
        students = StudentCourses.objects.filter(user=request.user).values()
        courses = []
        for student in students:
            course = Courses.objects.filter(id=student["course_id"]).values()[0]
            student["course"] = course
            # try:
            #     student['instructor'] = Instructors.objects.filter(
            #         id=course['id']).values()[0]
            # except IndexError:
            #     pass
            student["student_count"] = 1
            try:
                student["session"] = Session.objects.get(id=student["session_id"])
            except ObjectDoesNotExist:
                pass
            other_students = (
                StudentCourses.objects.filter(
                    course=student["course_id"], session=student["session_id"]
                )
                .exclude(user=request.user)
                .count()
            )
            student["student_count"] += other_students
        students = StudentCourses.objects.filter(user=request.user)

        context["courses"] = students

        return render(request, html, context)


class StudentApplications( TemplateView):

    def get(self, request):
        html = "student/my_applications.html"
        context = contextObj(request)
        try:
            context["title"] = "My Applications | Algoridm Academy"
        except AttributeError:
            pass
        applications = Applications.objects.filter(user=request.user).values()
        # courses = []
        # for application in applications:
        #     course = Courses.objects.filter(
        #         id=application['course_id']).values()[0]
        #     application['course'] = course
        #     try:
        #         application['instructor'] = Instructors.objects.filter(
        #             id=course['id']).values()[0]
        #     except IndexError:
        #         pass
        #     application['student_count'] = 1
        #     try:
        #         application['payment'] = Payment.objects.get(id=application['payment_id'])
        #     except ObjectDoesNotExist:
        #         pass
        #     try:
        #         application['session'] = Session.objects.get(id=application['session_id'])
        #     except ObjectDoesNotExist:
        #         pass
        #     other_students = Applications.objects.filter(
        #         course=application['course_id'], session=application['session_id']).exclude(user=request.user).count()
        #     application['student_count'] += other_students
        applications = Applications.objects.filter(user=request.user)

        context["applications"] = applications

        return render(request, html, context)


class StudentDashboard( StudentCheck, TemplateView):

    def get(self, request):
        html = "student/dashboard.html"
        context = contextObj(request)
        student_courses = StudentCourses.objects.filter(~Q(status="completed"))[:3]
        classrooms = []
        for course in student_courses:
            classrooms.append(course.classroom)
        context["title"] = "Home | Algoridm Academy"
        context["classrooms"] = classrooms
        return render(request, html, context)


class StudentClassrooms( TemplateView):

    def get(self, request):
        html = "student/classrooms.html"
        context = contextObj(request)
        student_courses = StudentCourses.objects.filter(
            ~Q(status="completed"), user=request.user
        )
        classrooms = []
        for course in student_courses:
            classrooms.append(course.classroom)
        context["title"] = "Classrooms | Algoridm Academy"
        context["classrooms"] = classrooms
        return render(request, html, context)





class MarkModuleCompletedView(APIView):
    permission_classes = ([IsAuthenticated])

    def post(self, request):
        try:
            school_id = request.data.get("school_id")
            module_id = request.data.get("module_id")
            school_class_id = request.data.get("school_class_id")

            if not school_id or not module_id:
                return Response(
                    {"status": "error", "error": "school id and module_id are required"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            profile  = StudentClassProfile.objects.get(
                user=request.user,
                school =school_id,
                school_class = school_class_id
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

            serialized_profile = StudentClassProfileSerializer(profile).data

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


class SchoolLessonListAPIView(APIView):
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




class MyScoreView( StudentCheck, TemplateView):

    def get(self, request):
        html = "student/scores.html"
        context = contextObj(request)
        term = Term.objects.get(is_current=True)
        scores = Score.objects.filter(term=term, student__user=request.user)
        context["scores"] = scores
        context["term"] = term
        context["title"] = "My scores | Algoridm Academy"

        return render(request, html, context)


def get_student(request):
    try:
        student = Student.objects.get(user=request.user)
    except ObjectDoesNotExist:
        student = False
    return student


class AttachReportToPin( APIView):
    permission_classes= ([IsAuthenticated])

    def put(self, request):
        try:
            pin = ReportPin.objects.get(pin=request.data['pin'])
        except ObjectDoesNotExist:
            return Response({'error':'Invalid PIN','status':'error'},status=status.HTTP_404_NOT_FOUND)
        try:
            report = Report.objects.get(id=request.data['report_id'],student_school_profile__campus=pin.campus)
        except ObjectDoesNotExist:
            return Response({'error':'Invalid Report','status':'error'},status=status.HTTP_404_NOT_FOUND)
        report.pin = pin
        pin.is_used = True
        pin.save()
        report.save()
        reports = ReportSerializer(Report.objects.filter(student_school_profile__student__user=request.user).order_by('school_class__index'),many=True).data
        return Response({'reports':reports,'status':'success'},status=status.HTTP_200_OK)

    

class SchoolReports(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        reports_qs = (
            Report.objects
            .filter(user=request.user)
            .annotate(
                scores_total=Count("scores", distinct=True),
                scores_published=Count(
                    "scores",
                    filter=Q(scores__is_published=True),
                    distinct=True,
                ),
            )
            .filter(scores_total=F("scores_published"))
        )

        serializer = ReportSerializer(reports_qs, many=True)

        return Response(
            {
                "status": "success",
                "reports": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

# class Report( StudentCheck, TemplateView):
#     def get(self, request, class_id, term_id):
#         html = "student/report.html"
#         context = contextObj(request)
#         student = get_student(request)
#         report_class = Class.objects.get(id=class_id)
#         term = Term.objects.get(id=term_id)
#         scores = Score.objects.filter(
#             term=term, student=student, school_class=class_id
#         )
#         context["scores"] = scores
#         context["term"] = term
#         context["class"] = report_class
#         return render(request, html, context)


class DownloadReport( StudentCheck, TemplateView):
    def get(self, request, class_id, term_id):
        html = "student/report.html"
        context = contextObj(request)
        student = get_student(request)
        report_class = Class.objects.get(id=class_id)
        term = Term.objects.get(id=term_id)
        scores = Score.objects.filter(
            term=term, student=student, school_class=class_id
        )
        context["scores"] = scores
        context["term"] = term
        context["class"] = report_class
        html = render_to_string(html, context, request)
        buffer = io.BytesIO(create_pdf(html))
        filename = f'{report_class.name}{term.name}'.replace(' ','')
        filename = f'{filename}.pdf'
        return FileResponse(buffer, as_attachment=True, filename=filename)



class StudentApplication( TemplateView):

    def get(self, request):
        html = "student/application.html"
        context = contextObj(request)
        try:
            application = Applications.objects.get(user=request.user, is_submitted=True)
            context["application"] = application
        except ObjectDoesNotExist:
            context["application"] = False
        context["title"] = "My Application | Algoridm Academy"
        return render(request, html, context)


class Apply( TemplateView):

    def get(self, request):
        template = "student/apply.html"
        context = contextObj(request)
        try:
            students = Student.objects.get(user=request.user)
            messages.warning(request, "You are already a student")
            return redirect("student_dashboard")
        except ObjectDoesNotExist:
            try:
                application = Applications.objects.get(
                    user=request.user,
                    is_submitted=True,
                    is_rejected=False,
                    is_admitted=False,
                )
                messages.warning(request, "You have a pending application")
                return redirect("student_application")
            except ObjectDoesNotExist:
                try:
                    payment = Payment.objects.get(
                        user=request.user,
                        purpose="Application processing fee",
                        amount=5000,
                        status='success',
                    )
                except ObjectDoesNotExist:
                    payment = Payment.objects.get_or_create(
                        user=request.user,
                        purpose="Application processing fee",
                        amount=5000,
                    )[0]
        context["sections"] = Section.objects.all().order_by("index")
        context["campuses"] = Campus.objects.all()
        context["payment"] = payment
        context["title"] = "Apply | Algoridm Academy"
        context["terms"] = Class.objects.all()
        context["session"] = Session.objects.filter(is_current=True)
        context["classes"] = Class.objects.all()
        return render(request, template, context)

    def post(self, request):
        context = contextObj(request)
        try:

            student = Student.objects.get(user=request.user)
            messages.warning(request, "You are already a student")
            return JsonResponse(
                {
                    "status": "danger",
                    "go_to": reverse("student_application"),
                    "message": "You are already a student",
                }
            )
        except ObjectDoesNotExist:
            try:
                application = Applications.objects.get(
                    user=request.user, is_submitted=True, is_rejected=False
                )
                messages.error(request, "You already have a pending application")
                return JsonResponse(
                    {
                        "status": "danger",
                        "go_to": reverse("student_application"),
                        "message": "Your application was not successful. No payment record was found",
                    }
                )
            except ObjectDoesNotExist:
                try:
                    payment = Payment.objects.get(
                        user=request.user,
                        purpose="Application processing fee",
                        amount=5000,
                        status='success',
                    )
                except ObjectDoesNotExist:
                    messages.error(
                        request,
                        "Your application was not successful. No payment record was found",
                    )
                    return JsonResponse(
                        {
                            "status": "danger",
                            "go_to": reverse("student_apply"),
                            "message": "Your application was not successful. No payment record was found",
                        }
                    )
            application_instance = ApplicationSerializer(data=request.POST)
            if application_instance.is_valid():
                application_instance.save(payment=payment, is_submitted=True)
                application = application_instance.instance
                passport_photograph = request.FILES["passport_photograph"]
                application.passport_photograph.save(
                    "passport_photograph." + passport_photograph.name.split(".")[-1],
                    passport_photograph,
                )
                last_report_card = request.FILES["last_report_card"]
                application.last_report_card.save(
                    "last_report_card." + last_report_card.name.split(".")[-1],
                    last_report_card,
                )
                application.save()
                messages.success(
                    request,
                    "Your application was successful. Check back to know your admission status",
                )
            else:
                return JsonResponse(
                    {"status": "danger", "message": str(application_instance.errors)}
                )
        return JsonResponse(
            {
                "status": "success",
                "go_to": reverse("student_application"),
                "message": "Your application was successful. Check back to know your admission status",
            }
        )


class IdCard( StudentCheck, TemplateView):
    def get(self, request):
        template = "student/id_card.html"
        context = contextObj(request)
        student = get_student(request)
        context["student"] = student
        # context['qr_code'] ="data:image/png;base64,"+ base64.b64encode(maker.make_qr_code_image(student.sidn,
        #                                               qr_code_options=QRCodeOptions(size='18', border=0, error_correction='L',
        #                                                                             image_format='png', )),).decode()

        qr = QRCode(
            error_correction=qrcode.constants.ERROR_CORRECT_H, border=0, box_size=100
        )
        qr.add_data(student.user.user_id)

        context["qr_code"] = (
            "data:image/png;base64,"
            + base64.b64encode(
                qr.make_image(
                    image_factory=StyledPilImage,
                    module_drawer=CircleModuleDrawer(),
                    eye_drawer=CircleModuleDrawer(),
                )._img._repr_png_()
            ).decode()
        )
        return render(request, template, context)


class StudentProfile(APIView):
    permission_classes=([IsAuthenticated])

    def get(self,request):
        student_profile = StudentSchoolProfile.objects.get(student__user= request.user,is_deleted = False) 
        serialized_student_profile = StudentSchoolProfileSerializer(student_profile).data
        return Response({'status':'success', 'profile': serialized_student_profile}, status= status.HTTP_200_OK)


    
class AssignmentAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school_id = request.GET.get('school_id')
        school_class_id = request.GET.get('school_class_id')
        try:
            assignment = Assignment.objects.get(id=request.GET.get('assignment_id'), school=school_id, school_class = school_class_id,)
            serializer = AssignmentSerializer(assignment,  context={"request": request}).data
            return Response({"status": "success", "assignment": serializer})
        except ObjectDoesNotExist:
            return Response({"status": "error", "error": "Assignment not found"}, status=status.HTTP_404_NOT_FOUND)
    
        except Exception as e:
            print(e)
            return Response({"status": "error", "error": "Couldn't fetch assignment"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SubmitAssignmentAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # term = Term.objects.get(is_current = True)
        # student_school_profile = StudentSchoolProfile.objects.get(student__user = request.user,is_deleted = False)
        try:
            # assignment = Assignment.objects.get(id=request.data['assignment_id'],)
            submission_serializer = AssignmentSubmissionSerializer(data= request.data,partial = True)
            if submission_serializer.is_valid():
                assignment_submission = submission_serializer.save(user=request.user)
                print(request.data)
                serializer = AssignmentSerializer(assignment_submission.assignment, context={'request':request})
                return Response({"status": "success", "assignment": serializer.data})
            else:
                return Response({"status": "error", "error": "Invalid data"}, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            print(e)
            return Response({"status": "error", "error": str(e)}, status=status.HTTP_404_NOT_FOUND)



class StudentInviteView(APIView):

    permission_classes = ([IsAuthenticated])

    def get(self, request):
        try:
            invitation = StudentInvite.objects.get(id=request.GET.get('invite_id'))
            serialized_invitation = StudentInviteSerializer(invitation,many=False).data
            return Response( {'invitation':serialized_invitation, 'status':'success',},status=status.HTTP_202_ACCEPTED)
        except ObjectDoesNotExist:
            return Response( {'error':'Invitation not found', 'status':'error',},status=status.HTTP_404_NOT_FOUND)


    def post(self, request):
        action = request.data['action']
        try:
            invitation = StudentInvite.objects.get(id=request.data['invite_id'],email = request.user.email,is_accepted=False,is_rejected=False,is_deleted = False)
        except ObjectDoesNotExist:
            return Response( {'error':'Invitation not found', 'status':'error',},status=status.HTTP_404_NOT_FOUND)

        if action == 'accept':
            invitation.is_accepted = True
            # teacher = Teacher.objects.get(user__email=invitation.email)
            try:
                StudentSchoolProfile.objects.get(user =request.user, school=invitation.school,is_deleted= False )
                return Response( {'error':'You are already a student of this school', 'status':'error',},status=status.HTTP_202_ACCEPTED)
            except ObjectDoesNotExist:
                school_profile = StudentSchoolProfile.objects.create(user = request.user, school=invitation.school )
                join_email_template = 'student/invitation_accepted_email.html'
                context = {}
                context['student'] = request.user       
                context['admin'] = invitation.school.user        
                context['url'] = f'{settings.HOST_URL}/business/school/{school_profile.school.id}/student/profile/{request.user.id}'
                message = render_to_string(join_email_template,context)
                subject= "Invitation Accepted - SchoolMummy"
                threading.Thread(target=resend_sendmail,args=(subject, [invitation.school.user.email], message,)).start()   

        elif action == 'reject':
            invitation.is_rejected = True
            join_email_template = 'student/invitation_rejected_email.html'
            context = {}
            context['student'] = UserSerializer(request.user).data       
            context['admin'] = invitation.school.user        
            message = render_to_string(join_email_template,context)
            subject= "Invitation Rejected - SchoolMummy"
            threading.Thread(target=resend_sendmail,args=(subject, [invitation.school.user.email], message,)).start()    
        invitation.save()
        return Response( {'status':'success','is_accepted':action=='accept'},status=status.HTTP_202_ACCEPTED)
    


class AssignmentsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school_id = request.GET.get('school_id')
        school_class_id = request.GET.get('school_class_id')
        assignments = Assignment.objects.filter(
            school=school_id, school_class = school_class_id,).order_by('due_date')
        serializer = AssignmentSerializer(assignments, many=True, context={'request':request}).data
        return Response({"status": "success", "assignments": serializer}, status=status.HTTP_200_OK)
    

