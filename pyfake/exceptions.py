class PyfakeError(Exception):
    """Base class for every error that pyfake raises itself."""


class GeneratorNotFound(PyfakeError):
    """
    Raised when a field has a type that pyfake can't generate.

    Attributes:
        type (type): The type that has no generator.
        path (str | None): The path of the field, such as `"Upload.location"`.
    """

    def __init__(self, type_: type, path: str | None = None) -> None:
        self.type = type_
        self.path = path
        location = f" (field '{path}')" if path else ""
        super().__init__(
            f"No generator registered for type {type_}{location}. "
            "Use a supported type or give the field a default value."
        )


class InvalidConstraints(PyfakeError, ValueError):
    """Raised when no value can satisfy a field's constraints."""

    def __init__(self, message: str) -> None:
        super().__init__(message)


class InvalidOverride(PyfakeError, ValueError):
    """Raised when an override doesn't match the fields of the model."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
