# templatetags/custom_filters.py
from django import template

register = template.Library()

@register.filter
def get_item(value, key):
    """Safe dictionary access filter"""
    if isinstance(value, dict):
        return value.get(key)
    try:
        return value[key]
    except (TypeError, KeyError, AttributeError):
        return None