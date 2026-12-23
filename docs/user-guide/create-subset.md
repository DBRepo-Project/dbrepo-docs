---
author: Martin Weise
---

A subset is defined by a query that specifies which part of a dataset (=view) is included. By default, the DBRepo
restricts certain operations (e.g. computing functions) to ensure i) long-term stability, ii) -compatibility and iii)
cross-database vendor compatibility for future possible migration scenarios.

:octicons-tag-16:{ title="Minimum version" } 1.13.0

!!! info "Supported MariaDB features as of 1.13.0"

    Starting version 1.13.0, the following subset-queries are supported:

      * select queries
        - `WHERE` conditions (optional)
        - `GROUP BY` columns (optional)
        - `ORDER BY` columns (optional)
      * join queries
        - `INNER JOIN` (default for MariaDB)
        - `LEFT JOIN`
        - `LEFT INNER JOIN`
        - `RIGHT JOIN`
        - `RIGHT INNER JOIN`
        - `CROSS JOIN`

    The join conditions are connected via conjuctions (i.e. `SELECT ... FROM tbl JOIN other_tbl ON c1 = c2 AND ...`).

Currently `HAVING` conditions, `LIMIT` (and by extension `OFFSET`) statements are not supported.

### UI

A subset can be created by specifying a source view (e.g. My View), select the columns that are included in the subset
and optionally filter by values (e.g. `lot_shape` = `Reg`).

<video autoplay loop>
  <source src="/videos/create-subset.webm" type="video/webm" />
  <source src="/videos/create-subset.mp4" type="video/mp4" />
</video>

### Python

```python
import os
from dbrepo.RestClient import RestClient
from dbrepo.api.dto import QueryDefinition, FilterDefinition, FilterType

client = RestClient(os.environ["DBREPO_URL"], username=os.environ["DBREPO_USER"],
                    password=os.environ["DBREPO_PASSWORD"])
query = QueryDefinition(
    datasources=["my_view"],
    columns=["my_view.lot_shape"],
    filters=[FilterDefinition(type=FilterType.WHERE, column="my_view.lot_shape",
                              operator="=", value="Reg")],
)
rows = client.create_subset(os.environ["DATABASE_ID"], query, page=0, size=100)
print(rows.head())
```

## Limitations

* The Python library currently does not support custom aliases when creating subsets with two columns with the same
  name. Instead, a suffix of `_a[n]` is added with `n` being an incremental counter starting at `0`.

!!! question "Do you miss functionality? Do these limitations affect you?"

    We strongly encourage you to help us implement it as we are welcoming contributors to open-source software and get
    in [contact](../contact) with us, we happily answer requests for collaboration with attached CV and your programming
    experience!


## Reusing saved subsets

Each request checks the current database, table and view permissions. This applies to creating a subset, downloading its
rows and requesting its row count or hash. A saved subset does not retain access after a source becomes private or a grant
is removed. A public view remains readable according to the view's own visibility.

Saved SQL must reference known sources in the selected database. Replay supports selections, joins, filters and the subset
builder's timestamp clauses. SQL with function calls, comments, double-quoted tokens, backslash escapes, locking clauses,
sequence access or no data source is rejected for ordinary users. These restrictions also apply to filter values that
require backslash escapes. Saved queries outside this supported format need to be recreated with supported expressions.
