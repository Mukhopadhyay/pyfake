---
title: How it works
description: The path from a Pydantic model to a validated row, for contributors and curious readers.
---

# How it works

Follow a model through pyfake, from the call to the validated row. You don't need any of this to use pyfake, but it helps if you want to change it.

<center>

```mermaid
flowchart TD
  A["fake(User)"] --> B["Pyfake: one model, one random stream"]
  B --> C["Engine: asks for the fields of a row"]
  C --> D["Resolver: turns each annotation into a schema, once per model"]
  D --> E["GeneratorRegistry: picks a generator for each schema"]
  E --> F["Generator: draws a value from the Context"]
  F --> G["User.model_validate: Pydantic checks the row"]
```

</center>

## A row, step by step

1. `Fake.__call__` merges the overrides and creates a `Pyfake` for the model. A seeded `Fake` passes the same `Context` every time, so the random stream continues. A `seed=` on the call gets a new `Context`.
2. `Pyfake.generate` checks the overrides against the model, then asks the `Engine` for `num` rows.
3. The `Engine` hands over to the `GeneratorRegistry`, which walks `model.model_fields`.
4. The `Resolver` turns each field into a schema. This happens once per model, and the result is reused for every row.
5. The registry generates a value for each schema. An overridden field skips this step.
6. `Pyfake` passes the values to `model_validate(data, by_name=True)`, so Pydantic validates every row. `by_name=True` lets a field with an alias be filled in by its own name.
7. For dicts, `model_dump()` converts the instance.

## Components

### `Context`

Holds the state that the generators share, in `pyfake/core/context.py`:

- `random`, a `random.Random` created from the seed. Every generator draws from it, and nothing uses the global `random` module.
- `now`, the reference point for relative dates and time-based UUIDs. It is rounded down to the start of the UTC day, which keeps seeded output the same all day.

`Timeseries` is separate. It has its own NumPy generator, `numpy.random.default_rng(seed)`, which restarts on every `generate()` call.

### `Resolver`

Turns a Pydantic `FieldInfo` into a schema, a plain dict that describes what to generate. It lives in `pyfake/core/resolver.py` and works through nested annotations with `typing.get_origin` and `typing.get_args`:

| Annotation | Schema |
| --- | --- |
| `int`, `str`, `UUID`, `EmailStr` | the type itself |
| `X | None`, `X | Y` | `union`, with its variants and whether it can be `None` |
| `list[X]`, `Sequence[X]`, `deque[X]` | `list`, with a schema for its items |
| `set[X]`, `frozenset[X]` | the same, for sets |
| `tuple[X, Y]`, `tuple[X, ...]` | `tuple`, with a fixed or variable length |
| `dict[K, V]`, `Mapping[K, V]`, `Counter[K]` | `dict`, with a schema for its keys and one for its values |
| `Literal[...]`, `Enum` | the list of choices |
| a model | the model class |
| `Annotated[X, ...]` | the schema of `X`, with the constraints added |

A few schemas, to show their shape:

```text
{"type": str, "generator_args": GeneratorArgs(min_length=3, max_length=20)}
{"type": "union", "nullable": True, "variants": [...]}
{"type": list, "items": {...}, "generator_args": GeneratorArgs()}
{"type": "model", "model": Address, "generator_args": GeneratorArgs()}
```

The constraints end up in a `GeneratorArgs` dataclass, wherever they were declared. Grouped ones, such as `conint(...)` and `StringConstraints(...)`, are unpacked first. Constraints on a union are copied to each of its variants. From `json_schema_extra`, the resolver only reads `format` and `timezone`, and only if it is a dict.

A nested model isn't resolved until the registry needs its fields. That is what makes self-referencing models possible.

### `GeneratorRegistry`

Picks a generator for each schema, in `pyfake/core/registry.py`. It uses the first rule that matches:

1. The field has a default: return it.
2. A union: return `None` 20% of the time if it is allowed, otherwise pick a variant.
3. A `Literal` or an enum: pick a value. Pydantic turns an enum's value into its member.
4. A container: pick a length, then generate the items. Sets and dict keys are generated until they are distinct.
5. A model: generate its fields, and build it with `model_validate`.
6. A type with a custom generator: call that. Generators on the `Fake` instance come before the ones from `pyfake.register`.
7. A `format`: look up the generator for that name.
8. A URL or DSN type: generate a URL with one of its allowed schemes.
9. A type that has a built-in generator, or a base class with one: call that.
10. Anything else: raise `GeneratorNotFound` with the path of the field.

Overrides are applied before these rules. That is why they win over defaults, and why an overridden field can have an unsupported type.

### Generators

Each generator is a function that takes the constraints and a `Context`, and returns one value. The registry finds it under a string key:

| Key | Types | Module in `pyfake/generators` |
| --- | --- | --- |
| `integer`, `number`, `decimal`, `bool` | `int`, `float`, `Decimal`, `bool` | `primitives` |
| `string`, `binary`, `any`, `null` | `str`, `bytes`, `Any`, `None` | `primitives`, with `regex` for patterns |
| `uuid`, `uuid1` to `uuid8` | `UUID` and Pydantic's versioned types | `uuid` |
| `date`, `date-time`, `time`, `duration` | `date`, `datetime`, `time`, `timedelta` | `datetime` |
| `past-date`, `future-date`, `past-date-time`, `future-date-time`, `aware-date-time` | the matching Pydantic types | `datetime` |
| `email`, `name-email`, `uri` | `EmailStr`, `NameEmail`, URL and DSN types | `network` |
| `ipv4`, `ipv6`, `ipvanyaddress`, and the same with `network` or `interface` | the IP types | `network` |

The keys match the JSON Schema `format` names where one exists, so a field can [pick a generator by name](../reference/types.md#emails-and-other-formats-in-a-str-field).

## Self-referencing models

The registry keeps a stack of the models it is currently generating. Once a model appears `MAX_DEPTH` times on that stack, which is 3, the registry looks for a way to stop: unions prefer a variant that ends the recursion, or `None`, and containers get as few items as they are allowed.

If a field can't be left empty, the stack keeps growing up to a hard limit, and the registry raises `InvalidConstraints` with the name of the model.

## Add support for a type

1. Write the generator in `pyfake/generators`. Take the constraints as keyword arguments, accept `**kwargs`, and draw from `context.random`.
2. Add a key for it to `_generators` in the registry, and map the type to the key in `_type_map`.
3. Add tests, and a row in [Supported types](../reference/types.md).
