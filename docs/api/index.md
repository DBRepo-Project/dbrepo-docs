---
author: Martin Weise
---

The API guide describes entry points that can be used to interact with the repository:

<div class="grid cards" markdown>

-   :material-language-python:{ .lg .middle } **Python API**

    ---

    This API is a convenience wrapper for data scientists and cover most of the REST API.

    [:octicons-arrow-right-24: Getting started](python)

-   :material-api:{ .lg .middle } **REST API**

    ---

    This API manages the entire system. Every component can be managed using this API.

    [:octicons-arrow-right-24: Swagger UI](../openapi/swagger-ui.html)
    [:octicons-arrow-right-24: Reference](rest)

-   :material-queue-first-in-last-out:{ .lg .middle } **AMQP / MQTT API**

    ---

    This API can be used to ingest data from IoT sensors.

    [:octicons-arrow-right-24: Getting started](broker)

-   :material-archive-arrow-down-outline:{ .lg .middle } **OAI-PMH API**

    ---

    This API lets agents of metadata aggregators index datasets.

    [:octicons-arrow-right-24: Getting started](oai-pmh)

-   :material-database-outline:{ .lg .middle } **JDBC API**

    ---

    This API is the main connection to the MariaDB databases.

    Only available to system administrators.

</div>
