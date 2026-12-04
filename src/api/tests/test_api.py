from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from api.models import (
    Hypothesis, Project, ProjectMembership, TeamMembership, UserActions,
)

def auth(client, user):
    refresh = RefreshToken.for_user(user)
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")

class AuthApiTests(APITestCase):
    def test_register_login_me(self):
        response = self.client.post("/api/auth/register/", {
            "username": "alice", "email": "alice@example.com", "password": "alice12345",
        })
        self.assertEqual(response.status_code, 201)

        token = self.client.post("/api/auth/token/", {"username": "alice", "password": "alice12345"})
        self.assertEqual(token.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.data['access']}")

        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["username"], "alice")

class ProjectAccessTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", password="owner12345")
        self.editor = User.objects.create_user("editor", password="editor12345")
        self.viewer = User.objects.create_user("viewer", password="viewer12345")
        self.outsider = User.objects.create_user("outsider", password="outsider12345")
        self.project = Project.objects.create(title="Demo")
        ProjectMembership.objects.create(user=self.owner, project=self.project, role="owner")
        ProjectMembership.objects.create(user=self.editor, project=self.project, role="editor")
        ProjectMembership.objects.create(user=self.viewer, project=self.project, role="viewer")

    def test_list_scoped_to_membership(self):
        auth(self.client, self.owner)
        self.assertEqual(len(self.client.get("/api/projects/").data["results"]), 1)
        auth(self.client, self.outsider)
        self.assertEqual(len(self.client.get("/api/projects/").data["results"]), 0)
        self.assertEqual(self.client.get(f"/api/projects/{self.project.id}/").status_code, 404)

    def test_viewer_read_only(self):
        auth(self.client, self.viewer)
        self.assertEqual(self.client.get("/api/hypotheses/").status_code, 200)
        response = self.client.post("/api/hypotheses/", {
            "short_name": "H1", "project": self.project.id, "content": "c",
        })
        self.assertEqual(response.status_code, 403)

    def test_editor_can_create_and_cannot_manage_members(self):
        auth(self.client, self.editor)
        response = self.client.post("/api/hypotheses/", {
            "short_name": "H1", "project": self.project.id,
            "content": "Если X, то Y, потому что Z",
        })
        self.assertEqual(response.status_code, 201)
        members = self.client.post("/api/project-memberships/", {
            "user": self.viewer.id, "project": self.project.id, "role": "viewer",
        })
        self.assertEqual(members.status_code, 403)

    def test_owner_manages_members_and_only_owner_deletes_project(self):
        auth(self.client, self.owner)
        response = self.client.post("/api/project-memberships/", {
            "user": self.viewer.id, "project": self.project.id, "role": "viewer",
        })
        self.assertEqual(response.status_code, 201)
        auth(self.client, self.editor)
        self.assertEqual(self.client.delete(f"/api/projects/{self.project.id}/").status_code, 403)
        auth(self.client, self.owner)
        self.assertEqual(self.client.delete(f"/api/projects/{self.project.id}/").status_code, 204)
        self.assertEqual(len(self.client.get("/api/projects/").data["results"]), 0)

class HypothesisFlowTests(APITestCase):
    def setUp(self):
        self.editor = User.objects.create_user("editor", password="editor12345")
        self.project = Project.objects.create(title="Demo")
        ProjectMembership.objects.create(user=self.editor, project=self.project, role="editor")
        auth(self.client, self.editor)
        self.hypothesis = Hypothesis.objects.create(
            short_name="H1", project=self.project, content="Если X, то Y",
        )

    def test_full_hadi_flow(self):
        response = self.client.post(f"/api/hypotheses/{self.hypothesis.id}/actions/", {"content": "A"})
        self.assertEqual(response.status_code, 201)

        metric = self.client.post("/api/metrics/", {
            "name": "CR", "hypothesis": self.hypothesis.id,
            "metric_type": "integer", "target_value": 10,
        })
        self.assertEqual(metric.status_code, 201)
        value = self.client.post("/api/metric-values/", {"metric": metric.data["id"], "value": 5})
        self.assertEqual(value.status_code, 201)

        change = self.client.post(f"/api/hypotheses/{self.hypothesis.id}/change-status/",
                                  {"status": "inprogress"})
        self.assertEqual(change.status_code, 201)
        statuses = self.client.get(f"/api/hypothesis-statuses/?hypothesis={self.hypothesis.id}")
        self.assertEqual(statuses.data["count"], 1)

    def test_soft_delete_and_restore(self):
        self.assertEqual(self.client.delete(f"/api/hypotheses/{self.hypothesis.id}/").status_code, 204)
        self.assertEqual(len(self.client.get("/api/hypotheses/").data["results"]), 0)
        query = f"?show_deleted=1&project={self.project.id}"
        self.assertEqual(len(self.client.get(f"/api/hypotheses/{query}").data["results"]), 1)
        restore = self.client.post(f"/api/hypotheses/{self.hypothesis.id}/restore/")
        self.assertEqual(restore.status_code, 200)
        self.assertEqual(len(self.client.get("/api/hypotheses/").data["results"]), 1)

class AssistantTests(APITestCase):
    def setUp(self):
        self.editor = User.objects.create_user("editor", password="editor12345")
        self.project = Project.objects.create(title="Demo")
        ProjectMembership.objects.create(user=self.editor, project=self.project, role="editor")
        self.hypothesis = Hypothesis.objects.create(short_name="H1", project=self.project)
        auth(self.client, self.editor)

    def test_chat_message_and_stub_send(self):
        chat = self.client.post("/api/chats/", {"chat_name": "Чат", "hypothesis": self.hypothesis.id})
        self.assertEqual(chat.status_code, 201)
        chat_id = chat.data["id"]

        message = self.client.post(f"/api/chats/{chat_id}/messages/", {"message": "Привет"})
        self.assertEqual(message.status_code, 201)

        send = self.client.post(f"/api/chats/{chat_id}/send/")
        self.assertEqual(send.status_code, 200)
        self.assertEqual(send.data["provider"], "stub")

        history = self.client.get(f"/api/chat-messages/?chat={chat_id}")
        self.assertEqual(history.data["count"], 2)

class TeamTests(APITestCase):
    def test_creator_becomes_manager(self):
        owner = User.objects.create_user("owner", password="owner12345")
        editor = User.objects.create_user("editor", password="editor12345")
        auth(self.client, owner)
        team = self.client.post("/api/teams/", {"name": "Tribe", "description": "d"})
        self.assertEqual(team.status_code, 201)
        self.assertEqual(len(self.client.get("/api/teams/").data["results"]), 1)
        add = self.client.post("/api/team-memberships/", {
            "user": editor.id, "team": team.data["id"], "role": "supervisor",
        })
        self.assertEqual(add.status_code, 201)
        self.assertEqual(TeamMembership.objects.filter(team_id=team.data["id"]).count(), 2)

class RoleModelTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", password="owner12345")
        self.editor = User.objects.create_user("editor", password="editor12345")
        self.project = Project.objects.create(title="Demo")
        ProjectMembership.objects.create(user=self.owner, project=self.project, role="owner")
        ProjectMembership.objects.create(user=self.editor, project=self.project, role="editor")

    def test_last_owner_cannot_be_demoted_or_removed(self):
        auth(self.client, self.owner)
        membership_id = ProjectMembership.objects.get(user=self.owner, project=self.project).id

        response = self.client.patch(
            f"/api/project-memberships/{membership_id}/", {"role": "editor"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            self.client.delete(f"/api/project-memberships/{membership_id}/").status_code, 400)

        # добавляем второго владельца - после этого понижение первого разрешено
        second = User.objects.create_user("owner2", password="owner12345")
        self.client.post("/api/project-memberships/", {
            "user": second.id, "project": self.project.id, "role": "owner",
        })
        response = self.client.patch(
            f"/api/project-memberships/{membership_id}/", {"role": "editor"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ProjectMembership.objects.get(id=membership_id).role, "editor")

    def test_mutations_are_audited_in_user_actions(self):
        auth(self.client, self.editor)
        self.client.post("/api/hypotheses/", {
            "short_name": "H", "project": self.project.id, "content": "c",
        })
        self.assertTrue(UserActions.objects.filter(
            user=self.editor, action_type="create",
            hypothesis__short_name="H").exists())

    def test_users_list_scoped_to_shared_projects(self):
        outsider = User.objects.create_user("outsider", password="outsider12345")
        auth(self.client, self.editor)
        usernames = [u["username"] for u in self.client.get("/api/users/").data["results"]]
        self.assertIn("owner", usernames)
        self.assertNotIn("outsider", usernames)
