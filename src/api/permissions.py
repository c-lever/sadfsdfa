from rest_framework.permissions import SAFE_METHODS, BasePermission
from .models import Project, ProjectMembership, Team, TeamMembership

ROLE_WEIGHT = {"viewer": 1, "editor": 2, "owner": 3}

def get_project_role(user, project):
    """Возвращает роль пользователя в проекте: viewer/editor/owner или None"""
    if user is None or not getattr(user, "is_authenticated", False) or project is None:
        return None
    if user.is_superuser:
        return "owner"
    membership = ProjectMembership.objects.filter(user=user, project=project).first()
    return membership.role if membership else None

def get_team_role(user, team):
    if user is None or not getattr(user, "is_authenticated", False) or team is None:
        return None
    if user.is_superuser:
        return "manager"
    membership = TeamMembership.objects.filter(user=user, team=team).first()
    return membership.role if membership else None

class ProjectScopedPermission(BasePermission):
    """Доступ к объектам, привязанным к проекту (напрямую или через гипотезу).
    Чтение: viewer/editor/owner. Изменение: editor/owner"""
    message = "Недостаточно прав для этого проекта"

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if getattr(view, "action", None) == "create":
            project = view.get_create_project(request)
            if project is None:
                self.message = "Не найден проект для создаваемого объекта (проверьте поле project/hypothesis)"
                return False
            role = get_project_role(user, project)
            if role is None:
                self.message = "Вы не участник этого проекта"
                return False
            if ROLE_WEIGHT[role] < ROLE_WEIGHT["editor"]:
                self.message = "Роль viewer позволяет только просмотр"
                return False
        return True

    def has_object_permission(self, request, view, obj):
        project = view.get_object_project(obj)
        role = get_project_role(request.user, project)
        if role is None:
            return False
        if request.method in SAFE_METHODS:
            return True
        return ROLE_WEIGHT[role] >= ROLE_WEIGHT["editor"]

class ProjectPermission(BasePermission):
    message = "Недостаточно прав для действий с проектом"

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        role = get_project_role(request.user, obj)
        if role is None:
            return False
        if request.method in SAFE_METHODS:
            return True
        if view.action == "destroy":
            return role == "owner"
        return ROLE_WEIGHT[role] >= ROLE_WEIGHT["editor"]

class ProjectMembershipPermission(BasePermission):
    message = "Управлять участниками проекта может только его владелец (owner)."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if view.action in ("list", "retrieve", "metadata"):
            return True
        if view.action in ("update", "partial_update", "destroy"):
            # при PATCH/DELETE тело может не содержать project — берём его из объекта по pk
            membership = ProjectMembership.objects.filter(
                pk=view.kwargs.get("pk")).select_related("project").first()
            project = membership.project if membership else None
            return get_project_role(user, project) == "owner"
        project = Project.objects.filter(pk=request.data.get("project")).first()
        return get_project_role(user, project) == "owner"

    def has_object_permission(self, request, view, obj):
        role = get_project_role(request.user, obj.project)
        if role is None:
            return False
        if request.method in SAFE_METHODS:
            return True
        return role == "owner"

class TeamPermission(BasePermission):
    message = "Изменять команду может только еe manager"

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        role = get_team_role(request.user, obj)
        if role is None:
            return False
        if request.method in SAFE_METHODS:
            return True
        return role == "manager"

class TeamMembershipPermission(BasePermission):
    message = "Управлять участниками команды может только её manager."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if view.action in ("list", "retrieve", "metadata"):
            return True
        if view.action in ("update", "partial_update", "destroy"):
            membership = TeamMembership.objects.filter(
                pk=view.kwargs.get("pk")).select_related("team").first()
            team = membership.team if membership else None
            return get_team_role(user, team) == "manager"
        team = Team.objects.filter(pk=request.data.get("team")).first()
        return get_team_role(user, team) == "manager"

    def has_object_permission(self, request, view, obj):
        role = get_team_role(request.user, obj.team)
        if role is None:
            return False
        if request.method in SAFE_METHODS:
            return True
        return role == "manager"

class AssistantFunctionPermission(BasePermission):
    message = "Доступно только автору функции ассистента"

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.user.is_superuser or obj.author_id == request.user.id:
            return True
        if request.method in SAFE_METHODS and obj.is_public:
            return True
        return False

class IsOwnerUser(BasePermission):
    message = "Доступно только владельцу настройки"

    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.id or request.user.is_superuser
