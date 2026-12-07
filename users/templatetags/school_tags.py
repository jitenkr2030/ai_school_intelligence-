"""Custom template filters."""
from django import template

register = template.Library()


@register.filter
def get_item(d, key):
    """Allow dict access by a variable key in templates."""
    if d is None:
        return None
    if isinstance(d, dict):
        return d.get(key)
    try:
        return getattr(d, str(key))
    except (AttributeError, TypeError):
        return None


@register.filter
def in_group(value, group):
    return value in (group or [])


@register.filter
def rupee(amount):
    if amount is None:
        return "₹0"
    try:
        return "₹{:,.0f}".format(float(amount))
    except (ValueError, TypeError):
        return "₹0"


@register.filter
def replace(value, args):
    """Usage: {{ value|replace:"old,new" }}"""
    if not args:
        return value
    old, new = args.split(",", 1)
    return str(value).replace(old, new)


@register.filter(name="get_choice_label")
def get_choice_label(value, choices):
    """Look up a value in a list of (value, label) tuples."""
    for v, l in choices:
        if str(v) == str(value):
            return l
    return value
