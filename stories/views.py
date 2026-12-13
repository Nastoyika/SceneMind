from uuid import UUID, uuid4
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import DatabaseError, transaction
from django.db.models import Max
from django.http import HttpResponseForbidden, HttpResponseServerError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from characters.models import CharacterTemplate
from .forms import MemoryFactForm, MessageForm, RelationshipForm, StorySettingsForm, StoryTitleForm
from .models import MemoryFact, Message, RoleplaySession
from .services import complete_reply, create_story


@login_required
def index(request):
    stories = RoleplaySession.objects.filter(owner=request.user).select_related("character").annotate(last_message_at=Max("messages__created_at")).order_by("-created_at", "-id")
    return render(request, "stories/index.html", {"stories": stories})


@require_POST
def start(request, character_id):
    from django.db.models import Q
    character = get_object_or_404(CharacterTemplate.objects.filter(
        Q(source_kind="demo") | Q(source_kind="local", owner=request.user) if request.user.is_authenticated else Q(source_kind="demo"),
        is_archived=False,
    ), pk=character_id)
    if not request.user.is_authenticated:
        return redirect(f"{reverse('accounts:login')}?{urlencode({'next': character.get_absolute_url()})}")
    try:
        story = create_story(character, request.user)
    except DatabaseError:
        return HttpResponseServerError("Не удалось начать историю. Попробуйте ещё раз.")
    return redirect(story)


@login_required
def detail(request, pk):
    story = get_object_or_404(RoleplaySession.objects.select_related("character", "relationships"), pk=pk, owner=request.user)
    return render_story(request, story, MessageForm())


@login_required
def settings(request, pk):
    story = get_object_or_404(RoleplaySession.objects.select_related("character"), pk=pk, owner=request.user)
    form = StorySettingsForm(request.POST or None, instance=story)
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
        except DatabaseError:
            form.add_error(None, "Не удалось сохранить настройки. Попробуй ещё раз.")
        else:
            return redirect(story)
    return render(request, "stories/settings.html", {"story": story, "form": form})


@login_required
def memory(request, pk):
    story = get_object_or_404(RoleplaySession.objects.select_related("character"), pk=pk, owner=request.user)
    form = MemoryFactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        fact = form.save(commit=False)
        fact.story = story
        try:
            fact.save()
        except DatabaseError:
            form.add_error(None, "Не удалось сохранить факт. Попробуй ещё раз.")
        else:
            return redirect("stories:memory", pk=pk)
    return render(request, "stories/memory.html", {
        "story": story, "facts": story.memory_facts.all(), "form": form,
    })


@login_required
def edit_memory(request, pk, fact_id):
    story = get_object_or_404(RoleplaySession.objects.select_related("character"), pk=pk, owner=request.user)
    fact = get_object_or_404(MemoryFact, pk=fact_id, story=story)
    form = MemoryFactForm(request.POST or None, instance=fact)
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
        except DatabaseError:
            form.add_error(None, "Не удалось изменить факт. Попробуй ещё раз.")
        else:
            return redirect("stories:memory", pk=pk)
    return render(request, "stories/memory_form.html", {"story": story, "form": form})


@login_required
def delete_memory(request, pk, fact_id):
    story = get_object_or_404(RoleplaySession.objects.select_related("character"), pk=pk, owner=request.user)
    fact = get_object_or_404(MemoryFact, pk=fact_id, story=story)
    if request.method == "POST":
        fact.delete()
        return redirect("stories:memory", pk=pk)
    return render(request, "stories/memory_delete.html", {"story": story, "fact": fact})


@login_required
def relationships(request, pk):
    story = get_object_or_404(RoleplaySession.objects.select_related("character", "relationships"), pk=pk, owner=request.user)
    allowed = story.allow_user_relationship_override_snapshot
    if request.method == "POST" and not allowed:
        return HttpResponseForbidden("Автор персонажа запретил ручное изменение отношений в этой истории.")
    form = RelationshipForm(request.POST or None, instance=story.relationships)
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
        except DatabaseError:
            form.add_error(None, "Не удалось сохранить отношения. Попробуй ещё раз.")
        else:
            return redirect(story)
    return render(request, "stories/relationships.html", {
        "story": story, "form": form, "allowed": allowed,
    })


@login_required
def delete_story(request, pk):
    story = get_object_or_404(RoleplaySession.objects.select_related("character"), pk=pk, owner=request.user)
    if request.method == "POST":
        try:
            with transaction.atomic():
                story.delete()
        except DatabaseError:
            return render(request, "stories/delete.html", {
                "story": story, "error": "Не удалось удалить историю. Попробуй ещё раз.",
            }, status=500)
        messages.success(request, "История удалена.")
        return redirect("stories:index")
    return render(request, "stories/delete.html", {"story": story})


def render_story(request, story, form, status=200):
    return render(request, "stories/detail.html", {
        "story": story,
        "chat_messages": story.messages.prefetch_related("warnings"),
        "form": form,
        "request_key": str(uuid4()),
    }, status=status)


@require_POST
@login_required
def send(request, pk):
    story = get_object_or_404(RoleplaySession.objects.select_related("character", "relationships"), pk=pk, owner=request.user)
    form = MessageForm(request.POST)
    try:
        key = str(UUID(request.POST.get("request_key", "")))
    except ValueError:
        form.add_error(None, "Обнови страницу и попробуй отправить ещё раз.")
    if not form.is_valid():
        return render_story(request, story, form, status=400)

    user_message, created = Message.objects.get_or_create(
        story=story,
        role="user",
        request_key=key,
        defaults={"content": form.cleaned_data["content"], "status": "waiting"},
    )
    if created:
        complete_reply(user_message)
    return redirect(story)


@require_POST
@login_required
def retry(request, pk, message_id):
    story = get_object_or_404(RoleplaySession, pk=pk, owner=request.user)
    user_message = get_object_or_404(Message, pk=message_id, story=story, role="user")
    claimed = Message.objects.filter(pk=user_message.pk, status="error").update(
        status="waiting", error_text=""
    )
    if claimed:
        complete_reply(user_message)
    return redirect(story)


@login_required
def rename(request, pk):
    story = get_object_or_404(RoleplaySession, pk=pk, owner=request.user)
    form = StoryTitleForm(request.POST or None, instance=story)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Название истории сохранено.")
        return redirect("stories:index")
    return render(request, "stories/rename.html", {"story": story, "form": form})
