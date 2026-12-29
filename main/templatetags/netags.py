from django import template
import json
import requests
from users.models import User
from holla import hollachoices as HC
from math import floor

register = template.Library()

@register.filter(name="jsonify")
def jsonify(value):
    """Serialize structured values safely for JSON-consuming UI controls."""
    try:
        return json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return "{}"

@register.filter(name='getitem')
def getitem(stack, key):
    try:
        if(isinstance(stack,dict)):
            return stack.get(str(key),"")
        elif(isinstance(stack,list)):
            return stack[key]
        else:
            return False
    except Exception as e:
        return False


@register.simple_tag(takes_context=True)
def active_route(context, *route_names, **expected_kwargs):
    """Return the active class only for the current named Django route."""
    request = context.get("request")
    match = getattr(request, "resolver_match", None)
    if match is None or match.url_name not in route_names:
        return ""
    for key, expected in expected_kwargs.items():
        if str(match.kwargs.get(key, "")) != str(expected):
            return ""
    return "active"


@register.filter(name="timestring")
def timestring(value):
    """Format a duration in seconds as HH:MM:SS for report tables."""
    try:
        total_seconds = max(0, floor(float(value)))
    except (TypeError, ValueError, OverflowError):
        return ""
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


@register.filter(name='concat')
def concat(str1, str2):
    return f'{str1}{str2}'
    
@register.filter(name='getobject')
def getobject(stack, key):
    try:
        return stack.get(str(key))
    except Exception as e:
        return False
    
@register.filter(name="percent")
def percent(value,total=False):
    try:
        if value is None:
            return None
        if not total:
            if not value:
                value = 0
            v = value * 100.0
            return float(round(v,2)) 
        else:
            v = (value/total)*100
            return float(round(v,2))
    except Exception as e:
        return None

@register.filter(name="choices")
def choices(value):
    return getattr(HC,value.upper())


@register.filter(name="div")
def div(val,den):
    ret = 0

    if int(den) < 1 or den == None or val == None:
        ret = 0
    else:
        ret = int(val)/int(den)
    return ret

@register.filter(name="numeric")
def numeric(val):
    if val.isnumeric():
        return True
    else:
        return False

@register.filter(name="getuser")
def getuser(value):
    try:
        usr = User.objects.get(pk=value)
        return usr.firstname + ' ' + usr.lastname
    except Exception as e:
        return ""
