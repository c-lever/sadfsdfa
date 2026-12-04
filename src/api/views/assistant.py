from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from api.base import ScopedModelViewSet, ScopedReadOnlyViewSet, SoftDeleteMixin
from api.filters import AssistantFunctionFilter, ChatFilter, ChatMessageFilter
from api.models import AssistantFunction, ChatWithAssistant, RequestToAssistant
from api.permissions import AssistantFunctionPermission
from api.serializers import (
    AssistantFunctionSerializer, ChatWithAssistantSerializer, RequestToAssistantSerializer,
)
from api.services import ask_assistant

class AssistantFunctionViewSet(SoftDeleteMixin, viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated, AssistantFunctionPermission]
    serializer_class = AssistantFunctionSerializer
    queryset = AssistantFunction.objects.all()
    model = AssistantFunction
    filterset_class = AssistantFunctionFilter
    ordering = ["id"]
    ordering_fields = ["id", "name", "last_updated"]
    search_fields = ["name", "description"]

    def get_queryset(self):
        user = self.request.user
        queryset = AssistantFunction.objects.filter(deleted=False)
        if user.is_superuser:
            return queryset
        return queryset.filter(Q(is_public=True) | Q(author=user))

    def perform_create(self, serializer):
        serializer.save(author=self.request.user, last_updated=timezone.now())

    def perform_update(self, serializer):
        serializer.save(last_updated=timezone.now())

    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        obj = get_object_or_404(AssistantFunction, pk=pk)
        if not (request.user.is_superuser or obj.author_id == request.user.id):
            return Response({"detail": "Только автор может восстановить функцию."},
                            status=status.HTTP_403_FORBIDDEN)
        obj.deleted = False
        obj.save(update_fields=["deleted"])
        return Response(self.get_serializer(obj).data)

class ChatViewSet(ScopedModelViewSet):
    scope = "hypothesis"
    soft_delete = False
    serializer_class = ChatWithAssistantSerializer
    queryset = ChatWithAssistant.objects.select_related("hypothesis", "hypothesis__project", "function")
    model = ChatWithAssistant
    filterset_class = ChatFilter
    ordering_fields = ["id", "created_at"]
    search_fields = ["chat_name"]

    def perform_create(self, serializer):
        serializer.save(created_at=timezone.now())

    @action(detail=True, methods=["get", "post"])
    def messages(self, request, pk=None):
        chat = self.get_object()
        if request.method == "GET":
            queryset = chat.requesttoassistant_set.order_by("-recieved_at", "-id")
            page = self.paginate_queryset(queryset)
            return self.get_paginated_response(RequestToAssistantSerializer(page, many=True).data)
        message = (request.data.get("message") or "").strip()
        if not message:
            return Response({"message": ["Поле message обязательно."]},
                            status=status.HTTP_400_BAD_REQUEST)
        msg = RequestToAssistant.objects.create(
            chat=chat, role="user", message=message,
            recieved_at=timezone.now(), message_type="user",
        )
        return Response(RequestToAssistantSerializer(msg).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def send(self, request, pk=None):
        chat = self.get_object()
        if chat.closed:
            return Response({"detail": "Чат закрыт для новых сообщений."},
                            status=status.HTTP_400_BAD_REQUEST)
        message = (request.data.get("message") or "").strip()
        if message:
            RequestToAssistant.objects.create(
                chat=chat, role="user", message=message,
                recieved_at=timezone.now(), message_type="user",
            )
        return Response(ask_assistant(chat), status=status.HTTP_200_OK)

class RequestToAssistantViewSet(ScopedReadOnlyViewSet):
    scope = "chat"
    soft_delete = False
    serializer_class = RequestToAssistantSerializer
    queryset = RequestToAssistant.objects.select_related(
        "chat", "chat__hypothesis", "chat__hypothesis__project").order_by("-recieved_at", "-id")
    filterset_class = ChatMessageFilter
    ordering_fields = ["id", "recieved_at"]
    search_fields = ["message"]
