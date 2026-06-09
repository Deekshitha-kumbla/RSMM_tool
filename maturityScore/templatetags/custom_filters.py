from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)

@register.filter
def get_item(dictionary, key):
    """Safely get a dictionary item in templates"""
    return dictionary.get(key)
@register.filter
def get(d, key):
    return d.get(key, '')
