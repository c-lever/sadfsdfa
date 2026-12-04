from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from api.models import Curator
from api.serializers import (
    ProjectMembershipSerializer, RegisterSerializer, TeamMembershipSerializer, UserSerializer,
)

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=201)

class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def _full(self, user):
        data = UserSerializer(user).data
        data["project_memberships"] = ProjectMembershipSerializer(
            user.project_memberships.select_related("project"), many=True).data
        data["team_memberships"] = TeamMembershipSerializer(
            user.team_memberships.select_related("team"), many=True).data
        data["is_curator"] = Curator.objects.filter(user=user).exists()
        return data

    def get(self, request):
        return Response(self._full(request.user))

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(self._full(request.user))
