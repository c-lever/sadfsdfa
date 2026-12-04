from django_filters import rest_framework as filters
from .models import (
    Action, AssistantFunction, ChatWithAssistant, Data, GlobalProperties, Hypothesis,
    HypothesisMetric, HypothesisMetricValues, HypothesisStatus, Insight,
    ProjectChangesSummary, ProjectMembership, RequestToAssistant, TeamMembership,
    HypothesisChangesSummary,
)

class HypothesisFilter(filters.FilterSet):
    class Meta:
        model = Hypothesis
        fields = ["project", "linked_to"]

class ActionFilter(filters.FilterSet):
    project = filters.NumberFilter(field_name="hypothesis__project")

    class Meta:
        model = Action
        fields = ["hypothesis"]

class DataFilter(filters.FilterSet):
    project = filters.NumberFilter(field_name="hypothesis__project")

    class Meta:
        model = Data
        fields = ["hypothesis"]

class InsightFilter(filters.FilterSet):
    project = filters.NumberFilter(field_name="hypothesis__project")

    class Meta:
        model = Insight
        fields = ["hypothesis"]

class HypothesisStatusFilter(filters.FilterSet):
    project = filters.NumberFilter(field_name="hypothesis__project")

    class Meta:
        model = HypothesisStatus
        fields = ["hypothesis", "status"]

class MetricFilter(filters.FilterSet):
    project = filters.NumberFilter(field_name="hypothesis__project")

    class Meta:
        model = HypothesisMetric
        fields = ["hypothesis", "metric_type"]

class MetricValueFilter(filters.FilterSet):
    hypothesis = filters.NumberFilter(field_name="metric__hypothesis")
    project = filters.NumberFilter(field_name="metric__hypothesis__project")

    class Meta:
        model = HypothesisMetricValues
        fields = ["metric"]

class ChatFilter(filters.FilterSet):
    project = filters.NumberFilter(field_name="hypothesis__project")

    class Meta:
        model = ChatWithAssistant
        fields = ["hypothesis", "closed", "function"]

class ChatMessageFilter(filters.FilterSet):
    project = filters.NumberFilter(field_name="chat__hypothesis__project")

    class Meta:
        model = RequestToAssistant
        fields = ["chat", "role"]

class AssistantFunctionFilter(filters.FilterSet):
    class Meta:
        model = AssistantFunction
        fields = ["is_public", "send_context", "send_to_llm_instantly", "send_project_info"]

class ProjectMembershipFilter(filters.FilterSet):
    class Meta:
        model = ProjectMembership
        fields = ["project", "user", "role"]

class TeamMembershipFilter(filters.FilterSet):
    class Meta:
        model = TeamMembership
        fields = ["team", "user", "role"]

class ProjectSummaryFilter(filters.FilterSet):
    class Meta:
        model = ProjectChangesSummary
        fields = ["project", "status"]

class HypothesisSummaryFilter(filters.FilterSet):
    class Meta:
        model = HypothesisChangesSummary
        fields = ["hypothesis", "status"]

class GlobalPropertiesFilter(filters.FilterSet):
    class Meta:
        model = GlobalProperties
        fields = ["property_type"]
