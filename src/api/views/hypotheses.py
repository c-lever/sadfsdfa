from django.shortcuts import get_object_or_404
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from api.base import ScopedModelViewSet
from api.filters import HypothesisFilter
from api.models import Action, Data, Hypothesis, HypothesisMetric, HypothesisStatus, Insight
from api.serializers import (
    ActionSerializer, ChangeStatusSerializer, DataSerializer, HypothesisMetricSerializer,
    HypothesisSerializer, HypothesisStatusSerializer, InsightSerializer,
)

class HypothesisViewSet(ScopedModelViewSet):
    scope = "project"
    serializer_class = HypothesisSerializer
    queryset = Hypothesis.objects.all()
    model = Hypothesis
    filterset_class = HypothesisFilter
    ordering_fields = ["id", "short_name"]
    search_fields = ["short_name", "content"]

    def get_queryset(self):
        queryset = Hypothesis.objects.select_related("project", "linked_to").annotate(
            actions_count=Count("action", filter=Q(action__deleted=False), distinct=True),
            data_count=Count("data", filter=Q(data__deleted=False), distinct=True),
            insights_count=Count("insight", filter=Q(insight__deleted=False), distinct=True),
            metrics_count=Count("hypothesismetric", filter=Q(hypothesismetric__deleted=False), distinct=True),
        )
        if not self._include_deleted():
            queryset = queryset.filter(deleted=False)
        return self.apply_scope(queryset)

    def _related_response(self, request, model, serializer_class):
        hypothesis = self.get_object()
        if request.method == "GET":
            queryset = model.objects.filter(hypothesis=hypothesis).order_by("id")
            if hasattr(model, "deleted"):
                queryset = queryset.filter(deleted=False)
            page = self.paginate_queryset(queryset)
            return self.get_paginated_response(serializer_class(page, many=True).data)
        data = request.data.dict() if hasattr(request.data, "dict") else dict(request.data)
        data["hypothesis"] = hypothesis.id
        serializer = serializer_class(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post"])
    def actions(self, request, pk=None):
        return self._related_response(request, Action, ActionSerializer)

    @action(detail=True, methods=["get", "post"])
    def data(self, request, pk=None):
        return self._related_response(request, Data, DataSerializer)

    @action(detail=True, methods=["get", "post"])
    def insights(self, request, pk=None):
        return self._related_response(request, Insight, InsightSerializer)

    @action(detail=True, methods=["get", "post"])
    def metrics(self, request, pk=None):
        return self._related_response(request, HypothesisMetric, HypothesisMetricSerializer)

    @action(detail=True, methods=["get"])
    def statuses(self, request, pk=None):
        hypothesis = self.get_object()
        queryset = hypothesis.hypothesisstatus_set.select_related("author").order_by("-changing_time", "-id")
        page = self.paginate_queryset(queryset)
        return self.get_paginated_response(HypothesisStatusSerializer(page, many=True).data)

    @action(detail=True, methods=["post"], url_path="change-status")
    def change_status(self, request, pk=None):
        hypothesis = self.get_object()
        serializer = ChangeStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target = serializer.validated_data.get("changing_to")
        if target is not None and target.project_id != hypothesis.project_id:
            return Response(
                {"detail": "changing_to должна быть гипотезой того же проекта."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        status_obj = HypothesisStatus.objects.create(
            hypothesis=hypothesis,
            status=serializer.validated_data["status"],
            changing_time=timezone.now(),
            changing_to=target,
            deffered_to=serializer.validated_data.get("deffered_to"),
            comment=serializer.validated_data.get("comment", ""),
            author=request.user,
        )
        return Response(HypothesisStatusSerializer(status_obj).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def link(self, request, pk=None):
        hypothesis = self.get_object()
        target = get_object_or_404(Hypothesis, pk=request.data.get("target"))
        if target.project_id != hypothesis.project_id:
            return Response(
                {"detail": "Связывать можно только гипотезы одного проекта."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        hypothesis.linked_to = target
        hypothesis.save(update_fields=["linked_to"])
        self._audit(hypothesis, "update")
        return Response(self.get_serializer(hypothesis).data)
