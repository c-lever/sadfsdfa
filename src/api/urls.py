from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView
from . import views

router = DefaultRouter()
router.register("projects", views.ProjectViewSet, basename="project")
router.register("project-memberships", views.ProjectMembershipViewSet, basename="project-membership")
router.register("hypotheses", views.HypothesisViewSet, basename="hypothesis")
router.register("actions", views.ActionViewSet, basename="action")
router.register("data", views.DataViewSet, basename="data")
router.register("insights", views.InsightViewSet, basename="insight")
router.register("hypothesis-statuses", views.HypothesisStatusViewSet, basename="hypothesis-status")
router.register("metrics", views.HypothesisMetricViewSet, basename="metric")
router.register("metric-values", views.HypothesisMetricValueViewSet, basename="metric-value")
router.register("assistant-functions", views.AssistantFunctionViewSet, basename="assistant-function")
router.register("chats", views.ChatViewSet, basename="chat")
router.register("chat-messages", views.RequestToAssistantViewSet, basename="chat-message")
router.register("user-settings", views.UserSettingsViewSet, basename="user-setting")
router.register("teams", views.TeamViewSet, basename="team")
router.register("team-memberships", views.TeamMembershipViewSet, basename="team-membership")
router.register("curators", views.CuratorViewSet, basename="curator")
router.register("project-summaries", views.ProjectChangesSummaryViewSet, basename="project-summary")
router.register("hypothesis-summaries", views.HypothesisChangesSummaryViewSet, basename="hypothesis-summary")
router.register("global-properties", views.GlobalPropertiesViewSet, basename="global-property")
router.register("users", views.UserViewSet, basename="user")
router.register("hypothesis-versions", views.HypothesisContentVersionViewSet, basename="hypothesis-version")
router.register("action-versions", views.ActionContentVersionViewSet, basename="action-version")
router.register("data-versions", views.DataContentVersionViewSet, basename="data-version")
router.register("insight-versions", views.InsightContentVersionViewSet, basename="insight-version")

urlpatterns = [
    path("auth/register/", views.RegisterView.as_view(), name="auth-register"),
    path("auth/token/", TokenObtainPairView.as_view(), name="token-obtain-pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("auth/token/verify/", TokenVerifyView.as_view(), name="token-verify"),
    path("auth/me/", views.MeView.as_view(), name="auth-me"),
] + router.urls
