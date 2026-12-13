from django import forms

from .models import CharacterTemplate


class CharacterForm(forms.ModelForm):
    name = forms.CharField(
        label="Имя",
        max_length=120,
        error_messages={"required": "Укажите имя персонажа."},
        widget=forms.TextInput(attrs={"placeholder": "Например, Лира Вейл", "autocomplete": "off"}),
    )

    class Meta:
        model = CharacterTemplate
        fields = ["name", "photo", "description", "personality", "first_message"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Например, Лира Вейл", "autocomplete": "off"}),
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "Кем является персонаж?"}),
            "personality": forms.Textarea(attrs={"rows": 4, "placeholder": "Какой у него характер?"}),
            "first_message": forms.Textarea(attrs={"rows": 5, "placeholder": "Необязательное вступление от лица персонажа. Действия можно выделить *звёздочками*."}),
            "photo": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("Укажите имя персонажа.")
        return name

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo and hasattr(photo, "image"):
            if photo.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Фотография должна быть не больше 5 МБ.")
            if photo.image.format not in {"JPEG", "PNG", "WEBP"}:
                raise forms.ValidationError("Загрузите JPG, PNG или WebP.")
            width, height = photo.image.size
            if width > 4096 or height > 4096:
                raise forms.ValidationError("Размер изображения не должен превышать 4096 × 4096 пикселей.")
        return photo


class CharacterEditForm(CharacterForm):
    class Meta(CharacterForm.Meta):
        fields = CharacterForm.Meta.fields + ["canonical_rules"]
        widgets = {
            **CharacterForm.Meta.widgets,
            "canonical_rules": forms.Textarea(attrs={"rows": 5, "placeholder": "Какие правила и факты принадлежат исходному миру персонажа?"}),
        }


class InitialRelationshipForm(forms.ModelForm):
    class Meta:
        model = CharacterTemplate
        fields = [
            "initial_relationship_type", "initial_relationship_custom_label",
            "initial_relationship_backstory", "initial_trust", "initial_friendship",
            "initial_romance", "allow_user_relationship_override",
        ]
        labels = {
            "initial_relationship_type": "Тип отношений",
            "initial_relationship_custom_label": "Свой вариант отношений",
            "initial_relationship_backstory": "Предыстория отношений",
            "initial_trust": "Доверие (−100…+100)",
            "initial_friendship": "Дружба / враждебность (−100…+100)",
            "initial_romance": "Романтика (−100…+100)",
            "allow_user_relationship_override": "Разрешить вручную менять отношения в истории",
        }
        widgets = {
            "initial_relationship_backstory": forms.Textarea(attrs={"rows": 4}),
            "initial_trust": forms.NumberInput(attrs={"min": -100, "max": 100}),
            "initial_friendship": forms.NumberInput(attrs={"min": -100, "max": 100}),
            "initial_romance": forms.NumberInput(attrs={"min": -100, "max": 100}),
        }

    def clean(self):
        data = super().clean()
        if data.get("initial_relationship_type") == "other" and not data.get("initial_relationship_custom_label", "").strip():
            self.add_error("initial_relationship_custom_label", "Укажи название своего варианта.")
        return data
