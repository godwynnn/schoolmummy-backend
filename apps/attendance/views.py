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
from apps.academy.models import Campus, School
from django.template.loader import render_to_string
from django.contrib.auth.decorators import login_required
from rest_framework.views import APIView, status
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from apps.attendance.serializer import AttendanceSerializer
from .models import AttendanceDay, Attendance, Event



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



class CampusAttendancesView(APIView):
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
            campus__isnull=True,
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


