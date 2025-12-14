from django.db import connection
from rest_framework.response import Response
from rest_framework.generics import GenericAPIView

from apps.core.serializers import HealthResponseSerializer, ReadyResponseSerializer

class HealthView(GenericAPIView):
    authentication_classes: list = []
    permission_classes: list = []
    serializer_class = HealthResponseSerializer

    def get(self, request):
        data = {"status": "ok"}
        serializer = self.get_serializer(data)
        return Response(serializer.data)


class ReadyView(GenericAPIView):
    authentication_classes: list = []
    permission_classes: list = []
    serializer_class = ReadyResponseSerializer

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1;")
                cursor.fetchone()
        except Exception:
            data = {"status": "not_ready", "db": "down"}
            serializer = self.get_serializer(data)
            return Response(serializer.data, status=503)

        data = {"status": "ready", "db": "ok"}
        serializer = self.get_serializer(data)
        return Response(serializer.data)


