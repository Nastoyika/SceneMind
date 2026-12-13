from django.core.validators import MaxValueValidator, MinValueValidator
from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse

from characters.models import CharacterTemplate


class RoleplaySession(models.Model):
    character = models.ForeignKey(CharacterTemplate, on_delete=models.PROTECT, related_name="stories")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="roleplay_sessions")
    title = models.CharField(max_length=160, blank=True)
    scene_place = models.TextField(blank=True)
    opening_situation = models.TextField(blank=True)
    world_rules = models.TextField(blank=True)
    canon_override = models.TextField(blank=True)
    interaction_mode = models.CharField(max_length=20, default="chat")
    content_mode = models.CharField(max_length=10, default="SFW")
    initial_relationship_type = models.CharField(max_length=25, default="strangers")
    initial_relationship_custom_label = models.CharField(max_length=120, blank=True)
    relationship_backstory_snapshot = models.TextField(blank=True)
    initial_friendship_snapshot = models.IntegerField(default=0)
    initial_trust_snapshot = models.IntegerField(default=0)
    initial_romance_snapshot = models.IntegerField(default=0)
    allow_user_relationship_override_snapshot = models.BooleanField(default=True)
    relationship_revision_snapshot = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(condition=Q(initial_friendship_snapshot__gte=-100, initial_friendship_snapshot__lte=100), name="story_friendship_range"),
            models.CheckConstraint(condition=Q(initial_trust_snapshot__gte=-100, initial_trust_snapshot__lte=100), name="story_trust_range"),
            models.CheckConstraint(condition=Q(initial_romance_snapshot__gte=-100, initial_romance_snapshot__lte=100), name="story_romance_range"),
        ]

    def __str__(self):
        return self.display_title

    @property
    def display_title(self):
        return self.title or f"{self.character.name} — {self.created_at:%d.%m.%Y %H:%M}"

    def get_absolute_url(self):
        return reverse("stories:detail", args=[self.pk])


class RelationshipState(models.Model):
    story = models.OneToOneField(RoleplaySession, on_delete=models.CASCADE, related_name="relationships", primary_key=True)
    trust = models.IntegerField(default=0, validators=[MinValueValidator(-100), MaxValueValidator(100)])
    friendship = models.IntegerField(default=0, validators=[MinValueValidator(-100), MaxValueValidator(100)])
    romance = models.IntegerField(default=0, validators=[MinValueValidator(-100), MaxValueValidator(100)])

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(trust__gte=-100, trust__lte=100), name="state_trust_range"),
            models.CheckConstraint(condition=Q(friendship__gte=-100, friendship__lte=100), name="state_friendship_range"),
            models.CheckConstraint(condition=Q(romance__gte=-100, romance__lte=100), name="state_romance_range"),
        ]

    @property
    def trust_percent(self):
        return (self.trust + 100) // 2

    @property
    def friendship_percent(self):
        return (self.friendship + 100) // 2

    @property
    def romance_percent(self):
        return (self.romance + 100) // 2


class Message(models.Model):
    ROLE_CHOICES = [("user", "Пользователь"), ("character", "Персонаж")]
    STATUS_CHOICES = [("waiting", "Ожидание"), ("success", "Готово"), ("error", "Ошибка")]

    story = models.ForeignKey(RoleplaySession, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="success")
    request_key = models.CharField(max_length=64, blank=True)
    error_text = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["story", "request_key"],
                condition=Q(role="user") & ~Q(request_key=""),
                name="unique_user_request_per_story",
            ),
        ]

    def __str__(self):
        return f"{self.get_role_display()}: {self.content[:40]}"


class MemoryFact(models.Model):
    story = models.ForeignKey(RoleplaySession, on_delete=models.CASCADE, related_name="memory_facts")
    text = models.TextField()
    include_in_context = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return self.text[:60]


class StoryWarning(models.Model):
    story = models.ForeignKey(RoleplaySession, on_delete=models.CASCADE, related_name="warnings")
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="warnings")
    memory_fact = models.ForeignKey(MemoryFact, on_delete=models.SET_NULL, null=True, blank=True)
    rule_text = models.TextField()
    explanation = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
