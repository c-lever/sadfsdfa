from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework import serializers
from .permissions import get_project_role
from .models import (
    Action, ActionChanges, ActionContentVersion, AssistantFunction, ChatWithAssistant,
    Curator, Data, DataChanges, DataContentVersion, GlobalProperties, Hypothesis,
    HypothesisChangesSummary, HypothesisContentVersion, HypothesisMetric,
    HypothesisMetricValues, HypothesisStatus, Insight, InsightChanges,
    InsightContentVersion, MetricChanges, Project, ProjectChangesSummary,
    ProjectMembership, RequestToAssistant, Team, TeamMembership, UserSettings,
)

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name"]

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ["username", "email", "password"]

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Пользователь с таким именем уже существует")
        return value

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

class ProjectMembershipSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.CharField(source="user.email", read_only=True)
    project_title = serializers.CharField(source="project.title", read_only=True)

    class Meta:
        model = ProjectMembership
        fields = ["id", "user", "username", "email", "project", "project_title", "role"]

class ProjectSerializer(serializers.ModelSerializer):
    my_role = serializers.SerializerMethodField()
    members = ProjectMembershipSerializer(source="memberships", many=True, read_only=True)
    hypotheses_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Project
        fields = [
            "id", "title", "description", "content", "deleted",
            "hypotheses_count", "my_role", "members",
        ]
        read_only_fields = ["deleted"]

    def get_my_role(self, obj):
        return get_project_role(self.context["request"].user, obj)

class HypothesisSerializer(serializers.ModelSerializer):
    project_title = serializers.CharField(source="project.title", read_only=True)
    linked_to_name = serializers.SerializerMethodField()
    latest_status = serializers.SerializerMethodField()
    latest_status_time = serializers.SerializerMethodField()
    actions_count = serializers.IntegerField(read_only=True, default=0)
    data_count = serializers.IntegerField(read_only=True, default=0)
    insights_count = serializers.IntegerField(read_only=True, default=0)
    metrics_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Hypothesis
        fields = [
            "id", "short_name", "project", "project_title", "content",
            "linked_to", "linked_to_name", "latest_status", "latest_status_time",
            "actions_count", "data_count", "insights_count", "metrics_count", "deleted",
        ]
        read_only_fields = ["deleted"]

    def get_linked_to_name(self, obj):
        return obj.linked_to.short_name if obj.linked_to else None

    def _latest_status_obj(self, obj):
        if not hasattr(obj, "_latest_status_cache"):
            obj._latest_status_cache = obj.hypothesisstatus_set.order_by("-changing_time", "-id").first()
        return obj._latest_status_cache

    def get_latest_status(self, obj):
        status_obj = self._latest_status_obj(obj)
        return status_obj.status if status_obj else None

    def get_latest_status_time(self, obj):
        status_obj = self._latest_status_obj(obj)
        return status_obj.changing_time if status_obj else None

class ActionSerializer(serializers.ModelSerializer):
    hypothesis_name = serializers.CharField(source="hypothesis.short_name", read_only=True)

    class Meta:
        model = Action
        fields = ["id", "hypothesis", "hypothesis_name", "content", "deleted"]
        read_only_fields = ["deleted"]

class DataSerializer(serializers.ModelSerializer):
    hypothesis_name = serializers.CharField(source="hypothesis.short_name", read_only=True)

    class Meta:
        model = Data
        fields = ["id", "hypothesis", "hypothesis_name", "content", "deleted"]
        read_only_fields = ["deleted"]

class InsightSerializer(serializers.ModelSerializer):
    hypothesis_name = serializers.CharField(source="hypothesis.short_name", read_only=True)

    class Meta:
        model = Insight
        fields = ["id", "hypothesis", "hypothesis_name", "content", "deleted"]
        read_only_fields = ["deleted"]

class HypothesisStatusSerializer(serializers.ModelSerializer):
    hypothesis_name = serializers.CharField(source="hypothesis.short_name", read_only=True)
    author_name = serializers.CharField(source="author.username", read_only=True, default=None)

    class Meta:
        model = HypothesisStatus
        fields = [
            "id", "hypothesis", "hypothesis_name", "status", "changing_time",
            "changing_to", "deffered_to", "comment", "author", "author_name",
        ]
        read_only_fields = ["author"]

class ChangeStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=HypothesisStatus.STATUS_CHOICES)
    changing_to = serializers.PrimaryKeyRelatedField(
        queryset=Hypothesis.objects.all(), required=False, allow_null=True)
    deffered_to = serializers.DateTimeField(required=False, allow_null=True)
    comment = serializers.CharField(required=False, allow_blank=True, default="")

class HypothesisMetricSerializer(serializers.ModelSerializer):
    hypothesis_name = serializers.CharField(source="hypothesis.short_name", read_only=True)

    class Meta:
        model = HypothesisMetric
        fields = [
            "id", "name", "hypothesis", "hypothesis_name", "metric_type",
            "target_value", "description", "deleted",
        ]
        read_only_fields = ["deleted"]

class HypothesisMetricValueSerializer(serializers.ModelSerializer):
    metric_name = serializers.CharField(source="metric.name", read_only=True)
    updated_at = serializers.DateTimeField(required=False)

    class Meta:
        model = HypothesisMetricValues
        fields = ["id", "metric", "metric_name", "value", "updated_at", "deleted"]
        read_only_fields = ["deleted"]

    def create(self, validated_data):
        validated_data.setdefault("updated_at", timezone.now())
        return super().create(validated_data)

class AssistantFunctionSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.username", read_only=True, default=None)

    class Meta:
        model = AssistantFunction
        fields = [
            "id", "name", "description", "user_prompt", "system_prompt",
            "send_context", "send_to_llm_instantly", "send_project_info",
            "is_public", "author", "author_name", "last_updated", "deleted",
        ]
        read_only_fields = ["author", "last_updated", "deleted"]

class ChatWithAssistantSerializer(serializers.ModelSerializer):
    hypothesis_name = serializers.CharField(source="hypothesis.short_name", read_only=True)
    function_name = serializers.CharField(source="function.name", read_only=True, default=None)

    class Meta:
        model = ChatWithAssistant
        fields = [
            "id", "chat_name", "hypothesis", "hypothesis_name", "function",
            "function_name", "context_length", "closed", "created_at",
        ]
        read_only_fields = ["created_at"]

class RequestToAssistantSerializer(serializers.ModelSerializer):
    class Meta:
        model = RequestToAssistant
        fields = ["id", "chat", "role", "message", "recieved_at", "message_type"]

class TeamMembershipSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    team_name = serializers.CharField(source="team.name", read_only=True)

    class Meta:
        model = TeamMembership
        fields = ["id", "user", "username", "team", "team_name", "role"]

class TeamSerializer(serializers.ModelSerializer):
    members = TeamMembershipSerializer(source="memberships", many=True, read_only=True)

    class Meta:
        model = Team
        fields = ["id", "name", "description", "members"]

class CuratorSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Curator
        fields = ["id", "user", "username"]

class UserSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserSettings
        fields = ["id", "setting", "value"]
        validators = []

class ActionChangesSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActionChanges
        fields = ["id", "action", "content_before", "content_after"]

class DataChangesSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataChanges
        fields = ["id", "data", "content_before", "content_after"]

class InsightChangesSerializer(serializers.ModelSerializer):
    class Meta:
        model = InsightChanges
        fields = ["id", "insight", "content_before", "content_after"]

class MetricChangesSerializer(serializers.ModelSerializer):
    class Meta:
        model = MetricChanges
        fields = ["id", "metric", "value_before", "value_after"]

class ProjectChangesSummarySerializer(serializers.ModelSerializer):
    project_title = serializers.CharField(source="project.title", read_only=True)
    author_name = serializers.CharField(source="author.username", read_only=True)

    class Meta:
        model = ProjectChangesSummary
        fields = [
            "id", "status", "date_from", "date_to", "project", "project_title",
            "summary_date", "use_general_summary", "use_content_summary",
            "author", "author_name", "changes",
        ]
        read_only_fields = ["author", "summary_date", "changes"]

class HypothesisChangesSummarySerializer(serializers.ModelSerializer):
    hypothesis_name = serializers.CharField(source="hypothesis.short_name", read_only=True)
    author_name = serializers.CharField(source="author.username", read_only=True)
    action_changes = ActionChangesSerializer(source="actionchanges_set", many=True, read_only=True)
    data_changes = DataChangesSerializer(source="datachanges_set", many=True, read_only=True)
    insight_changes = InsightChangesSerializer(source="insightchanges_set", many=True, read_only=True)
    metric_changes = MetricChangesSerializer(source="metricchanges_set", many=True, read_only=True)

    class Meta:
        model = HypothesisChangesSummary
        fields = [
            "id", "status", "date_from", "date_to", "hypothesis", "hypothesis_name",
            "summary_date", "use_general_summary", "use_content_summary",
            "summary_hypothesis", "summary_actions", "summary_data", "summary_insights",
            "summary_metrics", "summary_general",
            "points_hypothesis", "points_actions", "points_data", "points_insights",
            "points_metrics", "points_general",
            "changes", "author", "author_name", "is_subordinate", "subordinate_of",
            "action_changes", "data_changes", "insight_changes", "metric_changes",
        ]
        read_only_fields = ["author", "summary_date", "changes"]

class GlobalPropertiesSerializer(serializers.ModelSerializer):
    updated_at = serializers.DateTimeField(required=False)

    class Meta:
        model = GlobalProperties
        fields = [
            "id", "property_type", "property_value_text",
            "property_value_int", "property_value_bool", "updated_at",
        ]

    def create(self, validated_data):
        validated_data.setdefault("updated_at", timezone.now())
        return super().create(validated_data)

class HypothesisContentVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = HypothesisContentVersion
        fields = ["id", "object", "content", "updated"]

class ActionContentVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActionContentVersion
        fields = ["id", "object", "content", "updated"]

class DataContentVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DataContentVersion
        fields = ["id", "object", "content", "updated"]

class InsightContentVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = InsightContentVersion
        fields = ["id", "object", "content", "updated"]
