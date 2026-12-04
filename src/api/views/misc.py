from django.contrib.auth import get_user_model
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from api.base import SoftDeleteMixin
from api.models import (
    ActionContentVersion, DataContentVersion, GlobalProperties,
    HypothesisContentVersion, InsightContentVersion, ProjectMembership, UserSettings,
)
from api.permissions import IsOwnerUser
from api.serializers import (
    ActionContentVersionSerializer, DataContentVersionSerializer,
    GlobalPropertiesSerializer, HypothesisContentVersionSerializer,
    InsightContentVersionSerializer, UserSerializer, UserSettingsSerializer,
)

User = get_user_model()

class UserSettingsViewSet(SoftDeleteMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, IsOwnerUser]
    serializer_class = UserSettingsSerializer
    queryset = UserSettings.objects.all()
    model = UserSettings
    ordering = ["setting"]

    def get_queryset(self):
        return UserSettings.objects.filter(user=self.request.user).order_by("setting")

    def perform_create(self, serializer):
        obj, _ = UserSettings.objects.update_or_create(
            user=self.request.user,
            setting=serializer.validated_data["setting"],
            defaults={"value": serializer.validated_data["value"]},
        )
        serializer.instance = obj

class UserViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter]
    ordering = ["id"]
    search_fields = ["username", "first_name", "last_name", "email"]

    def get_queryset(self):
        user = self.request.user
        queryset = User.objects.filter(is_active=True).order_by("id")
        if user.is_superuser:
            return queryset
        my_project_ids = ProjectMembership.objects.filter(user=user).values_list("project_id", flat=True)
        colleague_ids = ProjectMembership.objects.filter(
            project_id__in=my_project_ids).values_list("user_id", flat=True)
        return queryset.filter(Q(id__in=colleague_ids) | Q(id=user.id)).distinct()

class GlobalPropertiesViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminUser]
    serializer_class = GlobalPropertiesSerializer
    queryset = GlobalProperties.objects.all().order_by("-updated_at")
    filterset_fields = ["property_type"]

class HypothesisContentVersionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = HypothesisContentVersionSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["object"]
    ordering = ["-updated"]
    ordering_fields = ["updated"]

    def get_queryset(self):
        queryset = HypothesisContentVersion.objects.select_related("object")
        if self.request.user.is_superuser:
            return queryset
        ids = ProjectMembership.objects.filter(user=self.request.user).values_list("project_id", flat=True)
        return queryset.filter(object__project_id__in=ids)

class ActionContentVersionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ActionContentVersionSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["object"]
    ordering = ["-updated"]
    ordering_fields = ["updated"]

    def get_queryset(self):
        queryset = ActionContentVersion.objects.select_related("object")
        if self.request.user.is_superuser:
            return queryset
        ids = ProjectMembership.objects.filter(user=self.request.user).values_list("project_id", flat=True)
        return queryset.filter(object__hypothesis__project_id__in=ids)

class DataContentVersionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DataContentVersionSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["object"]
    ordering = ["-updated"]
    ordering_fields = ["updated"]

    def get_queryset(self):
        queryset = DataContentVersion.objects.select_related("object")
        if self.request.user.is_superuser:
            return queryset
        ids = ProjectMembership.objects.filter(user=self.request.user).values_list("project_id", flat=True)
        return queryset.filter(object__hypothesis__project_id__in=ids)

class InsightContentVersionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = InsightContentVersionSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["object"]
    ordering = ["-updated"]
    ordering_fields = ["updated"]

    def get_queryset(self):
        queryset = InsightContentVersion.objects.select_related("object")
        if self.request.user.is_superuser:
            return queryset
        ids = ProjectMembership.objects.filter(user=self.request.user).values_list("project_id", flat=True)
        return queryset.filter(object__hypothesis__project_id__in=ids)
