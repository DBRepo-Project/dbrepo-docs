# Replicate a database

A primary site accepts writes. Each replica receives the schema, historical rows and subsequent changes.
Replication is asynchronous. A queued request tells you that work has been accepted. Verify completion
on the **Replication** page before relying on the copy.

From 1.16, publish the database record at the primary site before adding replicas.
Do not pass replica URLs at creation. Verify that each replica reports the same `record_url`
and `first_published_at` as the primary. Local database IDs can differ.

## Before the first transfer

1. Back up metadata, versioned databases and outboxes. Upgrade participating sites together.
   Apply the [database migrations](maintainer-guide/updating.md) before restarting services.
2. Use HTTPS origins without paths. Configure [trusted peers and credentials](maintainer-guide/configuration.md#replication-peers)
   on both sites. If the destination must stay private, enable private replicas before sending the first copy.
3. On the primary, open **Replication**, choose **Add replica**, select a database and enter the target origin.
   Alternatively, [queue the job from Python](api/python.md#queue-a-replica).
4. Follow [preparation and initial transfer](dev/replication-existing-databases.md). On the receiving site,
   map the incoming owner to a local user and check access with a normal account.
5. Compare a saved subset against the primary using its original query identifier, row count and result hash.
   If history is incomplete, inspect the [outbox and recovery guide](dev/replication-outbox-recovery.md)
   before retrying. Keep the primary and the outbox intact.

## Operational notes for 1.15.0

- Snapshot chunks can reach 4 MiB before Base64 encoding. Allow at least 6 MiB on the snapshot route at every
  proxy, including the gateway. An HTTP 413 needs a configuration change before retrying.
- Use a canonical base URL with HTTPS outside loopback. Keep the Helm replication service enabled while the
  gateway references its hostname.
- Before activation, inspect any existing column named `replication_key` and its default, constraints and
  use in historical subsets. Back up affected tables. Check imported values and saved projections after migration.
- For databases with over a thousand tables, check request size limits during registration.
  After a dashboard outage, verify that views reached the destination.

See also [RabbitMQ transport](dev/replication-rabbitmq.md) and
[permanent deletion across sites](maintainer-guide/purge-archived-table.md).
