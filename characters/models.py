from django.core.validators import MaxValueValidator, MinValueValidator
from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse


class CharacterTemplate(models.Model):
    SOURCE_CHOICES = [("local", "Свой"), ("demo", "Демонстрационный")]
    RELATIONSHIP_CHOICES = [
        ("strangers", "Незнакомцы"), ("friends", "Друзья"),
        ("enemies", "Враги"), ("lovers", "Возлюбленные"),
        ("friends_with_benefits", "Друзья с привилегиями"),
        ("enemies_in_love", "Враги в любви"),
        ("after_betrayal", "После предательства"), ("other", "Другой"),
    ]

    name = models.CharField("Имя", max_length=120)
    description = models.TextField("Описание", blank=True, max_length=2000)
    search_text = models.TextField(default="", editable=False, db_index=True)
    personality = models.TextField("Характер", blank=True, max_length=2000)
    first_message = models.TextField("Первое сообщение персонажа", blank=True)
    canonical_rules = models.TextField("Исходный канон", blank=True)
    avatar_path = models.CharField(max_length=255, blank=True)
    photo = models.ImageField("Фото персонажа", upload_to="character_photos/", blank=True)
    source_kind = models.CharField(max_length=5, choices=SOURCE_CHOICES, default="local")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="characters")
    is_archived = models.BooleanField(default=False)
    initial_relationship_type = models.CharField(max_length=25, choices=RELATIONSHIP_CHOICES, default="strangers")
    initial_relationship_custom_label = models.CharField(max_length=120, blank=True)
    initial_relationship_backstory = models.TextField(blank=True)
    initial_friendship = models.IntegerField(default=0, validators=[MinValueValidator(-100), MaxValueValidator(100)])
    initial_trust = models.IntegerField(default=0, validators=[MinValueValidator(-100), MaxValueValidator(100)])
    initial_romance = models.IntegerField(default=0, validators=[MinValueValidator(-100), MaxValueValidator(100)])
    allow_user_relationship_override = models.BooleanField(default=True)
    relationship_revision = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "id"]
        constraints = [
            models.CheckConstraint(condition=Q(initial_friendship__gte=-100, initial_friendship__lte=100), name="character_friendship_range"),
            models.CheckConstraint(condition=Q(initial_trust__gte=-100, initial_trust__lte=100), name="character_trust_range"),
            models.CheckConstraint(condition=Q(initial_romance__gte=-100, initial_romance__lte=100), name="character_romance_range"),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.search_text = f"{self.name} {self.description}".casefold()
        update_fields = kwargs.get("update_fields")
        if update_fields is not None and {"name", "description"} & set(update_fields):
            kwargs["update_fields"] = set(update_fields) | {"search_text"}
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("characters:detail", args=[self.pk])
