import json

from django import template
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def safe_json(value):
    """تحويل قيمة بايثون لـ JSON آمن داخل <script>"""
    return mark_safe(json.dumps(value).replace("</", "<\\/"))
