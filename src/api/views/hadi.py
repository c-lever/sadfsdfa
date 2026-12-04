from api.base import ScopedModelViewSet, ScopedReadOnlyViewSet
from api.filters import (
    ActionFilter, DataFilter, HypothesisStatusFilter, InsightFilter,
    MetricFilter, MetricValueFilter,
)
from api.models import (
    Action, Data, HypothesisMetric, HypothesisMetricValues, HypothesisStatus, Insight,
)
from api.serializers import (
    ActionSerializer, DataSerializer, HypothesisMetricSerializer,
    HypothesisMetricValueSerializer, HypothesisStatusSerializer, InsightSerializer,
)

class ActionViewSet(ScopedModelViewSet):
    scope = "hypothesis"
    serializer_class = ActionSerializer
    queryset = Action.objects.select_related("hypothesis", "hypothesis__project")
    model = Action
    filterset_class = ActionFilter
    ordering_fields = ["id"]
    search_fields = ["content"]

class DataViewSet(ScopedModelViewSet):
    scope = "hypothesis"
    serializer_class = DataSerializer
    queryset = Data.objects.select_related("hypothesis", "hypothesis__project")
    model = Data
    filterset_class = DataFilter
    ordering_fields = ["id"]
    search_fields = ["content"]

class InsightViewSet(ScopedModelViewSet):
    scope = "hypothesis"
    serializer_class = InsightSerializer
    queryset = Insight.objects.select_related("hypothesis", "hypothesis__project")
    model = Insight
    filterset_class = InsightFilter
    ordering_fields = ["id"]
    search_fields = ["content"]

class HypothesisStatusViewSet(ScopedReadOnlyViewSet):
    scope = "hypothesis"
    soft_delete = False
    serializer_class = HypothesisStatusSerializer
    queryset = HypothesisStatus.objects.select_related(
        "hypothesis", "hypothesis__project", "author", "changing_to")
    filterset_class = HypothesisStatusFilter
    ordering_fields = ["id", "changing_time"]

class HypothesisMetricViewSet(ScopedModelViewSet):
    scope = "hypothesis"
    serializer_class = HypothesisMetricSerializer
    queryset = HypothesisMetric.objects.select_related("hypothesis", "hypothesis__project")
    model = HypothesisMetric
    filterset_class = MetricFilter
    ordering_fields = ["id", "name"]
    search_fields = ["name", "description"]

class HypothesisMetricValueViewSet(ScopedModelViewSet):
    scope = "metric"
    serializer_class = HypothesisMetricValueSerializer
    queryset = HypothesisMetricValues.objects.select_related(
        "metric", "metric__hypothesis", "metric__hypothesis__project")
    model = HypothesisMetricValues
    filterset_class = MetricValueFilter
    ordering_fields = ["id", "updated_at"]
