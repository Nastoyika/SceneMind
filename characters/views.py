from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import DatabaseError
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CharacterEditForm, CharacterForm, InitialRelationshipForm
from .models import CharacterTemplate


def home(request):
    featured = CharacterTemplate.objects.filter(source_kind="demo", is_archived=False).order_by("id")[:3]
    return render(request, "characters/home.html", {"featured": featured})


def catalog(request):
    query = request.GET.get("q", "").strip()[:100]
    characters = CharacterTemplate.objects.filter(source_kind="demo", is_archived=False)
    if request.user.is_authenticated:
        characters = CharacterTemplate.objects.filter(
            Q(source_kind="demo") | Q(source_kind="local", owner=request.user), is_archived=False,
        )
    if query:
        characters = characters.filter(search_text__contains=query.casefold())
    characters = characters.order_by("source_kind", "id")
    return render(request, "characters/catalog.html", {"characters": characters, "query": query})


def detail(request, pk):
    visible = CharacterTemplate.objects.filter(source_kind="demo", is_archived=False)
    if request.user.is_authenticated:
        visible = CharacterTemplate.objects.filter(
            Q(source_kind="demo", is_archived=False) | Q(source_kind="local", owner=request.user, is_archived=False),
        )
    character = get_object_or_404(visible, pk=pk)
    return render(request, "characters/detail.html", {"character": character, "can_edit": character.owner_id == request.user.pk and character.source_kind == "local"})


def photo(request, pk):
    character = get_object_or_404(CharacterTemplate, pk=pk)
    if character.source_kind != "demo" and character.owner_id != request.user.pk:
        raise Http404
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
    if request.method == "POST":
        try:
            character.is_archived = True
            character.save(update_fields=["is_archived", "updated_at"])
        except DatabaseError:
            return render(request, "characters/delete.html", {"character": character, "error": "Не удалось удалить персонажа. Попробуйте ещё раз."}, status=500)
        messages.success(request, f"Персонаж «{character.name}» удалён из активных карточек. Существующие истории сохранены.")
        return redirect("characters:mine")
    return render(request, "characters/delete.html", {"character": character})
