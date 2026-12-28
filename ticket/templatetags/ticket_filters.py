from django import template
from django.utils.html import format_html
from urllib.parse import urlencode

register = template.Library()

@register.filter
def priority_badge(priority):
    badge_classes = {
        'low': 'success',
        'medium': 'warning',
        'high': 'danger',
        'critical': 'dark'
    }
    return badge_classes.get(priority, 'secondary')

@register.filter
def status_badge(status):
    badge_classes = {
        'open': 'primary',
        'in_progress': 'info',
        'resolved': 'success',
        'closed': 'secondary'
    }
    return badge_classes.get(status, 'secondary')

@register.filter
def sla_badge(sla_status):
    badge_classes = {
        'risk': 'warning',
        'within': 'success',
        'breached': 'danger'
    }
    return badge_classes.get(sla_status.lower(), 'secondary')

@register.filter
def is_support_staff(user):
    role_name = getattr(getattr(user, 'role', None), 'role_name', '')
    return bool(getattr(user, 'is_staff', False) or role_name.casefold() == 'support')

@register.simple_tag
def query_transform(request, **kwargs):
    updated = request.GET.copy()
    for key, value in kwargs.items():
        if value is not None:
            updated[key] = value
        else:
            updated.pop(key, None)
    return updated.urlencode()
