"""Regression test: schema-level validation errors from pre_load hooks
should be wrapped in a dict with ``_schema`` key, not returned as a bare list.
"""
import pytest

from marshmallow import Schema, ValidationError, fields, pre_load


class PreLoadRejectSchema(Schema):
    name = fields.Str(required=True)

    @pre_load
    def check_input(self, data, **kwargs):
        if data.get("reject"):
            raise ValidationError("Rejected input")
        return data


def test_preload_schema_level_error_messages_structure():
    """When a @pre_load hook raises ValidationError with a string message,
    the resulting exc.messages must be a dict keyed by '_schema',
    e.g. {"_schema": ["Rejected input"]}.
    """
    schema = PreLoadRejectSchema()
    with pytest.raises(ValidationError) as excinfo:
        schema.load({"reject": True, "name": "test"})

    errors = excinfo.value.messages
    # errors must be a dict, not a bare list
    assert isinstance(errors, dict), (
        f"Expected errors to be a dict, got {type(errors).__name__}: {errors!r}"
    )
    assert "_schema" in errors
    assert errors["_schema"] == ["Rejected input"]
