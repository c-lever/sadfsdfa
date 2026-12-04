from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Hypothesis, HypothesisMetric, Project, ProjectMembership, UserActions
from .permissions import ProjectScopedPermission, get_project_role

AUDIT_MODELS = (Project, Hypothesis, HypothesisMetric)

class SoftDeleteMixin:
    def perform_destroy(self, instance):
        if hasattr(instance, "deleted"):
            instance.deleted = True
            instance.save(update_fields=["deleted"])
        else:
            instance.delete()

    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        obj = get_object_or_404(self.model, pk=pk)
        if hasattr(self, "get_object_project"):
            role = get_project_role(request.user, self.get_object_project(obj))
            if not (request.user.is_superuser or role in ("editor", "owner")):
                return Response(
                    {"detail": "Недостаточно прав для восстановления."},
                    status=status.HTTP_403_FORBIDDEN,
                )
        if hasattr(obj, "deleted"):
            obj.deleted = False
            obj.save(update_fields=["deleted"])
        return Response(self.get_serializer(obj).data)


class ScopedQuerysetMixin:
    scope = "project"  # project | hypothesis | metric | chat
    soft_delete = True
    ordering = ["id"]

    def get_membership_project_ids(self):
        return ProjectMembership.objects.filter(user=self.request.user).values_list("project_id", flat=True)

    def apply_scope(self, queryset):
        user = self.request.user
        if user.is_superuser:
            return queryset
        ids = self.get_membership_project_ids()
        if self.scope == "project":
            return queryset.filter(project_id__in=ids)
        if self.scope == "hypothesis":
            return queryset.filter(hypothesis__project_id__in=ids)
        if self.scope == "metric":
            return queryset.filter(metric__hypothesis__project_id__in=ids)
        if self.scope == "chat":
            return queryset.filter(chat__hypothesis__project_id__in=ids)
        return queryset

    def get_create_project(self, request):
        data = request.data
        try:
            if self.scope == "metric":
                metric = HypothesisMetric.objects.get(pk=data.get("metric"))
                return metric.hypothesis.project
            if self.scope == "hypothesis":
                hypothesis = Hypothesis.objects.get(pk=data.get("hypothesis"))
                return hypothesis.project
            return Project.objects.get(pk=data.get("project"))
        except (HypothesisMetric.DoesNotExist, Hypothesis.DoesNotExist,
                Project.DoesNotExist, TypeError, ValueError):
            return None

    def get_object_project(self, obj):
        if self.scope == "metric":
            return obj.metric.hypothesis.project
        if self.scope == "chat":
            return obj.chat.hypothesis.project
        if self.scope == "hypothesis":
            return obj.hypothesis.project
        return obj.project

    def _include_deleted(self):
        if self.request.query_params.get("show_deleted") not in ("1", "true"):
            return False
        if self.request.user.is_superuser:
            return True
        project = Project.objects.filter(pk=self.request.query_params.get("project")).first()
        return get_project_role(self.request.user, project) in ("editor", "owner")

    def get_queryset(self):
        queryset = self.queryset
        if self.soft_delete and not self._include_deleted():
            queryset = queryset.filter(deleted=False)
        return self.apply_scope(queryset)

class ScopedModelViewSet(SoftDeleteMixin, ScopedQuerysetMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, ProjectScopedPermission]

    def _audit(self, instance, action_type):
        if not isinstance(instance, AUDIT_MODELS):
            return
        project = hypothesis = metric = None
        if isinstance(instance, Project):
            project = instance
        elif isinstance(instance, Hypothesis):
            hypothesis = instance
        else:
            metric = instance
            hypothesis = instance.hypothesis
            project = hypothesis.project
        UserActions.objects.create(
            user=self.request.user,
            updated=timezone.now(),
            project=project,
            hypothesis=hypothesis,
            metric=metric,
            action_type=action_type,
        )

    def perform_create(self, serializer):
        instance = serializer.save()
        self._audit(instance, "create")

    def perform_update(self, serializer):
        instance = serializer.save()
        self._audit(instance, "update")

    def perform_destroy(self, instance):
        super().perform_destroy(instance)
        self._audit(instance, "delete")

class ScopedReadOnlyViewSet(ScopedQuerysetMixin, viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated, ProjectScopedPermission]
