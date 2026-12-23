# Python API

Install the client that matches your DBRepo instance.

```shell
python -m pip install "dbrepo==@DBREPO_VERSION@"
```

- [REST client](../python/guide/rest-client.html)
- [AMQP client](../python/guide/amqp-client.html)
- [Python package on PyPI](https://pypi.org/project/dbrepo/@DBREPO_VERSION@/)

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
