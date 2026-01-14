import base64
import datetime
import io
import math
import os
from os.path import normpath
from django.http import FileResponse, JsonResponse
from django.urls import reverse
from django.shortcuts import render
from pytz import utc
from rest_framework.response import Response
from rest_framework.views import APIView, status
from django.core.exceptions import ObjectDoesNotExist
from apps.academy.models import AcademicCycle, Campus, School, StudentClassProfile
from django.template.loader import render_to_string
from django.contrib.auth.decorators import login_required
from rest_framework.views import APIView, status
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from apps.attendance.serializer import AttendanceSerializer
from .models import AttendanceDay, Attendance, Event
from django.core.paginator import Paginator
from django.utils.dateparse import parse_date
from django.shortcuts import get_object_or_404


def get_qrcode(code,filename):

        # context['qr_code'] ="data:image/png;base64,"+ base64.b64encode(maker.make_qr_code_image(student.sidn,
        #                                               qr_code_options=QRCodeOptions(size='18', border=0, error_correction='L',
        #                                                                             image_format='png', )),).decode()
        
        qr = QRCode(
            error_correction=qrcode.constants.ERROR_CORRECT_H, border=0, box_size=100
        )
        qr.add_data(code)
        qrcode_image_path = qr.make_image(
                    image_factory=StyledPilImage,
                    module_drawer=CircleModuleDrawer(),
                    eye_drawer=CircleModuleDrawer(),
                )._img
        qrcode_bytes = qrcode_image_path._repr_png_()
        qrc_image = Image.open(io.BytesIO(qrcode_bytes))
        filename = f'{filename}.png'
        image_path =normpath(os.path.join('media\\qrcodes\\', filename))
        # print(image_path)
        qrc_image.save(image_path)
        base64_qrcode =  "data:image/png;base64," + base64.b64encode(
                qrcode_bytes
            ).decode()

        return (image_path,base64_qrcode)


def contextObj(request):
    data = {}   
    return data


@login_required
def get_attendances(request,date,status,campus):
    if not date:
        date = datetime.datetime.now(utc).date()
    else:
        date = datetime.datetime.strptime(date,'%Y-%m-%d').date()
    attendances = list(Attendance.objects.filter(clock_in_date_time__date = date))
    for attendance in attendances:
        user = attendance.user
        try:
            user_profile = Profile.objects.get(user=user)
            if status =='all':
                pass
            elif status not in user_profile.get_status():
                if attendance in attendances:
                    attendances.remove(attendance)
            if campus =='all':
                pass
            elif int(campus) != user_profile.get_campus().pk:
                if attendance in attendances:
                    attendances.remove(attendance)
        except ObjectDoesNotExist:
            continue
    return attendances



class SmartMarkAttendance(APIView):

    def get(self,request):
        context = contextObj(request)
        lat1 = request.GET.get('lat')
        lon1 = request.GET.get('long')
        print(lat1,lon1)
        profile = get_profile(request.user)
        lon2 = profile.campus.longitude
        lat2 = profile.campus.latitude
        radlat1 = math.pi * lat1 / 180
        radlat2 = math.pi * lat2 / 180
        theta = lon1 - lon2
        radtheta = math.PI * theta / 180
        dist = math.sin(radlat1) * math.sin(radlat2) + math.cos(radlat1) * math.cos(radlat2) * math.cos(radtheta)
        if dist > 1:
            dist = 1
        dist = math.acos(dist)
        dist = dist * 180 / math.pi
        dist = dist * 60 * 1.1515
        dist = dist * 1.609344 
        if dist * 1000 > 20:
            print(dist * 1000)
            message = "You are outside allowed scan area."
            message_status = 'error'
        else:
            print(dist * 1000)
            message_status = 'success'
            message = 'Attendance recorded'
        return JsonResponse(data={'message':message,'status':message_status})





class UserAttendanceView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self,request):
        # campus_id = request.data['campus_id']
        attendances =AttendanceSerializer(Attendance.objects.filter(user=request.user),many=True).data
        return Response({'status':'success','attendances':attendances})
    

def get_today_attendance(user, *, campus_id=None, school_id=None):
    today = timezone.now().date()

    filters = {
        "user": user,
        "clock_in_date_time__date": today,
    }

    if campus_id:
        filters["campus"] = campus_id
        filters["school__isnull"] = True
    else:
        filters["school"] = school_id
        filters["campus__isnull"] = True

    return Attendance.objects.filter(**filters).first()



class MarkCampusAttendancesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        campus_id = request.GET.get("campus_id")

        if not campus_id:
            return Response(
                {"status": "error", "error": "campus_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        attendances = Attendance.objects.filter(
            user=request.user,
            campus_id=campus_id,
            school__isnull=True,
        ).order_by("-clock_in_date_time")

        serializer = AttendanceSerializer(attendances, many=True)

        return Response(
            {"status": "success", "attendances": serializer.data},
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        campus_id = request.data.get("campus_id")

        if not campus_id:
            return Response(
                {"status": "error", "error": "campus_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()
        attendance = get_today_attendance(
            request.user, campus_id=campus_id
        )

        if attendance:
            if attendance.is_clocked_out:
                return Response(
                    {"status": "error", "error": "You already clocked out today"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            attendance.clock_out_date_time = now
            attendance.is_clocked_out = True
            attendance.save()
            message = "You clocked out successfully"
        else:
            campus = Campus.objects.get(id=campus_id)
            attendance = Attendance.objects.create(
                user=request.user,
                campus=campus,
                school=None,
                clock_in_date_time=now,
                is_clocked_in=True,
                is_clocked_out=False,
            )
            message = "You clocked in successfully"

        attendances = Attendance.objects.filter(
            user=request.user,
            campus_id=campus_id,
            school__isnull=True,
        ).order_by("-clock_in_date_time")

        serializer = AttendanceSerializer(attendances, many=True)

        return Response(
            {
                "status": "success",
                "message": message,
                "attendances": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class SchoolAttendancesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school_id = request.GET.get("school_id")

        if not school_id:
            return Response(
                {"status": "error", "error": "school_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        attendances = Attendance.objects.filter(
            user=request.user,
            school=school_id,
        ).order_by("-clock_in_date_time")

        serializer = AttendanceSerializer(attendances, many=True)

        return Response(
            {"status": "success", "attendances": serializer.data},
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        school_id = request.data.get("school_id")

        if not school_id:
            return Response(
                {"status": "error", "error": "school_id is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        now = timezone.now()
        attendance = get_today_attendance(
            request.user, school_id=school_id
        )

        if attendance:
            if attendance.is_clocked_out:
                return Response(
                    {"status": "error", "error": "You already clocked out today"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            attendance.clock_out_date_time = now
            attendance.is_clocked_out = True
            attendance.save()
            message = "You clocked out successfully"
        else:
            school = School.objects.get(id=school_id)
            attendance = Attendance.objects.create(
                user=request.user,
                school=school,
                campus=None,
                clock_in_date_time=now,
                is_clocked_in=True,
                is_clocked_out=False,
            )
            message = "You clocked in successfully"

        attendances = Attendance.objects.filter(
            user=request.user,
            school_id=school_id,
            campus__isnull=True,
        ).order_by("-clock_in_date_time")

        serializer = AttendanceSerializer(attendances, many=True)

        return Response(
            {
                "status": "success",
                "message": message,
                "attendances": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class EventAttendanceView(APIView):
    permission_classes = ([IsAuthenticated])

    def get(self, request):
        event_id = request.GET.get('event_id')
        try:
            event = Event.objects.get(id=event_id)
        except (Event.DoesNotExist, ValueError, TypeError):
            return Response({'status': 'error', 'error': 'Invalid event id'}, status=status.HTTP_400_BAD_REQUEST)
        attendances = AttendanceSerializer(event.attendances, many=True).data
        return Response({'status': 'success', 'attendances': attendances})

    def post(self, request): 
        event_id = request.data.get('event_id')
        try:
            event = Event.objects.get(id=event_id)
        except (Event.DoesNotExist, ValueError, TypeError):
            return Response({'status': 'error', 'error': 'Invalid event id'}, status=status.HTTP_400_BAD_REQUEST)

        today = datetime.datetime.now(utc).date()
        # look up attendance via the Event -> Attendance M2M
        attendance = event.attendances.filter(user=request.user, clock_in_date_time__date=today).first()

        if attendance:
            if attendance.is_clocked_out:
                return Response({'status': 'error', 'error': 'You already clocked out'}, status=status.HTTP_200_OK)
            attendance.clock_out_date_time = datetime.datetime.now(utc)
            attendance.is_clocked_out = True
            attendance.save()
            message = 'You Clocked Out successfully'
        else:
            attendance = Attendance.objects.create(
                user=request.user,
                clock_in_date_time=datetime.datetime.now(utc),
                is_clocked_in=True,
            )
            # associate the new attendance with the event (M2M)
            event.attendances.add(attendance)
            message = 'You Clocked In successfully'
            try:
                day_date = today
                attendance_day, _ = AttendanceDay.objects.get_or_create(date=day_date)
                attendance_day.attendances.add(attendance)
            except Exception:
                pass

        attendances = AttendanceSerializer(event.attendances.all(), many=True).data
        return Response({'status': 'success', 'attendances': attendances, 'message': message})


class Records(APIView):

    def get(self,request):
        template = 'attendance/records.html'
        context = contextObj(request)        
        context['title'] = 'Attendance report'
        context['campuses'] = Campus.objects.all()
        return render(request,template,context)


class Dashboard(APIView):

    def get(self,request):
        clocked_out = False   
        clocked_in = False

        template = 'attendance/dashboard.html'
        try:
            today_attendance = Attendance.objects.get(user=request.user,clock_in_date_time__date = datetime.datetime.now(utc).date())
            clocked_in = True
            if today_attendance.is_clocked_out:
                clocked_out = True
            else:
                clocked_out = False
        except ObjectDoesNotExist:
            pass

        context = contextObj(request)
        context['clocked_in'] = clocked_in
        context['clocked_out'] = clocked_out
        context['title'] = 'Attendance dashboard'
        return render(request,template,context)


class Record(APIView):

    def get(self,request):
        date = request.GET.get('date')
        status = request.GET.get('profile','all')
        campus = request.GET.get('campus','all')
        # print(profile)
        # print(f'dat is {date}')
        attendances = get_attendances(request, date,status,campus)
        date = date or datetime.datetime.now(utc).date()
        attendance_obj = {'attendances':attendances,'day':date}
        template = 'attendance/record_template.html'
        context = contextObj(request)
        context['attendances'] = attendance_obj
        context['download_url'] = f"{reverse('download_attendance_record')}?date={date}&status={status}&campus={campus}"
        html = render_to_string(template,context,request)
        return JsonResponse(data={'html':html})


class DownloadRecord( APIView):
    def get(self, request):
        context = contextObj(request)
        date = request.GET.get('date')
        status = request.GET.get('profile')
        campus = request.GET.get('campus')
        attendances = get_attendances(request, date,status,campus)
        school = get_profile(request.user)
        context['school'] = school
        attendance_obj = {'attendances':attendances,'day':date}
        template = 'attendance/record_download.html'
        context['attendances'] = attendance_obj
        html = render_to_string(template, context, request)
        buffer = io.BytesIO(create_pdf(html))
        filename = f'{date}-Attendance'.replace(' ','')
        filename = f'{filename}.pdf'
        # file_bytes =
        # with open(filename,'wb') as pdf_file:
        #     pdf_file.write(buffer.getbuffer())
        return FileResponse(buffer, as_attachment=True, filename=filename)



class CampusQRCode( APIView):
    def get(self, request):
        template = "attendance/campus_qrcode.html"
        context = contextObj(request)
        profile = get_profile(request.user)
        school = profile.campus.school
        context['school'] = school
        # context['qr_code'] ="data:image/png;base64,"+ base64.b64encode(maker.make_qr_code_image(student.sidn,
        #                                               qr_code_options=QRCodeOptions(size='18', border=0, error_correction='L',
        #                                                                             image_format='png', )),).decode()

        context["qr_code"] = get_qrcode(profile.campus.campus_id,profile.campus.school.name.replace(' ',''))[1]
        return render(request, template, context)



class DownloadCampusQRCode( APIView):
    def get(self, request):
        template = 'attendance/campus_qrcode_pdf_template.html'
        context = contextObj(request)
        profile = get_profile(request.user)
        qr_code = get_qrcode(profile.campus.campus_id,profile.campus.school.name.replace(' ',''))
        context['qr_code'] = qr_code[0]
        context['school'] = profile.campus.school
        html = render_to_string(template, context, request)
        # html_path =f'{profile.campus.school.name.replace(' ','')}.html' 
        # with open(html_path,'w') as campus_html:
        #     campus_html.write(html)
        # with open(html_path,'r') as html:
        buffer = io.BytesIO(create_pdf(html))
        filename = f'{profile.campus.name}QRCode'.replace(' ','')
        filename = f'{filename}.pdf'
        # file_bytes =
        # with open(filename,'wb') as pdf_file:
        #     pdf_file.write(buffer.getbuffer())
        return FileResponse(buffer, as_attachment=True, filename=filename)



class MarkStudentAttendancesView(APIView):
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
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ----------------------------------
        # Validate school
        # ----------------------------------
        try:
            school = School.objects.get(id=school_id)
        except School.DoesNotExist:
            return Response(
                {"error": "School not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # ----------------------------------
        # Base queryset (FIXED)
        # ----------------------------------
        queryset = Attendance.objects.filter(
            school_id=school_id
        )

        if school_class_id:
            queryset = queryset.filter(
                school_class_id=school_class_id
            )

        queryset = queryset.select_related(
            "user", "campus"
        ).order_by("-clock_in_date_time")

        # ----------------------------------
        # Date filters
        # ----------------------------------
        if start_date:
            queryset = queryset.filter(
                clock_in_date_time__date__gte=parse_date(start_date)
            )

        if end_date:
            queryset = queryset.filter(
                clock_in_date_time__date__lte=parse_date(end_date)
            )

        # ----------------------------------
        # Campus filter (SAFE)
        # ----------------------------------
        if campus_id and campus_id not in ["null", "undefined", ""]:
            queryset = queryset.filter(campus_id=campus_id)

        # ----------------------------------
        # Pagination
        # ----------------------------------
        paginator = Paginator(queryset, self.PAGE_SIZE)
        page = paginator.get_page(page_number)

        serializer = AttendanceSerializer(page.object_list, many=True)

        return Response(
            {
                "status": "success",
                "attendances": serializer.data,
                "pagination": {
                    "current_page": page.number,
                    "total_pages": paginator.num_pages,
                    "page_size": self.PAGE_SIZE,
                    "total_items": paginator.count,
                    "has_next": page.has_next(),
                    "has_previous": page.has_previous(),
                },
            },
            status=status.HTTP_200_OK,
        )
        
    def post(self, request):
        now = timezone.now()
        qr_payload = request.data.get("qr_payload")
        school_class_id = request.data.get("school_class")
        status_value = request.data.get("status")
        absence_reason = request.data.get("absence_reason")

        # ----------------------------------
        # Resolve identifiers (QR OR manual)
        # ----------------------------------
        if qr_payload:
            try:
                user_public_id, school_id, campus_id = qr_payload.split("-")
            except ValueError:
                return Response(
                    {"status": "error", "error": "Invalid QR code format"},
                    status=400,
                )
            if campus_id in ["undefined", "", "null"]:
                campus_id = None
        else:
            user_public_id = request.data.get("user")
            school_id = request.data.get("school")
            campus_id = request.data.get("campus")
            if not user_public_id or not school_id:
                return Response(
                    {"status": "error", "error": "user and school are required when QR code is not used"},
                    status=400,
                )
            if campus_id in ["undefined", "", "null"]:
                campus_id = None

        if not school_class_id:
            return Response(
                {"status": "error", "error": "school_class is required"},
                status=400,
            )

        # ----------------------------------
        # Resolve student
        # ----------------------------------
        student_class_profile = get_object_or_404(
            StudentClassProfile,
            user__public_id=user_public_id,
            school_id=school_id,
            school_class_id=school_class_id,
        )
        student_user = student_class_profile.user

        # ----------------------------------
        # Attendance logic
        # ----------------------------------
        attendance = get_today_attendance(student_user, school_id=school_id)

        min_clockout_interval = datetime.timedelta(minutes=5)  # prevent accidental immediate clock-out

        if attendance:
            if attendance.is_clocked_out:
                return Response(
                    {"status": "error", "error": "Student already clocked out today"},
                    status=400,
                )

            # If clock-in was very recent, reject as duplicate scan
            if now - attendance.clock_in_date_time < min_clockout_interval:
                return Response(
                    {"status": "error", "error": "Student already clocked in recently"},
                    status=400,
                )

            # Otherwise, clock out
            attendance.clock_out_date_time = now
            attendance.is_clocked_out = True
            attendance.save(update_fields=["clock_out_date_time", "is_clocked_out"])
            message = "Clocked out successfully"

        else:
            # Clock-in
            try:
                academic_cycle = AcademicCycle.objects.get(session__school=school_id, is_current=True)
            except ObjectDoesNotExist:
                academic_cycle = None

            attendance = Attendance.objects.create(
                user=student_user,
                academic_cycle=academic_cycle,
                campus_id=campus_id,
                school_id=school_id,
                school_class_id=school_class_id,
                status=status_value,
                absence_reason=absence_reason,
                clock_in_date_time=now,
                is_clocked_in=True,
                is_clocked_out=False,
            )
            message = "Clocked in successfully"

        # ----------------------------------
        # Serialize response ONLY
        # ----------------------------------
        attendances = Attendance.objects.filter(
            school_id=school_id,
            school_class_id=school_class_id,
            academic_cycle = academic_cycle
        ).order_by("-clock_in_date_time")

        serializer = AttendanceSerializer(attendances, many=True)

        return Response(
            {
                "status": "success",
                "message": message,
                "attendances": serializer.data,
            },
            status=200,
        )
