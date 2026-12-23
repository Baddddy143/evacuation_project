"""内核具名记录的共同边界，布尔值不能代替数量。"""

from math import isfinite


def number(value, field, *, positive=False):
    if type(value) not in (int, float):
        raise TypeError(field)
    if not isfinite(value) or value < 0 or (positive and value == 0):
        raise ValueError(field)
    return value


def integer(value, field, *, positive=False):
    if type(value) is not int:
        raise TypeError(field)
    if value < 0 or (positive and value == 0):
        raise ValueError(field)
    return value


def identifier(value):
    if not isinstance(value, str):
        raise TypeError("ID 应为字符串")
    if not value.strip():
        raise ValueError("空 ID")
    return value


def identifiers(values):
    if not isinstance(values, list):
        raise TypeError("应传入 ID 列表")
    keys = {identifier(key) for key in values}
    if len(values) != len(keys):
        raise ValueError("重复 ID")
    return keys
