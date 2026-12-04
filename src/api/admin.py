from django.contrib import admin
from .models import (
    Action, ActionChanges, ActionContentVersion, AssistantFunction, ChatWithAssistant,
    Curator, Data, DataChanges, DataContentVersion, GlobalProperties, Hypothesis,
    HypothesisChangesSummary, HypothesisContentVersion, HypothesisMetric,
    HypothesisMetricValues, HypothesisStatus, Insight, InsightChanges,
    InsightContentVersion, MetricChanges, OpenAIHistory, Project,
    ProjectChangesSummary, ProjectMembership, RequestToAssistant, Team,
    TeamMembership, UserActions, UserSettings,
)

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "deleted")
    list_filter = ("deleted",)
    search_fields = ("title",)

@admin.register(Hypothesis)
class HypothesisAdmin(admin.ModelAdmin):
    list_display = ("id", "short_name", "project", "deleted")
    list_filter = ("deleted",)
    search_fields = ("short_name",)

@admin.register(ProjectMembership)
class ProjectMembershipAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "project", "role")
    search_fields = ("user__username", "project__title")

admin.site.register([
    Action, Data, Insight, AssistantFunction, RequestToAssistant, ChatWithAssistant,
    OpenAIHistory, Team, TeamMembership, Curator, HypothesisStatus, HypothesisMetric,
    HypothesisMetricValues, HypothesisContentVersion, ActionContentVersion,
    DataContentVersion, InsightContentVersion, UserActions, GlobalProperties,
    ProjectChangesSummary, HypothesisChangesSummary, ActionChanges, DataChanges,
    InsightChanges, MetricChanges, UserSettings,
])
