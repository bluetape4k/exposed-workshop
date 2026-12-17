# Database-per-Tenant Spring Web (05)

[English](./README.md) | 한국어

이 Spring MVC 예제는 각 tenant를 별도 datasource와 물리 H2 데이터베이스로
라우팅합니다. schema-per-tenant 예제와 달리 하나의 connection pool에서
schema를 바꾸지 않고, 허용된 tenant마다 전용 Hikari pool과 Exposed
`Database`를 둡니다.

이 전략은 tenant별 백업, 복구, 보존 정책, 마이그레이션, 운영 소유권을 강하게
분리해야 할 때 적합합니다. 이 워크숍은 datasource routing 경계를 명확히
보여주기 위해 `X-Tenant-ID`를 단순화해 사용합니다. 운영 환경에서는 tenant
identity를 인증 claim 또는 서버 측 session 상태와 반드시 연결해야 합니다.

## 의존성

공용 tenant JDBC registry는 배포된 `2.1.0-20260907.153611-1` 개발 버전을
사용합니다.

```kotlin
implementation(libs.exposed.tenant.jdbc.snapshot)
```

이 예제의 `@ConfigurationProperties` wrapper는
`Map<String, TenantJdbcSettings>`를 binding합니다. Spring과 무관한
`:tenant-jdbc-support` 모듈이 tenant key 정규화, 중복·누락 tenant 거부, Hikari
설정 검증, provider registry factory 연결을 공통으로 담당합니다.

## Architecture Diagram

![Database-per-Tenant Spring Web Architecture diagram](../../docs/images/readme-diagrams/10-multi-tenant-05-database-per-tenant-spring-web-architecture-01.png)

## Request Flow

![Database-per-Tenant Spring Web Sequence diagram](../../docs/images/readme-diagrams/10-multi-tenant-05-database-per-tenant-spring-web-sequence-02.png)

## 전략

| 관심사 | Database-per-tenant 동작 |
|---|---|
| Tenant resolution | `TenantFilter`가 하나의 `X-Tenant-ID` header를 읽고 `acme`, `globex`만 허용합니다 |
| Fallback | 기본 datasource가 없습니다. tenant 누락은 400, 알 수 없는 tenant는 404입니다 |
| Routing boundary | `TenantTransaction`이 현재 tenant를 해석하고 Exposed `transaction(database)`를 호출합니다 |
| Isolation | 각 tenant는 서로 다른 H2 JDBC URL과 Hikari pool을 가집니다 |
| Configuration boundary | Spring binding은 이 예제에 남기고, 공용 support가 정규화·중복/누락 검증·Hikari 생성·provider factory 연결을 담당합니다 |
| Lifecycle | `TenantJdbcResourceRegistry<TenantId>`가 각 Hikari `DataSource`와 Exposed `Database`를 소유하고 역순으로 등록 해제·종료하며, Spring bean lifecycle을 통해 idempotent `close()`를 노출합니다 |
| Bootstrap | `InventorySeeder`가 tenant database마다 `inventory_items`를 만들고 서로 다른 seed row를 넣습니다 |

## JDBC와 R2DBC 대응 예제

이 예제는
[`exposed-r2dbc-workshop#249`](https://github.com/bluetape4k/exposed-r2dbc-workshop/issues/249)의
JDBC 대응 예제입니다. 대응하는 WebFlux 모듈은
[`10-multi-tenant/04-connection-factory-per-tenant-spring-webflux`](https://github.com/bluetape4k/exposed-r2dbc-workshop/tree/develop/10-multi-tenant/04-connection-factory-per-tenant-spring-webflux)입니다.
두 예제 모두 tenant 선택을 명시적으로 수행하고 fail-closed를 지키며,
인증·인가는 이 워크숍의 범위가 아닙니다.

| 정책 | JDBC 예제 | R2DBC 대응 예제 |
|---|---|---|
| Tenant 전달 | servlet filter와 정리되는 `ThreadLocal` | Reactor `Context` |
| Resource 조회 | `TenantJdbcResourceRegistry.databaseFor(tenant)` | `TenantR2dbcResourceRegistry.databaseFor(tenant)` |
| Transaction | `transaction(database = databaseFor(tenant))` | `suspendTransaction(db = databaseFor(tenant))` |
| Fallback | 기본 datasource가 없습니다. 누락·미등록 tenant는 HTTP 오류입니다 | context가 없을 때 암묵적인 global/default database를 사용하지 않습니다 |
| 소유권 | registry가 Hikari datasource와 Exposed database를 소유하고 종료 시 닫습니다 | borrowed/owned registry 모드가 입력 pool 종료 여부를 구분합니다 |

registry 조회 자체는 권한 판단이 아닙니다. `databaseFor`와 명시적인
`transaction(database = ...)`를 호출하기 전에 요청 tenant identity를
검증해야 합니다.

## JDBC/R2DBC 정책 경계

두 예제는 요청 전달 방식과 transaction 구현은 다르지만, tenant를 찾지
못하면 우회하지 않는 fail-closed 정책은 동일하게 유지합니다. 이 모듈은 JDBC
consumer이고, 위 링크의 **R2DBC 대응 예제**가 비교 대상입니다.

| 정책 | JDBC 예제 | R2DBC 대응 예제 |
|---|---|---|
| Tenant 전달 | `TenantFilter`가 검증된 `acme` 또는 `globex`를 `ThreadLocal`에 binding하고 `finally`에서 정리합니다. | WebFlux filter가 검증된 tenant를 Reactor `Context`에 binding하며 thread-local carrier는 사용하지 않습니다. |
| 리소스 조회 | `TenantJdbcResourceRegistry.databaseFor(tenant)`가 exact lookup을 수행하므로 tenant A/B는 서로 다른 물리 database를 사용합니다. | `TenantR2dbcResourceRegistry.databaseFor(tenant)`가 tenant별 connection factory/database를 동일한 방식으로 exact lookup합니다. |
| Transaction | 선택한 database를 `transaction(database=...)`에 명시적으로 전달해야 합니다. 구현은 `transaction(registry.databaseFor(tenant))`를 사용하며 인자 없는 global transaction에 의존하지 않습니다. | `suspendTransaction`에 선택한 `R2dbcDatabase`를 전달하며 global database를 암묵적으로 선택하지 않습니다. |
| Tenant 누락/미등록 | tenant 누락과 미등록은 HTTP 오류로 fail-closed 처리합니다. 요청 경로에는 **기본 datasource가 없습니다**. | tenant 누락과 미등록은 fail-closed 처리하며 HTTP 경로에 암묵적인 global database fallback이 없습니다. |
| 소유권/수명주기 | factory가 반환한 뒤 `TenantJdbcResourceRegistry`가 각 Hikari `DataSource`와 Exposed `Database`를 소유하고 역순으로 등록 해제·종료하며 idempotent `close()`를 제공합니다. Spring이 registry를 닫기 전에 새 요청을 막고 진행 중인 작업을 drain해야 합니다. | 대응 예제는 borrowed resource와 owned pool을 구분합니다. borrowed resource는 애플리케이션 owner가 계속 소유하고, owned registry는 자신이 소유한 pool만 요청 drain 이후 종료합니다. |
| 인증·인가 범위 | 이 워크숍은 인증·인가를 구현하지 않습니다. `X-Tenant-ID`는 라우팅 입력일 뿐이며 운영 코드는 인증 claim 또는 서버 측 session에서 tenant를 얻고 lookup 전에 인가해야 합니다. | 대응 예제도 같은 경계를 유지합니다. 전송 계층의 tenant routing은 tenant authorization이 아닙니다. |

아래 module test 명령이 exact lookup과 명시적 transaction 경계를 검증합니다.
tenant가 누락되거나 미등록되어도 다른 tenant database로 fallback하지 않습니다.

## 실행

```bash
./gradlew :05-database-per-tenant-spring-web:bootRun
```

```bash
curl -H 'X-Tenant-ID: acme' \
  http://localhost:8080/inventory/ACME-ROUTER-001

curl -H 'X-Tenant-ID: globex' \
  http://localhost:8080/inventory/GLOBEX-DRONE-001
```

## 테스트

```bash
./gradlew :05-database-per-tenant-spring-web:test
```

테스트는 격리된 read/write, tenant 누락/미등록 오류, fallback 금지,
병렬 request의 `ThreadLocal` 정리, rollback, tenant별 DDL bootstrap,
datasource close 동작을 검증합니다.

factory가 `DataSource`를 반환한 뒤에는 provider registry가 datasource와 Exposed
database의 lifecycle을 소유합니다. 애플리케이션을 종료하기 전에 새 tenant
request를 차단하고 진행 중인 작업을 drain한 뒤 Spring bean lifecycle이
`close()`를 호출하도록 구성해야 합니다.

## CI Coverage

이 모듈은 H2-only tenant database를 사용하므로 selected examples CI에
포함합니다. 별도 Testcontainers shard는 필요하지 않습니다.
