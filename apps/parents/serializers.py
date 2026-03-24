# parents/serializers.py
from rest_framework import serializers
from .models import *
from apps.authentication.serializers import UserSerializer,SchoolClassSerializer
from apps.academy.serializers import SchoolSerializer,StudentSchoolProfileSerializer,StudentClassProfileSerializer,ReportSerializer
from apps.student.models import StudentSchoolProfile,Report
from apps.academy.models import StudentClassProfile




class ParentChildSerializer(serializers.ModelSerializer):
    # child_name = serializers.CharField(source="child.__str__", read_only=True)

    class Meta:
        model = ParentChild
        fields = ['id', 'child','relationship','is_primary','approved','approved_at','created_at',]  # exclude parent or make it minimal

    def to_representation(self, instance):
        representation= super().to_representation(instance)

        representation['parent']=UserSerializer(instance.parent,
                                                many=False).data if instance.parent else None
        
        representation['child']=UserSerializer(instance.child,
                                                many=False).data if instance.child else None
        

        representation['child_report']=ReportSerializer(Report.objects.filter(user=instance.child),many=True
                                                ).data if instance.child else None
        
        return representation



class AdmissionRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model=AdmissionRequest
        fields="__all__"

    def to_representation(self, instance):
        # print(instance)
        representation= super().to_representation(instance)

        representation['parent']=UserSerializer(instance.parent,
                                                many=False).data if instance.parent else None
        
        representation['child']=UserSerializer(instance.child,
                                                many=False).data if instance.child else None
        

        representation['school']=SchoolSerializer(instance.school,
                                                many=False).data if instance.school else None

        representation['school_class']=SchoolClassSerializer(instance.school_class,
                                                many=False).data if instance.school_class else None

        try:
            representation['student_school_class']=StudentClassProfileSerializer(
                StudentClassProfile.objects.get(user=instance.child,school_class=instance.school_class)
            ).data if instance.school_class else None
        except StudentClassProfile.DoesNotExist:
            representation['student_school_class']=None

        try:
            representation['student_school']=StudentSchoolProfileSerializer(StudentSchoolProfile.objects.filter(user=instance.child).first(),
                                                    many=False).data if instance.child else None
        
        except StudentSchoolProfile.DoesNotExist:
            representation['student_school']=None
        return representation


class ParentAccessRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model=ParentAccessRequest
        fields='__all__'

    def to_representation(self, instance):
        # print(instance)
        representation= super().to_representation(instance)

        representation['parent']=UserSerializer(instance.parent).data if instance.parent else None
        
        representation['child']=UserSerializer(instance.child).data if instance.child else None
        

        representation['school']=SchoolSerializer(instance.school).data if instance.school else None

        representation['school_class']=SchoolClassSerializer(instance.school_class).data if instance.school_class else None
        representation['student_school']=StudentSchoolProfileSerializer(instance.student_school).data if instance.student_school else None
        

        return representation