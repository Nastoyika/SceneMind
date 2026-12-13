from django import forms

from .models import MemoryFact, RelationshipState, RoleplaySession


class MessageForm(forms.Form):
    content = forms.CharField(
        label="Твоя реплика",
        max_length=4000,
        widget=forms.Textarea(attrs={
            "rows": 3,
            "placeholder": "Ваш ответ продолжит историю…",
            "autofocus": True,
        }),
        error_messages={"required": "Напиши сообщение перед отправкой."},
    )


class StorySettingsForm(forms.ModelForm):
    class Meta:
        model = RoleplaySession
        fields = ["scene_place", "opening_situation", "world_rules", "canon_override"]
        labels = {
            "scene_place": "Место действия",
            "opening_situation": "Исходная ситуация",
            "world_rules": "Правила мира",
            "canon_override": "Авторский канон этой истории",
        }
        widgets = {
            "scene_place": forms.Textarea(attrs={"rows": 3}),
            "opening_situation": forms.Textarea(attrs={"rows": 3}),
            "world_rules": forms.Textarea(attrs={"rows": 4}),
            "canon_override": forms.Textarea(attrs={"rows": 5}),
        }


class StoryTitleForm(forms.ModelForm):
    class Meta:
        model = RoleplaySession
        fields = ["title"]
        labels = {"title": "Название истории"}
        widgets = {"title": forms.TextInput(attrs={"placeholder": "Например, Первая встреча"})}


class MemoryFactForm(forms.ModelForm):
    class Meta:
        model = MemoryFact
        fields = ["text", "include_in_context"]
        labels = {"text": "Важный факт", "include_in_context": "Учитывать в следующих ответах персонажа"}
        widgets = {"text": forms.Textarea(attrs={"rows": 4, "placeholder": "Что произошло в этой истории?"})}

    def clean_text(self):
        text = self.cleaned_data["text"].strip()
        if not text:
            raise forms.ValidationError("Запиши факт перед сохранением.")
        return text


class RelationshipForm(forms.ModelForm):
    class Meta:
        model = RelationshipState
        fields = ["trust", "friendship", "romance"]
        labels = {"trust": "Доверие", "friendship": "Дружба / враждебность", "romance": "Романтика"}
        widgets = {
            "trust": forms.NumberInput(attrs={"min": -100, "max": 100, "step": 1}),
            "friendship": forms.NumberInput(attrs={"min": -100, "max": 100, "step": 1}),
            "romance": forms.NumberInput(attrs={"min": -100, "max": 100, "step": 1}),
        }
