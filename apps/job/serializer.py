from rest_framework import serializers

from apps.academy.models import Campus, School, Subject
from apps.account.models import ProfessionalProfile
from apps.authentication.serializers import UserSerializer
from apps.job.models import Job, JobApplication
from django.core.exceptions import ObjectDoesNotExist


class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = (UserSerializer(instance.user,many=False).data)
        return representation


class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'
        
    def to_representation(self, instance):
        representation = super().to_representation(instance)
        return representation




class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = (UserSerializer(instance.user,many=False).data)
        return representation
    

class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        return representation
    

    
class JobApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobApplication
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user'] = UserSerializer(instance.user,many=False).data
        # representation['job'] = JobSerializer(instance.job).data
        return representation
    
class JobSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = '__all__'

    def to_representation(self, instance):
        from apps.parents.models import ParentChild
        from apps.parents.serializers import ParentChildSerializer
        representation = super().to_representation(instance)
        try:
            representation['user'] = UserSerializer(instance.user,many=False).data if instance.user else None
        except ObjectDoesNotExist:
            pass
        representation['subjects'] = SubjectSerializer(instance.subjects,many=True).data if instance.subjects else None
        representation['campus'] = CampusSerializer(instance.campus,many=False).data if instance.campus else None
        representation['school'] = SchoolSerializer(instance.school,many=False).data if instance.school else None
        representation['applications'] = JobApplicationSerializer(JobApplication.objects.filter(job=instance),many=True).data
        representation['parent_child'] = ParentChildSerializer(ParentChild.objects.filter(parent=instance.user),
                                                                many=True).data
        return representation


class ProfessionalProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfessionalProfile
        fields = '__all__'


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        try:
            representation['user'] = UserSerializer(instance.user,many=False).data
        except ObjectDoesNotExist:
            pass
        representation['subjects'] = SubjectSerializer(instance.subjects,many=True).data
        return representation
    
