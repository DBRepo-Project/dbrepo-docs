# Get started with DBRepo @DBREPO_VERSION@

## Work with data

If your institution already runs DBRepo, open its website and follow the
[quickstart](user-guide/quickstart.md). You can [create a database](user-guide/create-database.md),
[select a subset](user-guide/create-subset.md) or use the
[Python client](api/python.md) to query data from a notebook.

## Run your own instance

For a local trial, follow the [Docker Compose guide](maintainer-guide/install-docker.md).
The release installer downloads the matching configuration, pulls the images and
generates secrets. Run it in a new directory. Keep the generated `.env` file private.

For a cluster, follow the [Kubernetes guide](maintainer-guide/install-kubernetes.md).
To connect two sites, review the [replication prerequisites](replication.md)
before configuring the destination.

## Upgrade an existing instance

Read the [changelog](dev/changelog.md) and [upgrade steps](maintainer-guide/updating.md)
before replacing any containers. Back up the existing installation and preserve
its secrets and data volumes.
