# Exposed 1.6.1 JDBC MySQL Vector consumer fixture

English | [한국어](README.ko.md)

This standalone fixture shows how a JDBC application stores and reads fixed-size
embeddings in MySQL 9+ with the published `bluetape4k-exposed-mysql8:2.2.0-SNAPSHOT`
adapter and Exposed `1.6.1`. The fixture is intentionally outside the workshop
root build so the example proves a published-coordinate consumer boundary.

## Covered contract

- `Table.mysqlVector(name, dimensions)` registers a native `VECTOR(dimensions)`
  column without requiring a transaction during table declaration.
- Fixed-size and nullable `FloatArray` values round-trip through JDBC, and an
  update keeps the declared dimension contract.
- The generated DDL and `DISTANCE(..., 'COSINE')` expression are checked through
  Exposed's published SQL builder.
- A value with the wrong dimension fails before it can be sent to MySQL.
- The published graph contains Exposed `1.6.1` JDBC plus the MySQL adapter and
  does not contain R2DBC, DAO, Oracle, MariaDB, or PostgreSQL drivers.

The production API and its capability guard are implemented in
[bluetape4k-exposed#1007](https://github.com/bluetape4k/bluetape4k-exposed/issues/1007).
This consumer fixture is the JDBC example for
[exposed-workshop#286](https://github.com/bluetape4k/exposed-workshop/issues/286).
Oracle and `pgvector` are deliberately outside the supported scope.

## Run

The default test is Docker-free and verifies lazy registration and the
unsupported-context guard:

```bash
./gradlew -p consumer-fixtures/exposed-161-jdbc-vector test \
  --dependency-verification=strict --no-daemon --no-configuration-cache
```

Run the sequential MySQL 9 integration lane explicitly. The container image is
`mysql:9.0` by default and can be replaced with `MYSQL_VECTOR_IMAGE`:

```bash
MYSQL_VECTOR_RUN=true \
  ./gradlew -p consumer-fixtures/exposed-161-jdbc-vector cleanTest test \
  --dependency-verification=strict --no-daemon --no-configuration-cache
```

The fixture does not print credentials or connection URLs. A remote HeatWave
endpoint is not required for the deterministic SQL-generation check; any
capability-specific live query must be supplied by a separately secured test
environment and is not enabled by default.

## Graph and provenance checks

```bash
python3 consumer-fixtures/exposed-161-jdbc-vector/scripts/verify_consumer_repository_contract.py --self-test
python3 consumer-fixtures/exposed-161-jdbc-vector/scripts/run_consumer_graph_checks.py \
  --fixture consumer-fixtures/exposed-161-jdbc-vector
```

The graph assertion is fail-closed: it compares the resolved published
coordinates and edges with `scripts/approved-dependency-closure.json`. Snapshot
coordinates are allow-listed and checked by the pinned manifest and signer
trust file; Maven Central dependencies remain protected by Gradle verification
metadata. Do not refresh verification metadata without reviewing the resulting
diff.
