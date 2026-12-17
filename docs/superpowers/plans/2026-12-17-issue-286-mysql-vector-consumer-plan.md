# 이슈 #286 구현 계획: JDBC MySQL Vector consumer fixture

## 선행 조건

- 설계 명세: `docs/superpowers/specs/2026-12-17-issue-286-mysql-vector-consumer-design.md`
- 사용자 승인: “계획대로 #286/#250부터 진행해”
- production API: `io.github.bluetape4k.exposed:bluetape4k-exposed-mysql8:2.2.0-SNAPSHOT`
- 기준: Exposed 1.6.1, Kotlin/JDK 25, MySQL `mysql:9.0`

## 작업 순서

### 1. fixture 골격과 published graph

- 생성: `consumer-fixtures/exposed-161-jdbc-vector/settings.gradle.kts`,
  `build.gradle.kts`.
- `exposed-bom:1.6.1`, `bluetape4k-exposed-bom:2.2.0-SNAPSHOT`,
  `bluetape4k-exposed-mysql8`, Exposed core/jdbc, MySQL Connector/J,
  Testcontainers MySQL, assertions를 명시한다.
- 기존 standalone fixture의 strict repository/provenance helper를 재사용하되
  required coordinate와 forbidden R2DBC/JDBC-DAO 목록을 vector graph에 맞춘다.
- 예상 검증: 아직 source가 없으므로 graph/compile은 의도적으로 incomplete
  상태이며, build script 문법과 repository contract self-test부터 확인한다.

### 2. RED 테스트 작성

- 생성: `src/test/kotlin/consumer/Exposed161JdbcVectorConsumerTest.kt`.
- public `mysqlVector`, `MysqlVectorSupport`, distance helper를 import하고
  guard/lazy registration, round-trip, nullable/update, dimension mismatch,
  DDL/distance SQL을 명명된 테스트로 작성한다.
- integration은 `MYSQL_VECTOR_RUN=true` 조건으로 묶고 typed
  `MySQLContainer`의 lifecycle을 테스트가 소유한다.
- `bluetape4k-assertions`의 intent-specific matcher와 `assertFailsWith`를
  사용한다. JUnit/kotlin.test equality assertion은 새 코드에 사용하지 않는다.
- 검증: fixture module이 아직 build/dependency graph에 반영되지 않은
  상태에서 compile/test를 실행하여 package/fixture 부재의 RED 로그를
  보존한다. 오류를 숨기기 위한 skip/Boolean fallback을 추가하지 않는다.

### 3. GREEN 구현과 capability report

- `build.gradle.kts`에 test task 순차 옵션과 capability report 출력 경로를
  추가한다.
- Testcontainers image/version을 `build/reports/mysql-vector/capability.txt`
  에 기록하되 사용자명·비밀번호·URL은 제거한다.
- round-trip은 `SchemaUtils.create/drop`의 소유 경계를 명확히 하고,
  dimension mismatch는 실제 JDBC 실행 전에 기대 예외를 확인한다.
- HeatWave 실제 거리 결과는 env capability가 모두 있을 때만 실행하고,
  Community 테스트에서는 SQL generation만 확인한다.

### 4. README와 fixture 운영 문서

- 생성: `README.md`, `README.ko.md`.
- business context, API 사용 예, 실행 명령, default/opt-in matrix,
  MySQL-only 및 Oracle/pgvector 제외, provenance/graph 명령을 EN/KO로
  동등하게 작성한다.
- diagram은 추가하지 않는다. 기존 fixture와 public API가 작은 예제이고
  새로운 구조 관계를 시각화할 이득이 없으므로 diagram checklist는 N/A로
  기록한다.

### 5. 검증과 증적

- 순서: repository self-test → graph online/provenance → compile → 기본
  guard test → `MYSQL_VECTOR_RUN=true` integration(순차) → `git diff --check`.
- `--refresh-dependencies --dependency-verification=strict --no-daemon
  --no-configuration-cache`를 사용한다.
- 실패 시 네트워크/ Docker/credential 문제와 코드 실패를 분리하고,
  retry-green을 최초 실패의 대체 증거로 취급하지 않는다.
- receipt에 plan/red/green/docs/review 증거를 기록한 뒤 pre-PR exact-head
  검사를 수행한다.

## 파일별 결과

| 파일 | 결과 |
| --- | --- |
| `settings.gradle.kts` | standalone published repository 설정 |
| `build.gradle.kts` | 의존성, graph/provenance guard, 순차 테스트 |
| `src/test/.../Exposed161JdbcVectorConsumerTest.kt` | consumer 계약과 lifecycle |
| `README.md`, `README.ko.md` | EN/KO 실행·범위 문서 |
| `scripts/*`, `gradle/verification-metadata.xml` | strict graph/provenance 증적 |

## 완료 조건

모든 작업은 이 문서의 순서와 예상 결과를 따르며, compile/test와 graph가
실제로 통과하고 README가 source/test와 일치한 뒤에만 GREEN으로 표시한다.
