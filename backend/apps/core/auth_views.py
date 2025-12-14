from rest_framework.generics import GenericAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import serializers


class MeResponseSerializer(serializers.Serializer):
    id = serializers.CharField()
    username = serializers.CharField()
    email = serializers.CharField(required=False, allow_blank=True)
    is_active = serializers.BooleanField()
    is_staff = serializers.BooleanField()


class MeView(GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = MeResponseSerializer

    def get(self, request):
        user = request.user
        # Keep minimal for now; can expand later (id, groups, memberships, etc.)
        data = {
            "id": str(user.id),
            "username": user.get_username(),
            "email": getattr(user, "email", ""),
            "is_active": getattr(user, "is_active", True),
            "is_staff": getattr(user, "is_staff", False),
        }
        serializer = self.get_serializer(data)
        return Response(serializer.data)


