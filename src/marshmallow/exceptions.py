"""Exception classes for marshmallow-related errors."""

from __future__ import annotations

import typing

# Key used for schema-level validation errors
SCHEMA = "_schema"


class MarshmallowError(Exception):
    """Base class for all marshmallow-related errors."""


class ValidationError(MarshmallowError):
    """Raised when validation fails on a field or schema.

    Validators and custom fields should raise this exception.

    :param message: An error message, list of error messages, or dict of
        error messages. If a dict, the keys are subitems and the values are error messages.
    :param field_name: Field name to store the error on.
    :param data: Raw input data.
    :param valid_data: Valid (de)serialized data.
    """

    def __init__(
        self,
        message: str | list | dict,
        field_name: str = SCHEMA,
        data: typing.Mapping[str, typing.Any]
        | typing.Iterable[typing.Mapping[str, typing.Any]]
        | None = None,
        valid_data: list[typing.Any] | dict[str, typing.Any] | None = None,
        **kwargs,
    ):
        self._raw_message = message
        self.messages = [message] if isinstance(message, (str, bytes)) else message
        self.field_name = field_name
        self.data = data
        self.valid_data = valid_data
        self.kwargs = kwargs
        super().__init__(message)

    def normalized_messages(self):
        # When field_name is SCHEMA and messages are already in a structured
        # format (dict or list), return them directly without wrapping
        if self.field_name == SCHEMA and isinstance(self.messages, (dict, list)):
            return self.messages
        return {self.field_name: self.messages}

    @property
    def messages_dict(self) -> dict[str, typing.Any]:
        if not isinstance(self.messages, dict):
            raise TypeError(
                "cannot access 'messages_dict' when 'messages' is of type "
                + type(self.messages).__name__
            )
        return self.messages

    def flatten(self) -> list[tuple[str, str]]:
        """Return a flat list of ``(field_path, message)`` tuples.

        Recursively walks the error message structure and returns all
        individual error messages with their associated field paths.

        Example::

            >>> err = ValidationError({"name": ["too short"], "addr": {"street": ["required"]}})
            >>> err.flatten()
            [('name', 'too short'), ('addr.street', 'required')]
        """
        messages = self.normalized_messages()
        return _flatten_messages(messages)

    @property
    def error_count(self) -> int:
        """Return the total number of individual error messages."""
        return len(self.flatten())

    def contains_field(self, field_name: str) -> bool:
        """Check if the given field name has any errors.

        :param field_name: The field name to check.
        :return: True if the field has errors, False otherwise.
        """
        messages = self.normalized_messages()
        if isinstance(messages, dict):
            return field_name in messages
        return False


class RegistryError(NameError):
    """Raised when an invalid operation is performed on the serializer
    class registry.
    """


class StringNotCollectionError(MarshmallowError, TypeError):
    """Raised when a string is passed when a list of strings is expected."""


class _FieldInstanceResolutionError(MarshmallowError, TypeError):
    """Raised when an argument is passed to a field class that cannot be resolved to a Field instance."""


def _flatten_messages(messages, prefix="") -> list[tuple[str, str]]:
    """Recursively flatten a nested error message structure into
    ``(field_path, message)`` pairs.
    """
    result = []
    if isinstance(messages, dict):
        for key, value in messages.items():
            new_prefix = f"{prefix}.{key}" if prefix else str(key)
            result.extend(_flatten_messages(value, new_prefix))
    elif isinstance(messages, list):
        for item in messages:
            if isinstance(item, (dict, list)):
                result.extend(_flatten_messages(item, prefix))
            else:
                result.append((prefix, str(item)))
    else:
        result.append((prefix, str(messages)))
    return result
