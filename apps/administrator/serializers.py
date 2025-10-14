from rest_framework import serializers

from apps.academy.models import Campus, SchoolClass, School, Section, Session, Subject, Term
from apps.account.models import Plan
from apps.authentication.models import User
from apps.authentication.serializers import UserSerializer
from apps.instructor.models import JoinRequest, Teacher, TeacherCampusProfile, TeacherClassProfile, TeacherSchoolProfile
from apps.student.models import Report, ReportPin, Score, Student, StudentSchoolProfile
from django.core.exceptions import ObjectDoesNotExist



class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user,many=False).data
        return representation
    

class TeacherSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherSchoolProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user,many=False).data
        return representation
    

# class TeacherInviteSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = TeacherInvite
#         fields = '__all__'

#     def to_representation(self, instance):
#         representation = super().to_representation(instance)
#         representation['user'] = UserSerializer(instance.user,many=False).data
#         return representation

class ReportPinSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportPin
        fields = '__all__'


class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = (UserSerializer(instance.user,many=False).data)
        plans = Plan.objects.filter(user=instance.user).order_by('date_time_added')
        plan=False
        if plans:
            plan = plans.last()
            plan = PlanSerializer(plan,many=False).data
        representation['plan'] = plan
        representation['campuses'] = CampusSerializer(Campus.objects.filter(school= instance.id),many=True).data
        representation['teacherProfiles'] = TeacherSchoolProfileSerializer(TeacherSchoolProfile.objects.filter(school= instance.id,is_deleted=False),many=True).data
        representation['sections'] = SectionSerializer(instance.sections,many=True).data
        representation['students'] = StudentSchoolProfileSerializer(StudentSchoolProfile.objects.filter(school=instance.id, is_deleted = False),many=True).data
        for campus in representation['campuses']:
            campus['students'] = StudentSchoolProfileSerializer(StudentSchoolProfile.objects.filter(campus__school=instance.id,campus=campus['id'], is_deleted=False),many=True).data

        return representation
    

class TeacherInviteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        return representation
    
class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = '__all__'



class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = '__all__'
        
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation = representation
        try:
            representation['current_class'] = ClassSerializer(Class.objects.get(id= representation['current_class']),many=False).data
        except Exception:
            pass
        try:
            representation['user'] =UserSerializer(User.objects.get(id= instance.user),many=False).data
        except Exception:
            pass
        return representation

class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['teachers'] = TeacherSchoolProfileSerializer(TeacherSchoolProfile.objects.filter(campuses= instance.id,is_deleted= False),many=True).data
        representation['sections'] = SectionSerializer(instance.sections,many=True).data

        return representation
    

class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'
        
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
        representation['students'] =StudentSerializer(Student.objects.filter(campus=instance.campus.id,current_class=instance.campus_class.id),many=True).data

        return representation
    

class TeacherCampusProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherCampusProfile
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['class_profiles'] = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(campus = instance.campus.id,is_deleted=False,user=instance.user),many=True).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.school,many=False).data
        representation['user'] = UserSerializer(instance.user,many=False).data
        representation['students'] =StudentSerializer(Student.objects.filter(campus=instance.campus.id),many=True).data
        if instance.is_admin:
            teacher_users = []
            campus_teachers = TeacherCampusProfile.objects.filter(campus= instance.campus.id,is_deleted= False)
            for profile in campus_teachers:
                user = UserSerializer(profile.user).data
                user['id']=profile.id
                teacher_users.append(user)
            representation['teachers'] = UserSerializer(teacher_users,many=True).data
        return representation


class StudentSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentSchoolProfile
        fields = '__all__'
    
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['student'] = StudentSerializer(instance.student,many=False).data
        representation['campus'] = CampusSerializer(instance.campus,many=False).data
        representation['user'] = UserSerializer(instance.student.user,many=False).data
        representation['current_class'] = ClassSerializer(instance.current_class,many=False).data if instance.current_class else None
        return representation


class ScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Score
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['subject'] = SubjectSerializer(instance.subject,many=False).data
        representation['student'] = StudentSchoolProfileSerializer(instance.student_school_profile,many=False).data if instance.student_school_profile else None
        representation['student_class'] = ClassSerializer(instance.student_class,many=False).data if instance.student_class else None
        representation['academic_cycle'] = TermSerializer(instance.academic_cycle,many=False).data if instance.academic_cycle else None
        user = User.objects.get(id=instance.student_school_profile.student.user.id) if instance.student_school_profile else None
        representation['first_name']=user.first_name
        representation['last_name'] = user.last_name
        return representation
    
class ClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = SchoolClass
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        # try:
        #     representation['section'] = SectionSerializer(Section.objects.get(id= instance.section.id),many=False).data
        # except Exception:
        #     return representation
        return representation

class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = '__all__'



class TeacherCampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherCampusProfile
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['campus'] = CampusSerializer(Campus.objects.get(id= instance.campus.id,is_deleted=False),many=False).data
        representation['class_profiles'] = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(campus= instance.campus.id,
                                                                                                            user=instance.user,is_deleted=False),many=True).data
        return representation
    
class TeacherSchoolProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeacherSchoolProfile
        fields = '__all__'


    def to_representation(self, instance):
        plans = Plan.objects.filter(user=instance.school.user).order_by('date_time_added')
        plan=False
        if plans:
            plan = plans.last()
            plan = PlanSerializer(plan,many=False).data
        representation = super().to_representation(instance)
        # representation['school'] = SchoolSerializer(School.objects.get(id=instance.school.id),many=False).data
        campus_profiles = TeacherCampusProfile.objects.filter(user=instance.user,school=instance.school.id,is_deleted= False)
        representation['campus_profiles'] = TeacherCampusSerializer(campus_profiles,many=True).data
        representation['class_profiles'] = TeacherClassProfileSerializer(TeacherClassProfile.objects.filter(school=instance.school.id,
                                                                                                     user=instance.user,is_deleted=False),
                                                                  many=True).data
        subjects = []
        representation['plan'] = plan
        representation['user'] =UserSerializer(instance.user,many=False).data
        # representation['teacher'] =TeacherSerializer(instance.user,many=False).data
        for teacher_class in representation['class_profiles']:
            for subject in teacher_class['subjects']:
                if subject['name'] not in subjects:
                    subjects.append(subject['name'])
        representation['subjects'] = subjects
        return representation


class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = '__all__'


class TermSerializer(serializers.ModelSerializer):
    class Meta:
        model = Term
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['session'] = SessionSerializer(instance.session,many=False).data
        return representation

class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['scores'] = ScoreSerializer(instance.scores,many=True).data
        representation['student_school_profile'] = StudentSchoolProfileSerializer(instance.student_school_profile,many=False).data
        representation['class'] = ClassSerializer(instance.student_class,many=False).data
        representation['campus'] = CampusSerializer(instance.student_school_profile.campus,many=False).data
        representation['school'] = SchoolSerializer(instance.student_school_profile.campus.school,many=False).data
        representation['academic_cycle'] = TermSerializer(instance.academic_cycle,many=False).data
        representation['str'] = f'{instance.student_class.section.name} {instance.student_class.index}  {instance.academic_cycle.name}'
        return representation
    
    
class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        try:
            representation['user'] = UserSerializer(instance.user,many=False).data
        except ObjectDoesNotExist:
            pass
        representation['subjects'] = SubjectSerializer(instance.subjects,many=True).data
        return representation
    

class JoinRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = JoinRequest
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        user = User.objects.get(id=instance.user)
        representation['first_name']=user.first_name
        representation['last_name'] = user.last_name
        representation['school'] = (SchoolSerializer(School.objects.get(id=instance.school.id),many=False).data)
        return representation
    

