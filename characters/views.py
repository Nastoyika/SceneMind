from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import DatabaseError, transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CharacterEditForm, CharacterForm, InitialRelationshipForm
from .models import CharacterTemplate


def home(request):
    featured = CharacterTemplate.objects.filter(source_kind="demo", is_archived=False).order_by("id")[:3]
    return render(request, "characters/home.html", {"featured": featured})


def catalog(request):
    query = request.GET.get("q", "").strip()[:100]
    characters = CharacterTemplate.objects.filter(is_archived=False).exclude(
        source_kind="local", owner__isnull=True,
    ).select_related("owner")
    if query:
        characters = characters.filter(search_text__contains=query.casefold())
    characters = characters.order_by("source_kind", "id")
    return render(request, "characters/catalog.html", {"characters": characters, "query": query})


def detail(request, pk):
    character = get_object_or_404(
        CharacterTemplate.objects.exclude(source_kind="local", owner__isnull=True).select_related("owner"),
        pk=pk, is_archived=False,
    )
    return render(request, "characters/detail.html", {"character": character, "can_edit": character.owner_id == request.user.pk and character.source_kind == "local"})


def photo(request, pk):
    character = get_object_or_404(
        CharacterTemplate.objects.exclude(source_kind="local", owner__isnull=True),
        pk=pk, is_archived=False,
    )
    if not character.photo:
        raise Http404
    try:
        return FileResponse(character.photo.open("rb"))
    except OSError:
        raise Http404


@login_required
def mine(request):
    characters = CharacterTemplate.objects.filter(owner=request.user, source_kind="local", is_archived=False)
    return render(request, "characters/mine.html", {"characters": characters})


@login_required
def create(request):
    form = CharacterForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            character = form.save(commit=False)
            character.owner = request.user
            character.save()
        except DatabaseError:
            form.add_error(None, "Не удалось сохранить персонажа. Попробуйте ещё раз.")
        else:
            return redirect(character)
    return render(request, "characters/form.html", {"form": form, "title": "Создать персонажа"})


@login_required
def edit(request, pk):
    character = get_object_or_404(CharacterTemplate, pk=pk, owner=request.user, source_kind="local", is_archived=False)
    form = CharacterEditForm(request.POST or None, request.FILES or None, instance=character)
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
        except DatabaseError:
            form.add_error(None, "Не удалось сохранить изменения. Попробуйте ещё раз.")
        else:
            return redirect(character)
    return render(request, "characters/form.html", {"form": form, "title": "Изменить персонажа", "character": character})


@login_required
def initial_relationships(request, pk):
    character = get_object_or_404(CharacterTemplate, pk=pk, owner=request.user, source_kind="local", is_archived=False)
    form = InitialRelationshipForm(request.POST or None, instance=character)
    if request.method == "POST" and form.is_valid():
        if form.has_changed():
            character = form.save(commit=False)
            character.relationship_revision += 1
            try:
                character.save()
            except DatabaseError:
                form.add_error(None, "Не удалось сохранить отношения. Попробуй ещё раз.")
            else:
                return redirect(character)
        else:
            return redirect(character)
    return render(request, "characters/relationships.html", {"form": form, "character": character})


@login_required
def delete(request, pk):
    character = get_object_or_404(CharacterTemplate, pk=pk, owner=request.user, source_kind="local", is_archived=False)
    story_count = character.stories.count()
    if request.method == "POST":
        try:
            photo_name = character.photo.name
            photo_storage = character.photo.storage
            with transaction.atomic():
                character.stories.all().delete()
                character.delete()
                if photo_name:
                    transaction.on_commit(lambda: photo_storage.delete(photo_name), robust=True)
        except DatabaseError:
            return render(request, "characters/delete.html", {"character": character, "story_count": story_count, "error": "Не удалось удалить персонажа. Попробуйте ещё раз."}, status=500)
        messages.success(request, f"Персонаж «{character.name}» и связанные с ним истории удалены.")
        return redirect("characters:mine")
    return render(request, "characters/delete.html", {"character": character, "story_count": story_count})
