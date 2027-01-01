---
author: Martin Weise
---

A user wants to create a database in DBRepo.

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

!!! info "Python Compatibility"

    For DBRepo `@DBREPO_VERSION@` install `dbrepo==@PYTHON_VERSION@`.

List all available containers with their database engine descriptions and obtain a container id.

```python
from dbrepo.RestClient import RestClient

client = RestClient(endpoint="http://<hostname>", username="foo",
                    password="bar")
containers = client.get_containers()
print(containers)
```

Create a private database with the container id from the previous step.

```python
from dbrepo.RestClient import RestClient

client = RestClient("http://<hostname>", username="foo", password="bar")
database = client.create_database("My Database",
                                  "6cfb3b8e-1792-4e46-871a-f3d103527203",
                                  is_public=False,
                                  is_schema_public=False)
print(f"database id: {database.id}")
```


## Publish a record (from 1.16)

Open **Settings** on the original site. Check the public title, creator and publisher with your
collaborators before confirming. Publication is permanent. Anyone with the URL can read those details,
including when opening the database itself requires permission. Signing up for a DOI is a separate step.

With a matching Python client, use the database created above.

```python
record = client.publish_database(database.id, title="Air quality in Vienna",
                                 creator="Air Monitoring Group", publisher="Example University")
print(record.record_url, record.first_published_at)
```

The REST equivalent is `PUT /api/v1/database/{database_id}/publish` with the three fields as JSON.
Retry a lost response with the same request. The server returns the original URL and time.
Changing the title in a retry does not edit the record. You can [queue a replica](../api/python.md#queue-a-replica)
after publication.

The record describes a database that can change. Cite a [saved subset](create-subset.md) for a particular
selection of rows. A new release needs a distinct record. Keep earlier records accessible.
