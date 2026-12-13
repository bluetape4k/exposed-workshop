# 05 Exposed DML: Basic Operations (01-dml)

English | [한국어](./README.ko.md)

A module for learning the core DML syntax of the current Exposed DSL: SELECT, INSERT, UPDATE, DELETE, UPSERT, aggregation, JOIN, CTE, and dialect-specific extensions. Every example is test code, so the same scenarios also document DB dialect differences.

## Learning Objectives

- Learn SELECT/INSERT/UPDATE/DELETE/UPSERT patterns.
- Practice combinations of conditions, joins, aggregations, subqueries, and pagination.
- Distinguish per-DB feature support for functions such as DISTINCT ON, RETURNING, and MERGE.

## Prerequisites

- [`../04-exposed-ddl/README.md`](../../04-exposed-ddl/README.md)
- Basic Exposed DSL syntax

## Key Concepts

### SELECT

```kotlin
// Basic query
Cities.selectAll()
    .where { Cities.name eq "Seoul" }
    .orderBy(Cities.name)
    .limit(10)

// Multiple conditions
Users.selectAll()
    .where { (Users.age greaterEq 20) and (Users.city.isNotNull()) }
    .andWhere { Users.name like "K%" }

// Subquery
Orders.selectAll()
    .where { Orders.userId inSubQuery Users.select(Users.id).where { Users.active eq true } }
```

### INSERT / BATCH INSERT

```kotlin
// Single insert
Cities.insert {
    it[name] = "Busan"
    it[country] = "KR"
}

// Batch insert (performance optimization)
Cities.batchInsert(cityList) { city ->
    this[Cities.name] = city.name
    this[Cities.country] = city.country
}

// Insert and return ID
val newId = Cities.insertAndGetId {
    it[name] = "Incheon"
}
```

### UPDATE

```kotlin
Cities.update({ Cities.id eq targetId }) {
    it[name] = "Updated Name"
}
```

### OPTIMISTIC LOCKING (VERSIONED UPDATE)

Use a version column in the `UPDATE` predicate when two consumers may edit the
same row. The database reports `affectedRows == 0` when the snapshot is stale;
the consumer then distinguishes a missing row from a version conflict, rolls
back the failed transaction when needed, reloads the row, and retries.

```kotlin
val updatedRows = OptimisticDocuments.update({
    (OptimisticDocuments.id eq snapshot.id) and
        (OptimisticDocuments.entityVersion eq snapshot.entityVersion)
}) {
    it[OptimisticDocuments.title] = newTitle
    it[OptimisticDocuments.entityVersion] = OptimisticDocuments.entityVersion + 1
}

check(updatedRows == 1) { "stale snapshot or missing row" }
```

[`Ex24_OptimisticLock.kt`](src/test/kotlin/exposed/examples/dml/Ex24_OptimisticLock.kt)
uses two independent snapshots against the real JDBC database to demonstrate a
successful writer, a stale-writer conflict, missing-row classification, and an
explicit rollback before retry. The helper uses only Exposed DSL binding; it
does not compose raw SQL strings. The production repository contract is tracked
in [bluetape4k-exposed#1005](https://github.com/bluetape4k/bluetape4k-exposed/issues/1005).

### UPSERT (INSERT OR UPDATE)

```kotlin
// Update on conflict
WordTable.upsert {
    it[word] = "hello"
    it[count] = 1
}

// Update only specific columns on conflict
WordTable.upsert(onUpdate = listOf(WordTable.count to (WordTable.count + intLiteral(1)))) {
    it[word] = "hello"
    it[count] = 1
}

// Batch upsert
WordTable.batchUpsert(words) { w ->
    this[WordTable.word] = w
    this[WordTable.count] = 1
}
```

### DELETE

```kotlin
Cities.deleteWhere { Cities.id eq targetId }
```

## DML Flow Diagram

![DML Flow Diagram diagram](../../docs/images/readme-diagrams/05-exposed-dml-01-dml-architecture-01.png)

## CRUD Sequence Diagram

![CRUD Sequence Diagram diagram](../../docs/images/readme-diagrams/05-exposed-dml-01-dml-sequence-02.png)

## JDBC Optimistic Locking Sequence

![JDBC optimistic locking conflict and retry sequence](../../docs/images/readme-diagrams/05-exposed-dml-01-dml-sequence-03.png)

## City-User Domain ERD

![City-User Domain ERD diagram](../../docs/images/readme-diagrams/05-exposed-dml-01-dml-erd-03.png)

## Example Map

Source location: `src/test/kotlin/exposed/examples/dml`

| Category        | Files                                                                                                                                                                                                                                |
|-----------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Basic DML       | `Ex01_Select.kt`, `Ex02_Insert.kt`, `Ex03_Update.kt`, `Ex04_Upsert.kt`, `Ex05_Delete.kt`                                                                                                                                            |
| Advanced SELECT | `Ex06_Exists.kt`, `Ex07_DistinctOn.kt`, `Ex08_Count.kt`, `Ex09_GroupBy.kt`, `Ex10_OrderBy.kt`, `Ex11_Join.kt`                                                                                                                       |
| Advanced DML    | `Ex12_InsertInto_Select.kt`, `Ex13_Replace.kt`, `Ex14_MergeBase.kt`, `Ex14_MergeTable.kt`, `Ex14_MergeSelect.kt`, `Ex15_Returning.kt`                                                                                               |
| Concurrency     | `Ex24_OptimisticLock.kt`, `OptimisticLockingExample.kt`                                                                                                                        |
| Performance/Extension | `Ex16_FetchBatchedResults.kt`, `Ex17_Union.kt`, `Ex20_AdjustQuery.kt`, `Ex21_Arithmetic.kt`, `Ex22_ColumnWithTransform.kt`, `Ex23_Conditions.kt`, `Ex30_Explain.kt`, `Ex40_LateralJoin.kt`, `Ex50_RecursiveCTE.kt`, `Ex51_CteQueryBuilder.kt`, `Ex99_Dual.kt` |

## Feature Support by DB

| Feature        | H2 | PostgreSQL | MySQL V8 | MariaDB |
|----------------|----|------------|----------|---------|
| `DISTINCT ON`  | O  | O          | X        | X       |
| `RETURNING`    | O  | O          | X        | X       |
| `MERGE`        | O  | O          | X        | X       |
| `REPLACE`      | X  | X          | O        | O       |
| `LATERAL JOIN` | X  | O          | O        | X       |
| `CTE (WITH)`   | O  | O          | O        | O       |
| `UPSERT`       | O  | O          | O        | O       |
| Versioned conditional `UPDATE` | O  | O          | O        | –       |

## Running Tests

```bash
./gradlew :01-dml:test
```

Fast test run targeting H2 only:

```bash
./gradlew :01-dml:test -PuseFastDB=true
```

## Practice Checklist

- Run the same query on H2/PostgreSQL/MySQL and record the differences.
- Modify a `JOIN + GROUP BY + HAVING` combination query yourself.
- Document fallback strategies for DB-dependent features like `RETURNING`, `MERGE`, and `DISTINCT ON`.
- Run `Ex24_OptimisticLock` with H2, PostgreSQL, and MySQL V8; inspect the
  stale-writer conflict and the explicit rollback before retry.

## Per-DB Notes

- `withDistinctOn`: Primarily for PostgreSQL/H2
- `replace`: MySQL/MariaDB only
- `returning`: Check DB support before use
- `merge`: Differences in syntax and support range per DB
- `Ex24_OptimisticLock`: H2, PostgreSQL, and MySQL V8 are the default tested
  dialects; MariaDB is not part of this consumer example.

## Performance and Stability Checkpoints

- Limit memory usage with `fetchBatchedResults` and pagination for large queries
- Verify index usage for join/aggregation queries with `EXPLAIN`
- Use `adjustWhere` to maintain clear query intent when combining dynamic conditions

## Complex Scenarios

### CTE (Common Table Expression)

Learn how to run recursive CTEs as raw SQL. Use `WITH RECURSIVE` syntax to query hierarchical data (tree structures).

- Example: [`Ex50_RecursiveCTE.kt`](src/test/kotlin/exposed/examples/dml/Ex50_RecursiveCTE.kt)
- Query Builder example: [`Ex51_CteQueryBuilder.kt`](src/test/kotlin/exposed/examples/dml/Ex51_CteQueryBuilder.kt)
- Raw SQL example support: PostgreSQL, MySQL V8, MariaDB.
- Query Builder example support: H2, PostgreSQL, MySQL V8.

### Window Function

Window functions that compute rank/cumulative sums per row without aggregation are covered in the `03-functions` module.

- Example: [`../03-functions/src/test/kotlin/exposed/examples/functions/Ex05_WindowFunction.kt`](../03-functions/src/test/kotlin/exposed/examples/functions/Ex05_WindowFunction.kt)

### Upsert Patterns

Choose between updating on conflict or ignoring (DO NOTHING).

- Single upsert: `Table.upsert { ... }`
- Batch upsert: `Table.batchUpsert(...)`
- Example: [`Ex04_Upsert.kt`](src/test/kotlin/exposed/examples/dml/Ex04_Upsert.kt)

### MERGE Statement

Process INSERT/UPDATE/DELETE against a target table in one statement based on a source table/query.

- Examples: [`Ex14_MergeBase.kt`](src/test/kotlin/exposed/examples/dml/Ex14_MergeBase.kt), [`Ex14_MergeSelect.kt`](src/test/kotlin/exposed/examples/dml/Ex14_MergeSelect.kt), [`Ex14_MergeTable.kt`](src/test/kotlin/exposed/examples/dml/Ex14_MergeTable.kt)
- Supported DBs: PostgreSQL, Oracle, SQL Server (not MySQL)

### Lateral JOIN

LATERAL JOIN pattern where subqueries can reference columns from the outer query.

- Example: [`Ex40_LateralJoin.kt`](src/test/kotlin/exposed/examples/dml/Ex40_LateralJoin.kt)
- Supported DBs: PostgreSQL, MySQL V8

## Next Module

- [`../02-types/README.md`](../02-types/README.md)
