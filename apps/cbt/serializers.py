from rest_framework import serializers
from .models import *

class TestSerializer(serializers.ModelSerializer):
    class Meta:
        model = Test
        fields = "__all__"



class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = ['title','topic','options','answer','generated_by_ai']



class SubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Submission
        fields ="__all__"