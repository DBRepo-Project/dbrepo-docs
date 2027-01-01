---
author: Martin Weise
---

Need to start using DBRepo ASAP? This page contains only a brief introduction. You can find in-depth information about
these topics in the corresponding documentation pages on the left.

## How to Login

The following instances have different authorization mechanisms:

* Open for anyone:

    * [https://test.dbrepo.tuwien.ac.at](https://test.dbrepo.tuwien.ac.at)

* By affiliation:

    * [https://dbrepo.datalab.tuwien.ac.at](https://dbrepo.datalab.tuwien.ac.at) for TU Wien staff

<video autoplay loop>
  <source src="/videos/login-sso.webm" type="video/webm" />
  <source src="/videos/login-sso.mp4" type="video/mp4" />
</video>

## Create Database

### UI

Choose a name and a database engine. On **1.16 and later**, each database starts as a private draft.
Invite collaborators in **Settings**. When the metadata is ready, the owner can publish it there.
The data and schema stay private until you [change access](update-visibility.md).

On 1.15 and earlier, the **Draft** checkbox in the video only sets both visibility flags to private.

<video autoplay loop>
  <source src="/videos/create-database.webm" type="video/webm" />
  <source src="/videos/create-database.mp4" type="video/mp4" />
</video>

### Python

Install `dbrepo==@PYTHON_VERSION@` and pandas. Run the Python examples in order
in one session. Set `DBREPO_URL`, `DBREPO_USER` and `DBREPO_PASSWORD` in the
environment. Choose a container ID from `client.get_containers()` and set
`CONTAINER_ID` to that value before creating the database.

```python
import os
from dbrepo.RestClient import RestClient

client = RestClient(os.environ["DBREPO_URL"], username=os.environ["DBREPO_USER"],
                    password=os.environ["DBREPO_PASSWORD"])
print(client.get_containers())
```

```python
database = client.create_database("My Database", os.environ["CONTAINER_ID"],
                                  is_public=False, is_schema_public=False)
print(database.id)
```

## Import Data

### UI

Create a table from a dataset by choosing a name (e.g. My Table), giving info on the CSV structure, uploading the CSV,
selecting a primary key column and then importing the dataset.

<video autoplay loop>
  <source src="/videos/import-data.webm" type="video/webm" />
  <source src="/videos/import-data.mp4" type="video/mp4" />
</video>

### Python

```python
from pandas import DataFrame

df = DataFrame({"measurement": [12, 14, 19]})
table = client.create_table(database.id, "My Table", is_public=False,
                            is_schema_public=False, dataframe=df)
print(table.id)
```

## Create View

### UI

A view can be created by specifying a source table (e.g. My Table), select the columns that are included in the view
and optionally filter by values (e.g. `street` = `Pave`).

<video autoplay loop>
  <source src="/videos/create-view.webm" type="video/webm" />
  <source src="/videos/create-view.mp4" type="video/mp4" />
</video>

### Python

```python
from dbrepo.api.dto import QueryDefinition

selection = QueryDefinition(datasources=[table.internal_name],
                            columns=[f"{table.internal_name}.measurement"])
view = client.create_view(database.id, "My View", selection,
                          is_public=False, is_schema_public=False)
print(view.id)
```

## Create Subset

### UI

A subset can be created by specifying a source view (e.g. My View), select the columns that are included in the subset
and optionally filter by values (e.g. `lot_shape` = `Reg`).

### Python

```python
query = QueryDefinition(datasources=[view.internal_name],
                        columns=[f"{view.internal_name}.measurement"])
rows = client.create_subset(database.id, query, page=0, size=100)
print(rows.head())
```
