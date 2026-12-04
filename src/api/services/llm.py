import json
import requests
from django.conf import settings
from django.utils import timezone
from api.models import (
    Action, Data, GlobalProperties, HypothesisMetric, Insight, OpenAIHistory,
    RequestToAssistant,
)

def _get_global(prop_type):
    obj = GlobalProperties.objects.filter(property_type=prop_type).order_by("-updated_at").first()
    if not obj:
        return None
    if obj.property_value_text:
        return obj.property_value_text
    if obj.property_value_int:
        return str(obj.property_value_int)
    return None

def build_hypothesis_context(hypothesis):
    lines = [
        f"Проект: {hypothesis.project.title}",
        f"Гипотеза: {hypothesis.short_name}",
        "",
        "Формулировка:",
        hypothesis.content or "—",
    ]
    actions = Action.objects.filter(hypothesis=hypothesis, deleted=False)[:20]
    if actions:
        lines.append("\nДействия (A):")
        lines += [f"- {a.content}" for a in actions]
    data_items = Data.objects.filter(hypothesis=hypothesis, deleted=False)[:20]
    if data_items:
        lines.append("\nДанные (D):")
        lines += [f"- {d.content}" for d in data_items]
    insights = Insight.objects.filter(hypothesis=hypothesis, deleted=False)[:20]
    if insights:
        lines.append("\nИнсайты (I):")
        lines += [f"- {i.content}" for i in insights]
    metrics = HypothesisMetric.objects.filter(hypothesis=hypothesis, deleted=False)[:20]
    if metrics:
        lines.append("\nМетрики:")
        lines += [f"- {m.name} (тип {m.metric_type}, цель {m.target_value})" for m in metrics]
    return "\n".join(lines)

def _call_llm(messages):
    api_key = settings.LLM_API_KEY or _get_global("openai_key")
    base_url = (settings.LLM_BASE_URL or "https://api.openai.com/v1").rstrip("/")
    model = settings.LLM_MODEL or _get_global("gpt_type") or "gpt-4o-mini"

    if not api_key:
        stub = ("[Заглушка] Ключ LLM не настроен (переменная LLM_API_KEY или запись "
                "GlobalProperties с типом openai_key). Здесь будет ответ модели.")
        return stub, "stub"

    try:
        response = requests.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "temperature": 0.3},
            timeout=60,
        )
        response.raise_for_status()
        answer = response.json()["choices"][0]["message"]["content"]
        return answer, model
    except Exception as exc:
        return f"[Ошибка обращения к LLM: {exc}]", "error"

def ask_assistant(chat, extra_user_message=None):
    function = chat.function
    messages = []
    if function and function.system_prompt:
        messages.append({"role": "system", "content": function.system_prompt})
    if function and function.send_context:
        messages.append({
            "role": "system",
            "content": "Контекст гипотезы:\n" + build_hypothesis_context(chat.hypothesis),
        })

    limit = chat.context_length or settings.ASSISTANT_DEFAULT_CONTEXT_LENGTH
    history = chat.requesttoassistant_set.order_by("-recieved_at", "-id").values("role", "message")[:limit]
    for item in reversed(list(history)):
        role = "assistant" if item["role"] == "assistant" else "user"
        messages.append({"role": role, "content": item["message"]})
    if extra_user_message:
        messages.append({"role": "user", "content": extra_user_message})

    answer, provider = _call_llm(messages)
    OpenAIHistory.objects.create(
        recieved_at=timezone.now(),
        input=json.dumps(messages, ensure_ascii=False),
        result=answer,
    )
    reply = RequestToAssistant.objects.create(
        chat=chat, role="assistant", message=answer, recieved_at=timezone.now(),
    )
    return {"answer": answer, "provider": provider, "message_id": reply.id}
