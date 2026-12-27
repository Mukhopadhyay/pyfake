---
title: Valid fake data from Pydantic models
description: Generate valid fake data from your Pydantic models in one call. Constraints are respected and seeds are reproducible.
hide:
  - navigation
  - toc
  - path
---

<div class="hero" markdown>
<div markdown>

# Valid fake data from your Pydantic models

Hand pyfake a model and get back rows that pass validation. It reads your types and constraints, so there is nothing else to define.
{ .hero__lead }

```bash
pip install pyfake
```

[Get started](guide/quickstart.md){ .md-button .md-button--primary }
[Supported types](reference/types.md){ .md-button }

</div>
<div markdown>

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

</div>
</div>

## Why pyfake

<div class="grid cards" markdown>

-   **Same seed, same data**

    One seeded stream drives every value, UUIDs and datetimes included. [Reproducible data](guide/reproducible-data.md)

-   **Errors, not guesses**

    A type pyfake can't generate raises an error that names the field. [Errors](reference/errors.md)

-   **Safe addresses**

    Emails and URLs use the reserved `example.*` domains, so nothing reaches a real inbox. [Supported types](reference/types.md)

</div>

## Set the fields you care about

Pass the values your test depends on, and let pyfake fill in the rest. [Field overrides](guide/overrides.md) also reach nested models.

```python
from typing import Literal

from pydantic import BaseModel, EmailStr

from pyfake import fake


class User(BaseModel):
    email: EmailStr
    plan: Literal["free", "pro"]


print(fake(User, plan="pro", seed=1))
#> {'email': 'szyc.dpyop84@example.org', 'plan': 'pro'}
```

Choosing a library? See how pyfake [compares with polyfactory and Faker](about/comparison.md).
