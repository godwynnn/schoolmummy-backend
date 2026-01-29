from apps.pay.serializers import TransferSerializer
from rest_framework import serializers

from .models import *



class PayoutSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payout
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['transfer'] = TransferSerializer(instance.transfer,many=False).data
        return representation

class CommisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Commission
        fields = '__all__'

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation['payout'] = PayoutSerializer(instance.payout, many=True).data
        return representation

class ReferralSerializer(serializers.ModelSerializer):
    class Meta:
        model = Referral
        fields = '__all__'


