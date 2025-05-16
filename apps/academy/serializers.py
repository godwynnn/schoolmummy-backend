from rest_framework import serializers

from apps.academy.models import Attendance, Campus, Class, School, Section, Subject, Term
from apps.authentication.models import User
from apps.authentication.serializers import UserSerializer
from apps.instructor.models import Teacher, TeacherCampusProfile, TeacherClassProfile, TeacherSchoolProfile
from apps.student.models import Score, Student
from apps.student.serializers import StudentSerializer


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Score
        fields = '__all__'

class AttendanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = '__all__'


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'


class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = '__all__'


class TermSerializer(serializers.ModelSerializer):
    class Meta:
        model = Term
        fields = '__all__'



class TeacherCampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherCampusProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['campus'] = CampusSerializer(Campus.objects.get(id= instance.campus.id,),many=False).data
        representation['classes'] = CampusSerializer(Campus.objects.get(id= instance.campus.id,),many=False).data
        return representation


class ClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = Class
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        try:
            representation['section'] = SectionSerializer(Section.objects.get(id= instance.section.id),many=False).data
        except Exception:
            return representation
        return representation
    
class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['students'] = StudentSerializer(Student.objects.filter(campus= instance.id),many=True).data
        representation['teachers'] = TeacherSerializer(TeacherSchoolProfile.objects.filter(campuses= instance.id,is_deleted= False),many=True).data
        representation['sections'] = SectionSerializer(instance.sections,many=True).data

        return representation
    


        
class TeacherClassProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherClassProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['class'] = ClassSerializer(instance.campus_class,many=False).data
        # classes = []
        # for campus in campus_profile:
        #     for teacher_class in campus.classes.all():
        #         if not teacher_class in classes:
        #             classes.append(teacher_class)
        representation['subjects'] = SubjectSerializer(instance.subjects,many=True).data
        return representation
    


class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherSchoolProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        user = User.objects.get(id=instance.teacher.user.id)
        representation['first_name'] = user.first_name
        representation['last_name'] = user.last_name
        representation['gender'] = user.gender
        representation['email'] = user.email
        campus_profile = TeacherCampusProfile.objects.filter(teacher=instance.teacher.id,school=instance.school.id,is_deleted= False)
        representation['campuses'] = TeacherCampusSerializer(campus_profile,many=True).data
        representation['classes'] = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(school=instance.school.id,teacher=instance.teacher.id,is_deleted=False),
                                                                  many=True).data
        subjects = []
        for teacher_class in representation['classes']:
            for subject in teacher_class['subjects']:
                if subject['name'] not in subjects:
                    subjects.append(subject['name'])
        representation['subjects'] = subjects
        return representation
    


class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['campuses'] = CampusSerializer(Campus.objects.filter(school= instance.id),many=True).data
        representation['teachers'] = TeacherSerializer(TeacherSchoolProfile.objects.filter(school= instance.id,is_deleted=False),many=True).data
        representation['sections'] = SectionSerializer(instance.sections,many=True).data
        representation['students'] = StudentSerializer(Student.objects.filter(campus__school=instance.id),many=True).data

        for campus in representation['campuses']:
            campus['students'] = StudentSerializer(Student.objects.filter(campus=campus['id']),many=True).data

        return representation




