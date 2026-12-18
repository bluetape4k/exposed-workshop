# 07 JPA Migration: Advanced Migration (02-convert-jpa-advanced)

English | [한국어](./README.ko.md)

A migration module for JPA features that usually hide the most risk: joins, subqueries, inheritance tables, recursive trees, audit timestamps, CTEs, and optimistic locking. The tests show the Exposed schema and query shape directly so each replacement can be reviewed without relying on JPA runtime behavior.

## Learning Objectives

- Learn Exposed replacement strategies for advanced mappings and queries.
- Understand the key considerations when migrating optimistic locking and audit fields.
- Establish regression testing and performance measurement baselines.

## Prerequisites

- [`../01-convert-jpa-basic/README.md`](../01-convert-jpa-basic/README.md)

## Inheritance Mapping Strategy Comparison

| Strategy        | JPA Configuration               | Tables | Exposed Implementation                                   | Advantages                              | Disadvantages                           |
|-----------------|---------------------------------|--------|----------------------------------------------------------|-----------------------------------------|-----------------------------------------|
| Single Table    | `@Inheritance(SINGLE_TABLE)`    | 1      | Single `IntIdTable` + `dtype` column + nullable columns  | Fast queries without joins              | Many nullable columns, table bloat      |
| Joined Table    | `@Inheritance(JOINED)`          | 1+n    | Parent `IntIdTable` + child `IdTable` (FK=PK)            | Normalized schema, no column bloat      | Requires joins, multiple table writes   |
| Table Per Class | `@Inheritance(TABLE_PER_CLASS)` | n      | Independent `IntIdTable` per subtype                     | Table independence, single-table queries | Difficult cross-type queries, schema duplication |

## Exposed Implementation Patterns by Inheritance Strategy

### Single Table Inheritance

```kotlin
// Single table with dtype column to distinguish subtypes
object BillingTable : IntIdTable("billing") {
    val owner    = varchar("owner", 64).index()
    val swift    = varchar("swift", 16)
    val dtype    = enumerationByName<BillingType>("dtype", 32).default(BillingType.UNKNOWN)

    // CreditCard-only columns (nullable)
    val cardNumber  = varchar("card_number", 24).nullable()
    val expMonth    = integer("exp_month").nullable()
    val expYear     = integer("exp_year").nullable()

    // BankAccount-only columns (nullable)
    val accountNumber = varchar("account_number", 255).nullable()
    val bankName      = varchar("bank_name", 255).nullable()
}

// Query for subtype
BillingTable.selectAll()
    .where { BillingTable.dtype eq BillingType.CREDIT_CARD }
```

### Joined Table Inheritance

```kotlin
// Parent table
object PersonTable : IntIdTable("joined_person") {
    val name = varchar("person_name", 128)
    val ssn  = varchar("ssn", 128)
    init { uniqueIndex(name, ssn) }
}

// Child table — PK = FK to PersonTable
object EmployeeTable : IdTable<Int>("joined_employee") {
    override val id: Column<EntityID<Int>> = reference("id", PersonTable, onDelete = CASCADE)
    val empNo   = varchar("emp_no", 128)
    val empTitle = varchar("emp_title", 128)
    val managerId = reference("manager_id", EmployeeTable).nullable()  // self-reference
}

// JOIN required when querying
(PersonTable innerJoin EmployeeTable)
    .selectAll()
    .where { PersonTable.name eq "John" }
```

### Table Per Class Inheritance

```kotlin
// Independent table per subtype (common columns repeated)
object CreditCardTable : IntIdTable("credit_card") {
    val owner      = varchar("owner", 64)
    val cardNumber = varchar("card_number", 24)
    val expMonth   = integer("exp_month")
}

object BankAccountTable : IntIdTable("bank_account") {
    val owner         = varchar("owner", 64)
    val accountNumber = varchar("account_number", 255)
}

// UNION to query all
CreditCardTable.selectAll()
    .union(BankAccountTable.selectAll())
```

## Inheritance Strategy Diagram

![Inheritance Strategy diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-class-01.png)

## Domain ERDs

### Single Table Inheritance ERD

![Single Table Inheritance ERD diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-erd-02.png)

### Joined Table Inheritance ERD

![Joined Table Inheritance ERD diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-erd-03.png)

### Table Per Class Inheritance ERD

![Table Per Class Inheritance ERD diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-erd-04.png)

### TreeNode ERD (Self-reference Tree Structure)

![TreeNode ERD (Self-reference Tree Structure) diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-erd-05.png)

### Tree Structure Hierarchy Example

![Tree Structure Hierarchy Example diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-architecture-06.png)

## Inheritance Strategy Comparison Diagram

![Inheritance Strategy Comparison diagram](../../docs/images/readme-diagrams/07-jpa-02-convert-jpa-advanced-class-07.png)

## Advanced Feature JPA ↔ Exposed Conversion Reference

| Feature              | JPA Implementation                                     | Exposed Implementation                                        |
|----------------------|--------------------------------------------------------|---------------------------------------------------------------|
| Auditable created-at | `@CreatedDate` + `@EntityListeners`                    | `EntityHook.subscribe` or `by Delegates.observable`           |
| Auditable updated-at | `@LastModifiedDate` + `@EntityListeners`               | Subscribe to `EntityHook` `EntityChangeType.Updated`          |
| Optimistic locking   | `@Version val version: Int`                            | `VersionedAuditableEntity` + atomic single-row `flush()`; persisted batch flush is unsupported |
| Subquery             | JPQL `SELECT x FROM X x WHERE x.id IN (...)`           | `inSubQuery` / `exists`                                       |
| Self-join (tree)     | `@ManyToOne self` + CTE                                | `alias()` + recursive CTE (`WITH RECURSIVE`)                  |
| Full JOIN            | `JOIN FETCH` (INNER/LEFT only)                         | `fullJoin` / `crossJoin`                                      |
| Covering index       | `@Index(columnList="...")` hint                        | `addIndex(customIndexName, col1, col2)`                       |

## Example Map

Source location: `src/test/kotlin/exposed/examples/jpa`

| Directory          | Files                                                                                                      | Description                     |
|--------------------|------------------------------------------------------------------------------------------------------------|---------------------------------|
| `ex01_joins`       | `Ex01_Simple_Join.kt` ~ `Ex07_Misc_Join.kt`                                                                | INNER/FULL/LEFT/RIGHT/SELF JOIN |
| `ex02_subquery`    | `Ex01_SubQuery.kt`                                                                                         | Correlated subqueries, EXISTS   |
| `ex03_inheritance` | `Ex01_SingleTable_Inheritance.kt`, `Ex02_Joined_Table_Inheritance.kt`, `Ex03_TablePerClass_Inheritance.kt` | 3 inheritance strategies        |
| `ex04_tree`        | `Ex01_TreeNode.kt`, `TreeNodeSchema.kt`                                                                    | Self-Reference + CTE            |
| `ex05_auditable`   | `Ex01_AuditableEntity.kt`, `AuditableEntity.kt`                                                            | Auto-managed created/updated timestamps |
| `ex06_cte`         | `Ex01_CTE.kt`                                                                                              | CTE (Common Table Expression)   |
| `ex07_version`     | `Ex01_Version.kt`                                                                                          | DAO optimistic locking with version and audit fields |

The diagrams above replace the older source-tree ERD screenshots. Use them with the example map to jump from each JPA feature to the matching Exposed test.

## DAO Entity optimistic locking

Exposed DAO does not infer JPA's `@Version` contract from a `version` column.
This example consumes the published `bluetape4k-exposed-dao` API from the
`2.2.0-SNAPSHOT` development BOM and maps the table to
`VersionedAuditableEntity`. A persisted `flush()` issues one conditional update
with both the entity ID and the expected version. The successful statement
updates the business field, next version, `updatedBy`, and database-generated
`updatedAt` together.

Two entity instances can read version 0, but only the first single-row flush
succeeds. A stale flush raises `OptimisticLockConflictException`; the database
row and winner's audit values remain unchanged by the stale write, while the
pending write remains available for an explicit `refresh()` and retry. A flush
without changes returns `false`, and a persisted entity cannot use
`flushCache()` batch mode because a batch statement cannot carry each row's
version predicate. The surrounding transaction, rollback, and retry policy
remain application responsibilities. See [issue #293](https://github.com/bluetape4k/exposed-workshop/issues/293)
and the production contract in [bluetape4k-exposed#1013](https://github.com/bluetape4k/bluetape4k-exposed/issues/1013).
The module pins that snapshot BOM and the published core/DAO coordinates only in
this test configuration; the workshop-wide stable catalog remains unchanged.

## Running Tests

```bash
./gradlew :02-convert-jpa-advanced:test
./gradlew :02-convert-jpa-advanced:test --tests 'exposed.examples.jpa.ex07_version.Ex01_Version' -PuseFastDB=true
```

The first command runs the module's enabled dialect matrix. The second is the
fast H2-only consumer check used for a short feedback loop.

## Practice Checklist

- Verify equivalence of complex query/sort/pagination results.
- Validate the atomic stale-version conflict, audit-field preservation, and
  explicit refresh/retry policy in `ex07_version`.
- Treat no-op `flush()` and persisted `flushCache()` batch rejection as explicit
  API boundaries; Exposed DAO does not provide JPA-style automatic retries.

## Performance and Stability Checkpoints

- Remove lazy-loading-dependent code to prevent runtime errors.
- Track index/query plan regressions as CI metrics.

## Complex Scenarios

### 3 Inheritance Strategies

| JPA Strategy | Exposed Implementation File |
|---|---|
| `@Inheritance(SINGLE_TABLE)` | [`ex03_inheritance/Ex01_SingleTable_Inheritance.kt`](src/test/kotlin/exposed/examples/jpa/ex03_inheritance/Ex01_SingleTable_Inheritance.kt) |
| `@Inheritance(JOINED)` | [`ex03_inheritance/Ex02_Joined_Table_Inheritance.kt`](src/test/kotlin/exposed/examples/jpa/ex03_inheritance/Ex02_Joined_Table_Inheritance.kt) |
| `@Inheritance(TABLE_PER_CLASS)` | [`ex03_inheritance/Ex03_TablePerClass_Inheritance.kt`](src/test/kotlin/exposed/examples/jpa/ex03_inheritance/Ex03_TablePerClass_Inheritance.kt) |

### Subquery Patterns

- Correlated subquery / EXISTS subquery: [`ex02_subquery/Ex01_SubQuery.kt`](src/test/kotlin/exposed/examples/jpa/ex02_subquery/Ex01_SubQuery.kt)

### CTE (Common Table Expression)

- Exposed CTE API migration: [`ex04_tree/Ex01_TreeNode.kt`](src/test/kotlin/exposed/examples/jpa/ex04_tree/Ex01_TreeNode.kt)

### Auditing and Optimistic Locking

- `@CreatedDate/@LastModifiedDate`: [`ex05_auditable/Ex01_AuditableEntity.kt`](src/test/kotlin/exposed/examples/jpa/ex05_auditable/Ex01_AuditableEntity.kt)
- `@Version` optimistic locking: [`ex07_version/Ex01_Version.kt`](src/test/kotlin/exposed/examples/jpa/ex07_version/Ex01_Version.kt)

## Next Chapter

- [`../../08-coroutines/README.md`](../../08-coroutines/README.md)
