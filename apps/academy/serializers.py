from rest_framework import serializers

from apps.academy.models import Attendance, Campus, School
from apps.student.models import Score


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Score
        fields = '__all__'

class AttendanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = '__all__'


class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'

class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'