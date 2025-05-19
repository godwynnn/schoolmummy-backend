from rest_framework import serializers
from django.contrib.auth.models import AnonymousUser, User
from rest_framework.authtoken.models import Token
from .models import *



class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payments
        fields = '__all__'


class TransferSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transfers
        fields = '__all__'


class MonthlySubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MonthlySubscription
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['payment'] = PaymentSerializer(Payments.objects.get(id= instance.payment.id),many=False).data
        print(representation)
        return representation
