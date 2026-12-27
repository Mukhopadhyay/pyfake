<p align="center">
  <a href="https://mukhopadhyay.is-a.dev/pyfake/">
    <img src="https://raw.githubusercontent.com/Mukhopadhyay/pyfake/refs/heads/master/docs/assets/logo.png" alt="pyfake" width="180">
  </a>
</p>

<p align="center">
  Valid fake data from your Pydantic models.
</p>

<p align="center">
  <a href="https://pypi.org/project/pyfake/"><img src="https://img.shields.io/pypi/v/pyfake" alt="PyPI version"></a>
  <a href="https://pypi.org/project/pyfake/"><img src="https://img.shields.io/pypi/pyversions/pyfake" alt="Supported Python versions"></a>
  <a href="https://github.com/Mukhopadhyay/pyfake/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/Mukhopadhyay/pyfake/test.yml?branch=master&label=tests" alt="Test status"></a>
  <a href="https://github.com/Mukhopadhyay/pyfake/blob/master/LICENSE"><img src="https://img.shields.io/pypi/l/pyfake" alt="License"></a>
</p>

Hand pyfake a model and get back rows that pass validation. It reads your types and constraints, so there is nothing else to define.

## Install

```bash
pip install pyfake
```

pyfake needs Python 3.10 or later and Pydantic 2.12 or later.

## Example

```python
from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field

from pyfake import fake


class User(BaseModel):
    email: EmailStr
    age: Annotated[int, Field(ge=18, le=99)]
    plan: Literal["free", "pro"]
    sku: Annotated[str, Field(pattern=r"^[A-Z]{3}-\d{4}$")]


user = fake.model(User, seed=1)
print(user.email)
#> szyc.dpyop84@example.org
print(user.age, user.plan, user.sku)
#> 44 free AMN-7439
```

## Why pyfake

- **Same seed, same data.** One seeded stream drives every value, UUIDs and datetimes included. [Reproducible data](https://mukhopadhyay.is-a.dev/pyfake/guide/reproducible-data/)
- **Errors, not guesses.** A type pyfake can't generate raises an error that names the field. [Errors](https://mukhopadhyay.is-a.dev/pyfake/reference/errors/)
- **Safe addresses.** Emails and URLs use the reserved `example.*` domains, so nothing reaches a real inbox. [Supported types](https://mukhopadhyay.is-a.dev/pyfake/reference/types/)

## Documentation

- [Quickstart](https://mukhopadhyay.is-a.dev/pyfake/guide/quickstart/)
- [Field overrides](https://mukhopadhyay.is-a.dev/pyfake/guide/overrides/): set the fields your test depends on
- [Custom generators](https://mukhopadhyay.is-a.dev/pyfake/guide/custom-generators/): teach pyfake a new type
- [Testing](https://mukhopadhyay.is-a.dev/pyfake/guide/testing/): use it with pytest and FastAPI
- [Time series](https://mukhopadhyay.is-a.dev/pyfake/guide/timeseries/): trends, noise, seasonality and anomalies
- [Comparison](https://mukhopadhyay.is-a.dev/pyfake/about/comparison/) with polyfactory and Faker
- [Changelog](https://mukhopadhyay.is-a.dev/pyfake/CHANGELOG/)

Bug reports and pull requests are welcome. See [Contributing](https://mukhopadhyay.is-a.dev/pyfake/about/contributing/).

## License

[MIT](https://github.com/Mukhopadhyay/pyfake/blob/master/LICENSE)
