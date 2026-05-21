"""Pydantic field validators for API input strings."""


def validate_trimmed_nonempty_string(value: object, *, field_name: str = "value") -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    trimmed = value.strip()
    if not trimmed:
        raise ValueError(f"{field_name} must not be empty")
    if len(trimmed) > 200:
        raise ValueError(f"{field_name} must be at most 200 characters")
    return trimmed
