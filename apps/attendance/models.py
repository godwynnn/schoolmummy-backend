from django.db import models

from apps.academy.models import AcademicCycle, Campus, School, SchoolClass
from apps.authentication.models import User
from apps.utils.uuid_generator import generate_custom_id

class Attendance(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )
    
    user= models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    clock_in_date_time = models.DateTimeField(null=True)
    clock_out_date_time = models.DateTimeField(null=True)
    is_clocked_in = models.BooleanField(default=False)
    is_clocked_out = models.BooleanField(default=False)
    clock_in_source = models.CharField(max_length=50,default='',blank=True)
    status = models.CharField(max_length=200,default='',blank=True)
    absence_reason = models.CharField(max_length=200,default='',blank=True)
    campus = models.ForeignKey(Campus,on_delete=models.SET_NULL,blank=False,default=None,null=True)
    school = models.ForeignKey(School,on_delete=models.CASCADE,blank=False,default=None,null=True)
    school_class = models.ForeignKey(SchoolClass,on_delete=models.CASCADE,blank=False,default=None,null=True)
    academic_cycle = models.ForeignKey(AcademicCycle,on_delete=models.CASCADE,blank=False,default=None,null=True)

    def __str__(self) -> str:
        return f'{self.user.get_full_name()} {self.clock_in_date_time}'

    class Meta:
        
        db_table = 'attendances'



class Event(models.Model):
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )

    title = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    start_date_time = models.DateTimeField()
    end_date_time = models.DateTimeField(null=True, blank=True)

    campus = models.ForeignKey(Campus, on_delete=models.SET_NULL, null=True, blank=True)
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True)
    organizer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='organized_events')
    attendances = models.ManyToManyField(Attendance, blank=True, related_name='events')
    capacity = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.title

    class Meta:
        db_table = 'events'


class AttendanceDay(models.Model):
    """
    Groups all Attendance records that belong to the same calendar day.
    """
    id = models.CharField(
        primary_key=True,
        max_length=50,
        default=generate_custom_id,
        editable=False,
    )

    date = models.DateField()
    attendances = models.ManyToManyField('Attendance', related_name='attendance_days', blank=True)
    campus = models.ForeignKey(Campus, on_delete=models.SET_NULL, null=True, blank=True)
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'attendance_days'
        unique_together = ('date', 'campus', 'school')

    def __str__(self) -> str:
        campus_name = self.campus.name if self.campus else "No campus"
        return f'{self.date} — {campus_name}'

    def attendance_count(self) -> int:
        return self.attendances.count()

    def add_attendance(self, attendance: 'Attendance'):
        """
        Safely add an Attendance to this AttendanceDay.
        Validates the attendance has a clock-in date and that it matches this day's date.
        """
        if not attendance.clock_in_date_time:
            raise ValueError("Attendance must have a clock_in_date_time to be added to an AttendanceDay.")
        if attendance.clock_in_date_time.date() != self.date:
            raise ValueError("Attendance clock_in_date_time does not match AttendanceDay.date.")
        self.attendances.add(attendance)