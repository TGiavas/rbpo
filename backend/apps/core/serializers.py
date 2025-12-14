from rest_framework import serializers


class HealthResponseSerializer(serializers.Serializer):
    status = serializers.CharField()


class ReadyResponseSerializer(serializers.Serializer):
    status = serializers.CharField()
    db = serializers.CharField()


