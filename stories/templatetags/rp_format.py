"""Безопасное отображение коротких RP-действий между одинарными звёздочками."""

import re

from django import template
from django.utils.html import escape, format_html
from django.utils.safestring import mark_safe


register = template.Library()
ACTION = re.compile(r"(?<![\w*])\*([^*\r\n]+)\*(?![\w*])")


@register.filter
def rp_text(value):
    text = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    rendered = []
    end = 0
    for match in ACTION.finditer(text):
        rendered.append(str(escape(text[end:match.start()])).replace("\n", "<br>"))
        rendered.append(str(format_html("<em>{}</em>", match.group(1))))
        end = match.end()
    rendered.append(str(escape(text[end:])).replace("\n", "<br>"))
    return mark_safe("".join(rendered))
