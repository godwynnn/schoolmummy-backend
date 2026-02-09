from rest_framework import serializers
from .models import *
from apps.academy.serializers import *
from apps.classrooms.models import *
from apps.classrooms.serializers import *

class TestSerializer(serializers.ModelSerializer):
    class Meta:
        model = Test
        fields = "__all__"

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['campus']=CampusSerializer(instance.campus,many=False).data
        representation['academic_cycle']=AcademicCyleSerializer(instance.academic_cycle,many=False).data
        representation['school']=SchoolSerializer(instance.school,many=False).data
        representation['school_class']=SchoolClassSerializer(instance.school_class,many=False).data
        representation['classroom']=ClassroomSerializer(instance.classroom,many=False).data
        representation['subject']=SubjectSerializer(instance.subject,many=False).data
        representation['test_type']=TestTypeSerializer(instance.test_type,many=False).data
        representation['user']=UserSerializer(instance.user,many=False).data
        representation['topics']=TopicSerializer(instance.topics,many=True).data
        representation['participants']=UserSerializer(instance.participants,many=True).data
        representation['questions']=QuestionSerializer(instance.questions,many=True).data

        return representation



class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = ['title','topic','options','answer','generated_by_ai','id']



class SubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Submission
        fields ="__all__"


    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['user']=UserSerializer(instance.user,many=False).data


        return representation

class MockTestSerializer(serializers.ModelSerializer):
    class Meta:
        model = MockTest
        fields = [
            "id",
            "user",
            "duration",
            "questions",
            "score",
            "date_created",
            "is_submitted",
            "title",
        ]
        read_only_fields = ["id", "date_created", "score"]




class RevisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Revision
        fields = [
            "id",
            "user",
            "title",
            "prompt",
            "response",
            "date_time_created",
            "date_time_updated",
            "answer",
            "introduction",
            'image',
        ]
        read_only_fields = ("id", "date_time_created", "date_time_updated")