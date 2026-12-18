# Exposed 1.6.1 JDBC custom ID consumer fixture

English | [한국어](README.ko.md)

This standalone fixture verifies the published-coordinate JDBC boundary for
custom ID strategies with Exposed `1.6.1` and
`bluetape4k-exposed-dao:2.2.0-SNAPSHOT`. It stays outside the workshop root
build so the test consumes the published artifacts and keeps the JDBC-only
dependency graph visible.

## Covered contract

- `KsuidTable` generates an ID that can be inserted, selected, and ordered by
  a JDBC consumer.
- `TimebasedUUIDTable` is consumed as `EntityID<java.util.UUID>` through
  `TimebasedUUIDEntity` and `TimebasedUUIDEntityClass`.
- `KotlinUuidTable` is consumed as `EntityID<kotlin.uuid.Uuid>` through
  Exposed's `UuidEntity` and `UuidEntityClass`.
- The fixture keeps the published graph free of Exposed R2DBC and R2DBC driver
  coordinates; no dependency was added for the custom-ID contract.

The JDBC workshop example and comparison test are tracked by
[exposed-workshop#287](https://github.com/bluetape4k/exposed-workshop/issues/287).
The coroutine/R2DBC counterpart is tracked by
[exposed-r2dbc-workshop#251](https://github.com/bluetape4k/exposed-r2dbc-workshop/issues/251).

## Run

The test is Docker-free and uses H2:

```bash
./gradlew -p consumer-fixtures/exposed-161-jdbc test \
  --dependency-verification=strict --no-daemon --no-configuration-cache
```

## Graph and provenance checks

```bash
python3 consumer-fixtures/exposed-161-jdbc/scripts/verify_consumer_repository_contract.py --self-test
python3 consumer-fixtures/exposed-161-jdbc/scripts/run_consumer_graph_checks.py \
  --fixture consumer-fixtures/exposed-161-jdbc
```

The graph check is fail-closed: it compares the resolved published
coordinates and edges with the approved closure. Do not refresh verification
metadata or the approved graph without reviewing the resulting dependency
diff.
