---
title: Comparison
description: How pyfake compares with polyfactory and Faker, and when each one is the better choice.
---

# Comparison

Decide between pyfake, [polyfactory](https://polyfactory.litestar.dev/) and [Faker](https://faker.readthedocs.io/). These are the results of running each library on 27 December 2026: pyfake 0.0.15, polyfactory 3.5.0 and Faker 40.83.0.

In short:

- **pyfake** if you use Pydantic models and want reproducible rows from a single call.
- **polyfactory** if you also use dataclasses or `TypedDict`, or want factory classes.
- **Faker** if you need values that look real, such as names and addresses.

## pyfake and polyfactory

Both read a Pydantic model and generate instances of it. Both respect `Field` constraints, patterns and `Decimal` limits. Both support `EmailStr`, URLs, IP addresses, UUIDs and nested models, let you set specific fields, and can be seeded. Neither needs you to write a class: polyfactory has `ModelFactory.create_factory(User).build()`.

They differ here:

| | pyfake | polyfactory |
| --- | --- | --- |
| Dataclasses and `TypedDict` | not supported | supported |
| `pathlib.Path` fields | need a [custom generator](../guide/custom-generators.md) | supported |
| Seeded `datetime` values | the same on every run | move with the clock |
| Email domains | the reserved `example.*` | real ones, such as `gmail.com` |
| A class it doesn't know | raises [`GeneratorNotFound`](../reference/errors.md#generatornotfound) | creates an instance if the class needs no arguments, and raises an error otherwise |
| Fields with a default | keep the default | get a generated value, unless you configure the factory |
| Time series | [built in](../guide/timeseries.md) | not included |

### Choose polyfactory when

- your data classes aren't all Pydantic models
- you want factories as classes that you can subclass, configure and share across a large test suite

### Choose pyfake when

- seeded output has to be identical from one run to the next, timestamps included
- generated addresses must never belong to a real person
- you would rather get an error than an object you didn't expect

## Faker

Faker generates realistic names, addresses, companies and much more, in many languages. It can be seeded, but it doesn't read models, so you build each object yourself.

Neither pyfake nor polyfactory gives you a realistic name for a plain `str` field. You can combine Faker with pyfake: call it from an [override](../guide/overrides.md#a-different-value-for-each-row) or a [custom generator](../guide/custom-generators.md).

## Something out of date?

These libraries change. If you find a claim that is no longer true, please [open an issue](https://github.com/Mukhopadhyay/pyfake/issues).
