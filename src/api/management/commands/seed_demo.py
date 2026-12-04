from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone
from api.models import (
    Action, AssistantFunction, ChatWithAssistant, Data, Hypothesis,
    HypothesisMetric, HypothesisMetricValues, HypothesisStatus, Insight,
    Project, ProjectMembership, RequestToAssistant, Team, TeamMembership,
)

USERS = [
    ("owner", "owner12345", "Ольга", "Владельцева"),
    ("editor", "editor12345", "Евгений", "Редакторов"),
    ("viewer", "viewer12345", "Виктория", "Наблюдательновна"),
]

DEMO_HYPOTHESES = [
    ("Упростим онбординг",
     "Если упростить форму регистрации до двух полей, то конверсия в регистрацию вырастет на 15%, "
     "потому что уменьшится количество барьеров на входе."),
    ("Добавим онбординг-тур",
     "Если добавить интерактивный тур по продукту для новых пользователей, то retention 7-го дня "
     "вырастет, потому что пользователь быстрее увидит ценность продукта."),
    ("Изменим CTA на лендинге",
     "Если заменить кнопку 'Попробовать' на 'Начать бесплатно', то CTR вырастет, "
     "потому что снижается страх обязательств."),
]

class Command(BaseCommand):
    help = "Создаёт демо-данные для быстрого знакомства с API."

    def handle(self, *args, **options):
        users = {}
        for username, password, first_name, last_name in USERS:
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={"email": f"{username}@example.com",
                          "first_name": first_name, "last_name": last_name},
            )
            user.set_password(password)
            user.save()
            users[username] = user

        project, _ = Project.objects.get_or_create(
            title="Демо-проект HADI",
            defaults={
                "description": "Учебный проект для демонстрации возможностей портала.",
                "content": "Портал для продукт-менеджеров: гипотезы, эксперименты, аналитика.",
            },
        )
        for username, role in (("owner", "owner"), ("editor", "editor"), ("viewer", "viewer")):
            ProjectMembership.objects.get_or_create(
                user=users[username], project=project, defaults={"role": role})

        hypotheses = []
        for name, content in DEMO_HYPOTHESES:
            hypothesis, _ = Hypothesis.objects.get_or_create(
                short_name=name, project=project, defaults={"content": content})
            hypotheses.append(hypothesis)

        now = timezone.now()
        for status_value, hypothesis in zip(("inprogress", "accepted", "changed"), hypotheses):
            HypothesisStatus.objects.create(
                hypothesis=hypothesis, status=status_value,
                changing_time=now, author=users["editor"])

        Action.objects.get_or_create(hypothesis=hypotheses[0], content="Собрать текущую воронку онбординга")
        Action.objects.get_or_create(hypothesis=hypotheses[0], content="Сделать A/B-тест новой формы")
        Data.objects.get_or_create(hypothesis=hypotheses[0], content="Конверсия формы сейчас 12%")
        Insight.objects.get_or_create(hypothesis=hypotheses[0], content="Пользователи падают на шаге ввода e-mail")

        metric, _ = HypothesisMetric.objects.get_or_create(
            name="Конверсия в регистрацию", hypothesis=hypotheses[0],
            defaults={"metric_type": "float", "target_value": 0.15,
                      "description": "Доля посетителей, завершивших регистрацию"})
        HypothesisMetricValues.objects.create(metric=metric, value=0.12, updated_at=now)
        HypothesisMetricValues.objects.create(metric=metric, value=0.13, updated_at=now)

        function, _ = AssistantFunction.objects.get_or_create(
            name="Аналитик гипотез",
            defaults={
                "user_prompt": "",
                "system_prompt": "Ты - помощник продукт-менеджера. Помогай формулировать и критиковать "
                                 "гипотезы по методологии HADI (Hypothesis, Action, Data, Insight). "
                                 "Отвечай кратко и по делу.",
                "send_context": True,
                "send_to_llm_instantly": True,
                "description": "Базовая функция для работы с гипотезами",
                "author": users["owner"],
                "is_public": True,
                "last_updated": now,
            },
        )
        chat, _ = ChatWithAssistant.objects.get_or_create(
            chat_name="Чат по онбордингу", hypothesis=hypotheses[0],
            defaults={"function": function, "context_length": 20, "created_at": now},
        )
        RequestToAssistant.objects.get_or_create(
            chat=chat, role="user", message="Помоги улучшить формулировку гипотезы",
            defaults={"recieved_at": now, "message_type": "user"})

        team, _ = Team.objects.get_or_create(name="Product Tribe",
                                             defaults={"description": "Продуктовые команды"})
        for username, role in (("owner", "manager"), ("editor", "supervisor")):
            TeamMembership.objects.get_or_create(
                user=users[username], team=team, defaults={"role": role})

        self.stdout.write(self.style.SUCCESS("Демо-данные созданы."))
        self.stdout.write("Логины: owner / editor / viewer; пароли: owner12345 / editor12345 / viewer12345")
