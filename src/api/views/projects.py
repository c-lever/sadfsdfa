from django.db.models import Count, Q
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from api.base import ScopedModelViewSet
from api.filters import ProjectMembershipFilter
from api.models import Project, ProjectMembership
from api.permissions import ProjectMembershipPermission, ProjectPermission, get_project_role
from api.serializers import ProjectMembershipSerializer, ProjectSerializer

class ProjectViewSet(ScopedModelViewSet):
    permission_classes = [IsAuthenticated, ProjectPermission]
    serializer_class = ProjectSerializer
    queryset = Project.objects.all()
    model = Project
    ordering_fields = ["id", "title"]
    search_fields = ["title", "description"]

    def get_queryset(self):
        user = self.request.user
        queryset = Project.objects.filter(deleted=False).annotate(
            hypotheses_count=Count("hypothesis", filter=Q(hypothesis__deleted=False), distinct=True),
        )
        if user.is_superuser:
            return queryset
        return queryset.filter(id__in=user.project_memberships.values_list("project_id", flat=True))

    def perform_create(self, serializer):
        project = serializer.save()
        ProjectMembership.objects.create(user=self.request.user, project=project, role="owner")
        self._audit(project, "create")

    def perform_destroy(self, instance):
        if get_project_role(self.request.user, instance) != "owner":
            raise PermissionDenied("Удалить проект может только владелец (owner).")
        instance.deleted = True
        instance.save(update_fields=["deleted"])
        self._audit(instance, "delete")

    @action(detail=True, methods=["get"])
    def members(self, request, pk=None):
        project = self.get_object()
        queryset = project.memberships.select_related("user", "project").order_by("id")
        page = self.paginate_queryset(queryset)
        return self.get_paginated_response(ProjectMembershipSerializer(page, many=True).data)

class ProjectMembershipViewSet(ScopedModelViewSet):
    permission_classes = [IsAuthenticated, ProjectMembershipPermission]
    serializer_class = ProjectMembershipSerializer
    queryset = ProjectMembership.objects.select_related("user", "project")
    model = ProjectMembership
    filterset_class = ProjectMembershipFilter
    ordering_fields = ["id"]

    def get_queryset(self):
        user = self.request.user
        queryset = ProjectMembership.objects.select_related("user", "project").order_by("id")
        if user.is_superuser:
            return queryset
        return queryset.filter(project_id__in=user.project_memberships.values_list("project_id", flat=True))

    def _is_last_owner(self, membership):
        if membership.role != "owner":
            return False
        return not ProjectMembership.objects.filter(
            project=membership.project, role="owner"
        ).exclude(pk=membership.pk).exists()

    def perform_update(self, serializer):
        if self._is_last_owner(serializer.instance):
            raise ValidationError("Нельзя изменить роль последнего владельца проекта.")
        serializer.save()

    def perform_destroy(self, instance):
        if self._is_last_owner(instance):
            raise ValidationError("Нельзя удалить последнего владельца проекта.")
        instance.delete()
