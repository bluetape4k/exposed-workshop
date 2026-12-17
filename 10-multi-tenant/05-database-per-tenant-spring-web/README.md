# Database-per-Tenant Spring Web (05)

English | [한국어](./README.ko.md)

This Spring MVC example routes each tenant to a separate datasource and
physical H2 database. It contrasts with the schema-per-tenant example: instead
of switching schemas on one shared connection pool, each accepted tenant owns a
dedicated Hikari pool and Exposed `Database`.

Use this strategy when tenant data must be isolated at backup, restore,
retention, migration, or operational ownership boundaries. Do not use a request
header as the final production trust source; this workshop keeps
`X-Tenant-ID` simple so the datasource routing boundary is visible. Production
systems should bind tenant identity to authenticated claims or server-side
session state.

The R2DBC counterpart is tracked in [issue #249](https://github.com/bluetape4k/exposed-r2dbc-workshop/issues/249) and the
`10-multi-tenant/04-connection-factory-per-tenant-spring-webflux` module in
[`exposed-r2dbc-workshop`](https://github.com/bluetape4k/exposed-r2dbc-workshop/tree/develop/10-multi-tenant/04-connection-factory-per-tenant-spring-webflux).

## Dependency

The example consumes the published timestamped development build
`2.1.0-20260907.153611-1` for the
shared tenant JDBC registry:

```kotlin
implementation(libs.exposed.tenant.jdbc.snapshot)
```

The local `@ConfigurationProperties` wrapper binds `Map<String,
TenantJdbcSettings>`. The Spring-independent `:tenant-jdbc-support` module
normalizes tenant keys, rejects duplicate or missing tenants, validates Hikari
settings, and connects the map to the provider registry factory.

## Architecture Diagram

![Database-per-Tenant Spring Web Architecture diagram](../../docs/images/readme-diagrams/10-multi-tenant-05-database-per-tenant-spring-web-architecture-01.png)

## Request Flow

![Database-per-Tenant Spring Web Sequence diagram](../../docs/images/readme-diagrams/10-multi-tenant-05-database-per-tenant-spring-web-sequence-02.png)

## Strategy

| Concern | Database-per-tenant behavior |
|---|---|
| Tenant resolution | `TenantFilter` reads one `X-Tenant-ID` header and accepts only `acme` or `globex` |
| Fallback | No default datasource; missing tenant returns 400 and unknown tenant returns 404 |
| Routing boundary | `TenantTransaction` resolves the current tenant and calls Exposed `transaction(database)` |
| Isolation | Every tenant has a different H2 JDBC URL and a different Hikari pool |
| Configuration boundary | Spring binding stays in this example; shared support owns normalization, duplicate/missing validation, Hikari creation, and provider factory wiring |
| Lifecycle | `TenantJdbcResourceRegistry<TenantId>` owns each Hikari `DataSource` and Exposed `Database`, unregisters and closes them in reverse order, and exposes idempotent `close()` through the Spring bean lifecycle |
| Bootstrap | `InventorySeeder` creates `inventory_items` and seeds distinct rows per tenant database |

## JDBC and R2DBC counterpart

This example is the JDBC counterpart to
[`exposed-r2dbc-workshop#249`](https://github.com/bluetape4k/exposed-r2dbc-workshop/issues/249).
The matching WebFlux module is
[`10-multi-tenant/04-connection-factory-per-tenant-spring-webflux`](https://github.com/bluetape4k/exposed-r2dbc-workshop/tree/develop/10-multi-tenant/04-connection-factory-per-tenant-spring-webflux).
Both examples keep tenant selection explicit and fail closed; authentication and
authorization are outside this workshop's scope.

| Policy | JDBC example | R2DBC counterpart |
|---|---|---|
| Tenant carrier | Servlet filter and cleaned `ThreadLocal` | Reactor `Context` |
| Resource lookup | `TenantJdbcResourceRegistry.databaseFor(tenant)` | `TenantR2dbcResourceRegistry.databaseFor(tenant)` |
| Transaction | `transaction(database = databaseFor(tenant))` | `suspendTransaction(db = databaseFor(tenant))` |
| Fallback | No default datasource; missing or unknown tenant is an HTTP error | No implicit global or default database when context is missing |
| Ownership | Registry owns the Hikari datasource and Exposed database and closes them during shutdown | Borrowed and owned registry modes define whether input pools are closed |

The registry lookup is not an authorization decision. The request must already
have a validated tenant identity before `databaseFor` and the explicit
`transaction(database = ...)` call are made.

## JDBC/R2DBC Policy Boundary

The two examples keep the same fail-closed tenant policy while using different
request and transaction carriers. This module is the JDBC consumer; the
**R2DBC counterpart** is linked above.

| Policy | JDBC example | R2DBC counterpart |
|---|---|---|
| Tenant propagation | `TenantFilter` binds the validated `acme` or `globex` tenant in a `ThreadLocal` and clears it in `finally`. | The WebFlux filter binds the validated tenant in Reactor `Context` and does not use a thread-local carrier. |
| Resource lookup | `TenantJdbcResourceRegistry.databaseFor(tenant)` performs an exact lookup, so tenant A/B resolve to different physical databases. | `TenantR2dbcResourceRegistry.databaseFor(tenant)` performs the corresponding exact lookup for each tenant connection factory/database. |
| Transaction | The selected database must be passed explicitly as `transaction(database=...)`; the implementation uses `transaction(registry.databaseFor(tenant))` and never relies on an argument-free global transaction. | `suspendTransaction` receives the selected `R2dbcDatabase`; it does not silently select a global database. |
| Missing/unknown tenant | Missing or unknown tenants fail closed with an HTTP error. **No default datasource** is used for the request path. | Missing or unknown tenants fail closed; the HTTP path has no implicit global database fallback. |
| Ownership/lifecycle | After the factory returns, `TenantJdbcResourceRegistry` owns each Hikari `DataSource` and Exposed `Database`, unregisters and closes them in reverse order, and exposes idempotent `close()`. Stop accepting new requests and drain in-flight work before Spring closes the registry. | The counterpart distinguishes borrowed resources from owned pools: borrowed resources remain with their application owner, while an owned registry closes only the pools it owns after request drain. |
| Authentication/authorization scope | This workshop does not implement authentication or authorization. `X-Tenant-ID` is only a routing input; production code must derive the tenant from authenticated claims or server-side session state and authorize it before lookup. | The counterpart keeps the same boundary: transport-level tenant routing is not tenant authorization. |

The exact lookup and explicit transaction boundary are covered by the module
test command below; there is no fallback from a missing or unknown tenant to
another tenant's database.

## Run

```bash
./gradlew :05-database-per-tenant-spring-web:bootRun
```

```bash
curl -H 'X-Tenant-ID: acme' \
  http://localhost:8080/inventory/ACME-ROUTER-001

curl -H 'X-Tenant-ID: globex' \
  http://localhost:8080/inventory/GLOBEX-DRONE-001
```

## Test

```bash
./gradlew :05-database-per-tenant-spring-web:test
```

The tests cover isolated reads and writes, missing and unknown tenants, no
fallback routing, parallel request `ThreadLocal` cleanup, rollback behavior,
per-tenant DDL bootstrap, and datasource close behavior.

The provider registry owns the datasource and Exposed database after the
factory returns. Before application shutdown, callers must stop accepting new
tenant requests and drain in-flight work before the Spring bean invokes
`close()`.

## CI Coverage

The module uses H2-only tenant databases and is included in selected examples
CI. It does not need a separate Testcontainers shard.
