from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response
from api.base import ScopedModelViewSet
from api.filters import HypothesisSummaryFilter, ProjectSummaryFilter
from api.models import HypothesisChangesSummary, ProjectChangesSummary, UserActions
from api.serializers import HypothesisChangesSummarySerializer, ProjectChangesSummarySerializer

class ProjectChangesSummaryViewSet(ScopedModelViewSet):
    scope = "project"
    soft_delete = False
    serializer_class = ProjectChangesSummarySerializer
    queryset = ProjectChangesSummary.objects.select_related("project", "author")
    model = ProjectChangesSummary
    filterset_class = ProjectSummaryFilter
    ordering_fields = ["id", "summary_date"]

    def perform_create(self, serializer):
        serializer.save(
            author=self.request.user,
            summary_date=timezone.now(),
            status=self.request.data.get("status", "inprogress"),
        )

    @action(detail=True, methods=["post"])
    def generate(self, request, pk=None):
        summary = self.get_object()
        if summary.status != "ready":
            summary.changes = UserActions.objects.filter(
                project=summary.project,
                updated__date__gte=summary.date_from,
                updated__date__lte=summary.date_to,
            ).count()
            summary.summary_date = timezone.now()
            summary.status = "ready"
            summary.save()
        return Response(self.get_serializer(summary).data)

class HypothesisChangesSummaryViewSet(ScopedModelViewSet):
    scope = "hypothesis"
    soft_delete = False
    serializer_class = HypothesisChangesSummarySerializer
    queryset = HypothesisChangesSummary.objects.select_related(
        "hypothesis", "hypothesis__project", "author")
    model = HypothesisChangesSummary
    filterset_class = HypothesisSummaryFilter
    ordering_fields = ["id", "summary_date"]

    def perform_create(self, serializer):
        serializer.save(
            author=self.request.user,
            summary_date=timezone.now(),
            status=self.request.data.get("status", "inprogress"),
        )

    @action(detail=True, methods=["post"])
    def generate(self, request, pk=None):
        summary = self.get_object()
        if summary.status != "ready":
            summary.changes = UserActions.objects.filter(
                hypothesis=summary.hypothesis,
                updated__date__gte=summary.date_from,
                updated__date__lte=summary.date_to,
            ).count()
            summary.summary_hypothesis = "Черновик анализа формулировки гипотезы."
            summary.summary_actions = "Черновик анализа действий."
            summary.summary_data = "Черновик анализа данных."
            summary.summary_insights = "Черновик анализа инсайтов."
            summary.summary_metrics = "Черновик анализа метрик."
            summary.summary_general = "Черновик общей сводки. AI-генерация подключается на следующем шаге."
            summary.summary_date = timezone.now()
            summary.status = "ready"
            summary.save()
        return Response(self.get_serializer(summary).data)
