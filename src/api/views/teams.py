from rest_framework import viewsets
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from api.base import SoftDeleteMixin
from api.filters import TeamMembershipFilter
from api.models import Curator, Team, TeamMembership
from api.permissions import TeamMembershipPermission, TeamPermission
from api.serializers import CuratorSerializer, TeamMembershipSerializer, TeamSerializer

class TeamViewSet(SoftDeleteMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, TeamPermission]
    serializer_class = TeamSerializer
    queryset = Team.objects.all()
    model = Team
    ordering = ["id"]
    ordering_fields = ["id", "name"]
    search_fields = ["name"]

    def get_queryset(self):
        user = self.request.user
        queryset = Team.objects.all()
        if user.is_superuser:
            return queryset
        return queryset.filter(id__in=user.team_memberships.values_list("team_id", flat=True))

    def perform_create(self, serializer):
        team = serializer.save()
        TeamMembership.objects.create(user=self.request.user, team=team, role="manager")

class TeamMembershipViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, TeamMembershipPermission]
    serializer_class = TeamMembershipSerializer
    queryset = TeamMembership.objects.select_related("user", "team")
    filterset_class = TeamMembershipFilter
    ordering = ["id"]
    ordering_fields = ["id"]

    def get_queryset(self):
        user = self.request.user
        queryset = TeamMembership.objects.select_related("user", "team").order_by("id")
        if user.is_superuser:
            return queryset
        return queryset.filter(team_id__in=user.team_memberships.values_list("team_id", flat=True))

class CuratorViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUser]
    serializer_class = CuratorSerializer
    queryset = Curator.objects.select_related("user")
