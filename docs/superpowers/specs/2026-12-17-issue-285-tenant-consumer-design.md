# Issue #285 JDBC tenant registry와 R2DBC 정책 비교 예제 설계

## 목표와 범위

[`exposed-workshop#285`](https://github.com/bluetape4k/exposed-workshop/issues/285)는 기존 JDBC database-per-tenant 예제를 기준으로
`bluetape4k-exposed`의 tenant R2DBC database adapter 소비 흐름을 비교할 수 있는
소비자 예제로 검증한다. 상위 Epic은
[`bluetape4k-exposed#1003`](https://github.com/bluetape4k/bluetape4k-exposed/issues/1003),
생산자 계약은
[`bluetape4k-exposed#1006`](https://github.com/bluetape4k/bluetape4k-exposed/issues/1006)이며,
R2DBC counterpart는
[`exposed-r2dbc-workshop#249`](https://github.com/bluetape4k/exposed-r2dbc-workshop/issues/249)이다.

이번 작업은 새 Gradle module이나 production API를 만들지 않는다. 이미 있는
`10-multi-tenant/05-database-per-tenant-spring-web`을 확장하고, 두 locale
README와 consumer 테스트에서 다음 정책을 서로 대조한다.

- tenant A/B는 정확한 키 조회(exact lookup)로 서로 다른 물리 database를 사용한다.
- missing/unknown tenant는 fail-closed이며 기본 datasource로 우회하지 않는다.
- 요청 처리와 registry 종료의 ownership 경계를 문서화한다.
- JDBC의 동기 `transaction(database)`와 R2DBC의 명시적
  `TenantR2dbcResourceRegistry.databaseFor(tenant)` + `suspendTransaction`을
  같은 표에서 비교한다.

## 현재 근거

- JDBC 예제는 `TenantJdbcResourceRegistry`를 사용하고, `TenantFilter`의
  `X-Tenant-ID`를 `TenantTransaction`이 명시적인 Exposed `Database`로 전달한다.
- 현재 `DatabasePerTenantApplicationTest`는 isolated read/write, missing/unknown
  tenant, fallback 금지, rollback, `ThreadLocal` cleanup, registry close를 이미
  검증한다.
- JDBC module은 `implementation(libs.exposed.tenant.jdbc.snapshot)`으로
  published tenant registry를 소비한다. 이번 이슈에서 stable catalog 전체를
  2.2.0으로 올리지 않는다.
- 동일한 정책을 구현하는 R2DBC counterpart의 현재 module은
  `10-multi-tenant/04-connection-factory-per-tenant-spring-webflux`이며,
  기존 `R2dbcConnectionFactoryRegistry`와 Spring routing factory를 사용한다.

## 선택한 설계: 기존 JDBC module 확장

### 비교 모델

| 정책 | JDBC 예제 | R2DBC counterpart |
|---|---|---|
| 테넌트 전달 | servlet filter와 `ThreadLocal` cleanup | Reactor `Context`의 `TenantId` |
| 리소스 조회 | `TenantJdbcResourceRegistry.databaseFor(tenant)` | `TenantR2dbcResourceRegistry.databaseFor(tenant)` |
| transaction | `transaction(database = ...)` | `suspendTransaction(db = ...)` |
| 기본값 처리 | missing/unknown 모두 HTTP 오류, 기본 datasource 없음 | HTTP 경로는 missing/unknown 오류, 암묵적 global database 없음 |
| 소유권 | registry가 Hikari `DataSource`와 Exposed `Database`를 close | R2DBC 대응 예제가 입력 registry를 빌려 쓰는 방식과 함께 소유하는 방식의 close 정책을 구분 |
| 검증 DB | tenant별 H2 JDBC URL | tenant별 H2 R2DBC URL, PostgreSQL consumer 경로는 counterpart에서 검증 |

JDBC 예제의 public API와 요청 흐름은 유지한다. 비교 설명은 현재 JDBC
module의 `README.md`와 `README.ko.md`에 추가하고, R2DBC module의 대응 예제
README로 상호 링크한다. README에는 이 예제가 인증·인가를 구현하지 않는다는
점도 남긴다.

### 변경 대상

1. `10-multi-tenant/05-database-per-tenant-spring-web/README.md`와
   `README.ko.md`에 위 비교 표, R2DBC counterpart 링크, registry ownership과
   no-fallback 경계를 같은 순서로 추가한다.
2. 기존 `DatabasePerTenantApplicationTest`에 정확한 tenant mapping과
   `registry.databaseFor(unknown)`의 fail-closed 계약을 읽기 쉬운 테스트 이름으로
   보강한다. 새 단언문에는 기존 AssertJ가 아닌
   `bluetape4k-assertions`를 사용하고, 테스트의 DB fixture와 H2 URL은 변경하지
   않는다.
3. README의 실행/검증 명령은 현재 module task를 유지한다. 상대 R2DBC README에는
   해당 module의 실행 명령을 두고 두 README를 상호 링크한다. 새로운 실행
   스크립트나 공용 fixture module은 만들지 않는다.
4. 기존 architecture diagram과 sequence diagram은 resource flow와 tenant
   boundary를 이미 표현하므로 변경하지 않는다. 도식의 의미가 바뀌지 않는 한
   SVG/PNG 쌍을 재생성하지 않으며, 구현 PR에서 diagram diff가 생기면
   `bluetape-diagram` checklist를 별도 수행한다.

## 실패 모드와 복구

| 실패 모드 | 탐지 증거 | 대응 |
|---|---|---|
| missing tenant가 default datasource로 라우팅됨 | MVC integration test가 400이 아닌 성공을 관찰 | filter/transaction 경계를 고치고 no-fallback 테스트를 먼저 재실행 |
| unknown tenant가 다른 tenant의 database를 조회함 | A/B fixture의 row와 lookup 예외가 불일치 | exact registry lookup을 사용하고 unknown lookup 테스트를 유지 |
| 요청 종료 후 tenant `ThreadLocal`이 남음 | 병렬 요청 후 다음 요청의 tenant가 오염됨 | filter cleanup 회귀 테스트를 통과할 때까지 문서만 완료하지 않음 |
| registry close 중 새 lookup 또는 in-flight 작업이 섞임 | close 후 lookup 결과/close 예외 identity가 달라짐 | 애플리케이션 drain 경계와 provider registry close 순서를 문서화하고 기존 close test를 유지 |
| JDBC와 R2DBC 정책을 같은 API로 오해함 | README 표의 transaction/resource 타입이 모호함 | 두 module의 명시적 타입·transaction 호출·ownership을 나란히 기록 |

변경을 되돌릴 때는 README/테스트 → fixture dependency 변경 → 코드 순서로
원복한다. production repository나 중앙 catalog를 local project dependency로
우회하지 않는다.

## 호환성과 비목표

- production `TenantJdbcResourceRegistry`, JDBC request API, Spring Boot 설정
  키와 기존 URL은 변경하지 않는다.
- 새 published artifact, 새 Gradle module, Oracle 지원, 인증·인가 구현,
  benchmark 수치는 범위 밖이다.
- R2DBC adapter 자체의 lifecycle/ABI는 #1006의 책임이며, 이 이슈에서는
  counterpart consumer에서만 검증한다.
- 영문·한국어 README는 heading, 표 행, 명령, 링크의 의미를 서로 일치시킨다.

## 완료 기준과 검증 명령

- [ ] JDBC module의 targeted tests가 H2에서 통과하고 tenant A/B, missing/unknown,
      no-fallback, cleanup, close 계약을 증명한다.
- [ ] 두 README가 R2DBC counterpart와 ownership/transaction 경계를 같은 내용으로
      설명한다.
- [ ] R2DBC counterpart의 published 개발선 dependency와 consumer 테스트가
      별도 PR/CI에서 연결된다.
- [ ] 두 worktree에서 `git diff --check`와 한영 README parity 검사가 통과한다.
- [ ] 최종 PR은 `Fixes #285`와 counterpart PR을 상호 연결하고 exact-head CI
      증거를 보존한다.

계획 단계에서 실행 순서는 다음으로 고정한다.

```bash
./gradlew :05-database-per-tenant-spring-web:test --no-daemon --console=plain
git diff --check
```

R2DBC H2/PostgreSQL 및 published coordinate 검증은 counterpart issue #249의
계획과 CI에서 순차적으로 실행한다. 이 문서는 설계 승인 전 코드 변경을
허용하지 않는다.
