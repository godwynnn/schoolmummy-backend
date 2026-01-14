from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views as aviews


urlpatterns = [
    # path('mark', aviews.SmartMarkAttendance.as_view(), name='smart_mark_attendance'),

    path('event', aviews.EventAttendanceView.as_view()),
    path('campus', aviews.MarkCampusAttendancesView.as_view()),
    path('school', aviews.SchoolAttendancesView.as_view()),
    path('class', aviews.MarkStudentAttendancesView.as_view()),
    path('user', aviews.UserAttendanceView.as_view()),
    path('dashboard', aviews.Dashboard.as_view(), name='attendance_dashboard'),
    path('campus-qrcode', aviews.CampusQRCode.as_view(), name='campus_qrcode'),
    path('campus-qrcode/download', aviews.DownloadCampusQRCode.as_view(), name='download_campus_qrcode'),

    path('', aviews.Dashboard.as_view(), name='attendance_dashboard'),
    path('records', aviews.Records.as_view(), name='attendance_records'),
    path('record', aviews.Record.as_view(), name='attendance_record'),
    path('record/download', aviews.DownloadRecord.as_view(), name='download_attendance_record'),


] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
 
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)