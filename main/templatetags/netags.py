from django import template
import requests
from users.models import User
from holla import hollachoices as HC

register = template.Library()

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