import json
from collections.abc import Callable, Mapping
from typing import Any, TypeVar, cast

from pydantic import BaseModel

from pyfake.core.context import Context
from pyfake.core.engine import Engine
from pyfake.core.registry import _check_registration

T = TypeVar("T", bound=BaseModel)


def _merge_overrides(
    overrides: Mapping[str, Any] | None, field_overrides: Mapping[str, Any]
) -> dict[str, Any] | None:
    """
    Combine `overrides={...}` with the `field=value` keyword shorthand
    """
    duplicates = sorted(set(overrides or {}) & set(field_overrides))
    if duplicates:
        names = ", ".join(repr(name) for name in duplicates)
        raise TypeError(
            f"Override for {names} given both in overrides= and as a keyword argument"
        )
    merged = {**(overrides or {}), **field_overrides}
    return merged or None


class Pyfake:
    """
    A generator bound to one model. `Fake` creates one of these for every call.

    The random stream continues between calls to `generate`, so each call returns new
    rows.

    Args:
        schema: The Pydantic model to generate.
        seed: Makes the output reproducible.
        context: The random stream and reference time to use instead of a new one. When
            given, `seed` is ignored.
        generators: Custom generators, keyed by type. They take precedence over the ones
            registered with `pyfake.register`.
    """

    def __init__(
        self,
        schema: type[BaseModel],
        seed: int | None = None,
        context: Context | None = None,
        *,
        generators: Mapping[Any, Callable[..., Any]] | None = None,
    ):
        self.schema = schema
        self.context = context or Context(seed=seed)
        self.engine = Engine(self.context, generators=generators)

    @classmethod
    def from_schema(
        cls,
        schema: type[T],
        num: int = 1,
        seed: int | None = None,
        as_dict: bool | None = True,
    ) -> BaseModel | dict[str, Any] | list[BaseModel | dict[str, Any]]:
        """
        Generate rows in one call, without keeping the instance.

        Args:
            schema: The Pydantic model to generate.
            num: How many rows to generate.
            seed: Makes the output reproducible.
            as_dict: Return dicts if true, model instances otherwise.

        Returns:
            One row when `num` is 1, otherwise a list of rows.

        Raises:
            ValueError: If `num` is negative.
            GeneratorNotFound: If a field has a type that pyfake can't generate.
            InvalidConstraints: If no value can satisfy a field's constraints.
            pydantic.ValidationError: If a generated value fails the model's validation.
        """
        return cls(schema, seed).generate(num, as_dict=as_dict)

    def generate(
        self,
        num: int | None = 1,
        as_dict: bool | None = True,
        overrides: Mapping[str, Any] | None = None,
    ) -> BaseModel | dict[str, Any] | list[BaseModel | dict[str, Any]]:
        """
        Generate rows of the model.

        Args:
            num: How many rows to generate. `None` means 1.
            as_dict: Return dicts if true, model instances otherwise.
            overrides: Values for specific fields, keyed by field name. Dotted keys such
                as `"address.city"` reach nested models. A callable is called with a
                `GeneratorContext` for every row.

        Returns:
            One row when `num` is 1, otherwise a list of rows.

        Raises:
            ValueError: If `num` is negative.
            GeneratorNotFound: If a field has a type that pyfake can't generate.
            InvalidConstraints: If no value can satisfy a field's constraints.
            InvalidOverride: If an override doesn't match a field of the model.
            pydantic.ValidationError: If a value fails the model's validation.
        """
        if num is None:
            num = 1
        if num < 0:
            raise ValueError(f"num must be zero or more, got {num}")
        if overrides:
            self.engine.registry.check_overrides(self.schema, overrides)

        # by_name: fields with an alias are generated under their field name
        instances = [
            self.schema.model_validate(
                self.engine.generate(self.schema, overrides), by_name=True
            )
            for _ in range(num)
        ]
        results: list[BaseModel | dict[str, Any]]
        if as_dict:
            results = [instance.model_dump() for instance in instances]
        else:
            results = list(instances)

        return results[0] if num == 1 else results


class Fake:
    """
    Generates fake data for Pydantic models.

    `pyfake.fake` is a ready-made instance without a seed. Create your own for a seeded
    stream, or to keep custom generators separate.

    Args:
        seed: Makes the output reproducible. The instance keeps one random stream across
            calls, so each call returns new rows and the whole sequence is the same on
            every run.
    """

    def __init__(self, seed: int | None = None):
        self._seed = seed
        # A seeded Fake keeps one random stream across calls, so successive calls return
        # different rows while the whole sequence stays reproducible
        self._context = Context(seed=seed) if seed is not None else None
        # Generators registered on this instance only
        self._generators: dict[Any, Callable[..., Any]] = {}

    def register(self, type_: Any, fn: Callable[..., Any]) -> None:
        """
        Register a generator for a type on this instance only.

        Registering a type again replaces its generator, and built-in types can be
        replaced too. Takes precedence over generators registered with
        `pyfake.register`.

        Args:
            type_: The type to generate. Fields match on this exact type, not on
                subclasses.
            fn: Called as `fn(ctx, **constraints)`. `ctx` is a `GeneratorContext`, and
                `constraints` holds the constraints set on the field, such as `ge` or
                `min_length`.

        Raises:
            TypeError: If `fn` isn't callable or `type_` isn't hashable.
        """
        _check_registration(type_, fn)
        self._generators[type_] = fn

    def __call__(
        self,
        schema: type[T],
        num: int = 1,
        *,
        as_dict: bool | None = True,
        seed: int | None = None,
        overrides: Mapping[str, Any] | None = None,
        **field_overrides: Any,
    ) -> BaseModel | dict[str, Any] | list[BaseModel | dict[str, Any]]:
        """
        Generate rows of a model.

        A field named like a parameter of this method (`schema`, `num`, `as_dict`, `seed`
        or `overrides`) can only be overridden with `overrides={...}`.

        Args:
            schema: The Pydantic model to generate.
            num: How many rows to generate.
            as_dict: Return dicts if true, model instances otherwise.
            seed: Start a fresh random stream from this seed, for this call only.
            overrides: Values for specific fields, keyed by field name. Dotted keys such
                as `"address.city"` reach nested models. A callable is called with a
                `GeneratorContext` for every row.
            **field_overrides: The same as `overrides`, as keyword arguments.

        Returns:
            One row when `num` is 1, otherwise a list of rows.

        Raises:
            TypeError: If a field is given both in `overrides` and as a keyword argument.
            ValueError: If `num` is negative.
            GeneratorNotFound: If a field has a type that pyfake can't generate.
            InvalidConstraints: If no value can satisfy a field's constraints.
            InvalidOverride: If an override doesn't match a field of the model.
            pydantic.ValidationError: If a value fails the model's validation.
        """
        merged = _merge_overrides(overrides, field_overrides)

        # An explicit per-call seed always starts a fresh stream
        if seed is not None:
            context = Context(seed=seed)
        else:
            context = self._context or Context()

        return Pyfake(schema, context=context, generators=self._generators).generate(
            num, as_dict=as_dict, overrides=merged
        )

    def dict(
        self,
        schema: type[T],
        num: int = 1,
        seed: int | None = None,
        overrides: Mapping[str, Any] | None = None,
        **field_overrides: Any,
    ) -> dict[str, Any] | list[dict[str, Any]]:
        """
        Generate rows as dicts. The same as calling the instance.

        Args:
            schema: The Pydantic model to generate.
            num: How many rows to generate.
            seed: Start a fresh random stream from this seed, for this call only.
            overrides: Values for specific fields, keyed by field name. Dotted keys such
                as `"address.city"` reach nested models. A callable is called with a
                `GeneratorContext` for every row.
            **field_overrides: The same as `overrides`, as keyword arguments.

        Returns:
            One dict when `num` is 1, otherwise a list of dicts.
        """
        return cast(
            "dict[str, Any] | list[dict[str, Any]]",
            self(
                schema=schema,
                num=num,
                as_dict=True,
                seed=seed,
                overrides=overrides,
                **field_overrides,
            ),
        )

    def model(
        self,
        schema: type[T],
        num: int = 1,
        seed: int | None = None,
        overrides: Mapping[str, Any] | None = None,
        **field_overrides: Any,
    ) -> BaseModel | list[BaseModel]:
        """
        Generate rows as instances of the model.

        Args:
            schema: The Pydantic model to generate.
            num: How many rows to generate.
            seed: Start a fresh random stream from this seed, for this call only.
            overrides: Values for specific fields, keyed by field name. Dotted keys such
                as `"address.city"` reach nested models. A callable is called with a
                `GeneratorContext` for every row.
            **field_overrides: The same as `overrides`, as keyword arguments.

        Returns:
            One instance when `num` is 1, otherwise a list of instances.
        """
        return cast(
            "BaseModel | list[BaseModel]",
            self(
                schema=schema,
                num=num,
                as_dict=False,
                seed=seed,
                overrides=overrides,
                **field_overrides,
            ),
        )

    def json(
        self,
        schema: type[T],
        num: int = 1,
        seed: int | None = None,
        overrides: Mapping[str, Any] | None = None,
        **field_overrides: Any,
    ) -> str:
        """
        Generate rows as an indented JSON string.

        Values that JSON has no type for, such as datetimes and sets, are written with
        `str()`. Use `model_dump_json()` on the result of `Fake.model` for the JSON that
        Pydantic would produce.

        Args:
            schema: The Pydantic model to generate.
            num: How many rows to generate.
            seed: Start a fresh random stream from this seed, for this call only.
            overrides: Values for specific fields, keyed by field name. Dotted keys such
                as `"address.city"` reach nested models. A callable is called with a
                `GeneratorContext` for every row.
            **field_overrides: The same as `overrides`, as keyword arguments.

        Returns:
            A JSON object when `num` is 1, otherwise a JSON array.
        """
        data = self(
            schema=schema,
            num=num,
            as_dict=True,
            seed=seed,
            overrides=overrides,
            **field_overrides,
        )
        return json.dumps(data, indent=4, default=str)

    def seed(self, seed: int) -> "Fake":
        """
        Create a seeded copy of this instance. The instance itself doesn't change.

        Args:
            seed: The seed for the new instance.

        Returns:
            A new `Fake` that starts with a copy of this instance's registered
            generators.
        """
        # The new instance starts with a copy of this instance's registered generators
        seeded = Fake(seed=seed)
        seeded._generators = dict(self._generators)
        return seeded
