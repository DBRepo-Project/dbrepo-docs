# Python API

Install the client that matches your DBRepo instance.

```shell
python -m pip install "dbrepo==@PYTHON_VERSION@"
```

- [REST client](../python/guide/rest-client.html)
- [AMQP client](../python/guide/amqp-client.html)
- [Python package on PyPI](https://pypi.org/project/dbrepo/@PYTHON_VERSION@/)

## Publish a database (from 1.16)

`create_database` defaults to private access. Public flags from older clients cannot publish a draft.
Use [publish_database](../user-guide/create-database.md#publish-a-record-from-116) before changing public
access or adding replica sites. The response includes `publication_state`, `first_published_at` and
`record_url`. Earlier servers may omit these fields.

## Queue a replica

Use a database owner or system account on the primary site. Configure the
[allowed destinations](../dev/replication-existing-databases.md) on the server first.

```python
import os
from dbrepo.RestClient import RestClient

client = RestClient(endpoint=os.environ["DBREPO_URL"],
                    username=os.environ["DBREPO_USER"],
                    password=os.environ["DBREPO_PASSWORD"])
job = client.add_database_replica(os.environ["DATABASE_ID"], "https://replica.example.org")
print(job)
```

Acceptance queues the transfer. Check the replication page for progress and failures.
See the [quickstart](../user-guide/quickstart.md) for reading and importing data.
