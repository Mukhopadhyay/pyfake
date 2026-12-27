---
title: Contributing
description: Set up pyfake for development, run the tests, and add or update a docs snippet.
---

# Contributing

Set up the project, make a change and check it. You need [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/Mukhopadhyay/pyfake.git
cd pyfake
uv sync
uv run pytest
```

`uv sync` creates a virtual environment in `.venv`, with pyfake in editable mode and the development tools. New to the code? Start with [How it works](how-it-works.md).

For a bug report, the model that causes the problem is usually enough. [Open an issue](https://github.com/Mukhopadhyay/pyfake/issues) and paste it in.

## Run the tests

| To run | Use |
| --- | --- |
| everything except the docs | `uv run pytest` |
| one file | `uv run pytest tests/core/test_overrides.py` |
| tests that match a name | `uv run pytest -k uuid` |
| one group | `uv run pytest -m datetime` |
| without the coverage report | `uv run pytest --no-cov` |

The groups are pytest markers, listed in `pyproject.toml`. If you add a marker, add it to that list as well.

Before you open a pull request, run the same checks as CI:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy --strict pyfake
```

## Write a test

- Put it under `tests/`, in the folder that matches the code: `tests/core` or `tests/generators`.
- Pass `seed=` when the assertion depends on a generated value.
- For values relative to today, such as `PastDate`, fix the date as well:

```python
from datetime import datetime, timezone

from pydantic import BaseModel, PastDate

from pyfake import Pyfake
from pyfake.core.context import Context


class Invoice(BaseModel):
    issued_on: PastDate


context = Context(seed=1, now=datetime(2026, 1, 1, tzinfo=timezone.utc))
print(Pyfake(Invoice, context=context).generate())
#> {'issued_on': datetime.date(1982, 1, 20)}
```

## Change the docs

The pages are Markdown files in `docs/`, and `zensical.toml` holds the navigation. To preview the site while you write:

```bash
uv run --isolated --python 3.12 --only-group docs zensical serve
```

`--isolated` keeps the docs tools out of your `.venv`.

### Add or update a snippet

Every Python snippet in `docs/` and in the README runs as a test, except the ones in the changelog.

1. Write a snippet that works when you paste it into an empty file, with all of its imports.
2. Use `print` for the output you want to show, and pass `seed=` if it prints generated values.
3. Let pytest write the output below each `print`:

    ```bash
    uv run pytest -m docs --no-cov --update-examples
    ```

4. Read the diff, then check that everything passes:

    ```bash
    uv run pytest -m docs --no-cov
    ```

Never type the output yourself. If you change how pyfake generates a value, run the update again and review what changed.

Some output can't be tested, because it isn't the same everywhere. Don't print values that change by day, sets of strings, or the `repr` of a `Path`. Print something stable instead, or use an `assert`.

The snippets on the [Testing](../guide/testing.md) page contain pytest tests, which this check defines but doesn't run. If you change one, copy it into a file and run it with pytest.

### Build the site

CI builds the site in strict mode, which fails on a broken link:

```bash
uv run --isolated --python 3.12 --only-group docs zensical build --clean --strict
```
