# Issue #283 JDBC consumer와 R2DBC DAO 경계 설계

## 목표

`exposed-workshop`의 JDBC DAO 예제를 사용해 JDBC와 R2DBC DAO의 선택 기준을 설명하고, published-coordinate JDBC 소비자 graph에서 Bluetape4k R2DBC DAO artifact가 선택되지 않는다는 조건을 검증한다. R2DBC production API 구현은 `bluetape4k-exposed`의 #1004에서 완료했으며, 이 이슈에서는 해당 구현이나 공개 API를 변경하지 않는다.

## 현재 근거

- [`exposed-workshop#283`](https://github.com/bluetape4k/exposed-workshop/issues/283)은 `2.2.0` 마일스톤에서 열려 있고, #1003 Epic과 `bluetape4k-exposed#1004`에 연결되어 있다.
- `03-exposed-basic/exposed-dao-example`은 JetBrains Exposed `IntEntity`를 JDBC 트랜잭션에서 조회·변경한다. `ExposedDaoExample`에는 조건 조회, `findById`, update 후 값 확인 테스트가 있다.
- 기준선에서 `./gradlew :exposed-dao-example:test -PuseFastDB=true --no-daemon`은 H2 테스트 10개를 통과했다.
- `consumer-fixtures/exposed-161-jdbc`는 standalone Gradle build이며, JetBrains Exposed 1.6.1 좌표와 R2DBC 금지 좌표를 검사한다. `.github/workflows/ci.yml`의 `consumer-fixture-jdbc` job은 graph, compile, test, checksum 증거를 별도 artifact로 보존하고 dependency verification을 strict로 실행한다.
- 기준선에서 fixture의 `assertPublishedGraph`, `compileTestKotlin`, `test`가 통과했다. 현재 graph에는 JetBrains R2DBC 금지 좌표 검사는 있으나 `io.github.bluetape4k.exposed:bluetape4k-exposed-r2dbc-dao` 금지 항목은 없다.
- GNO의 `bluetape4k-github`에서 확인한 과거 [#956](https://github.com/bluetape4k/bluetape4k-exposed/issues/956)와 [#964](https://github.com/bluetape4k/bluetape4k-exposed/issues/964)는 R2DBC DAO 작업에 게시 좌표 consumer fixture와 workshop 소비자 예제를 별도 저장소 이슈로 두었다. [`clinic-appointment#496`](https://github.com/bluetape4k/clinic-appointment/pull/496)의 checksum·PGP 증거 패턴만 참고하며, 해당 저장소의 BOM 전환 범위는 가져오지 않는다. `bluetape4k-docs` 검색에서는 이 경계에 직접 적용할 설계 문서를 찾지 못했다.
- workshop catalog는 `bluetape4k-dependencies = 2.1.0`을 사용한다. 전역 catalog를 2.2.0 개발 버전으로 올리지 않고, `2.2.0-SNAPSHOT` 소비 검증은 standalone fixture에 격리한다.
- Central Snapshots에서 `bluetape4k-exposed-bom`과 `bluetape4k-exposed-dao`의 `2.2.0-SNAPSHOT` metadata를 확인했다. 2026-12-11 조회 시 두 artifact의 unique value는 `2.2.0-20261210.082858-14`였다. base BOM·core·coroutines·idgenerators는 `2.2.0-20261210.074008-20`, exposed-core는 `2.2.0-20261210.082858-14`를 가리켰다. BOM·JAR·POM의 `.sha256`와 `.asc` endpoint 응답은 확인했지만, artifact bytes·sidecar digest·서명 지문을 대조하지는 않았다. 구현 때 fixture의 provenance manifest에 실제로 선택된 모든 Bluetape 좌표와 확인 결과를 고정한다.
- 현재 production source에는 `ExposedJdbcRepository`라는 symbol이 없다. `exposed/jdbc`의 `JdbcRepository<ID, E>`는 `ResultRow`를 record/DTO로 변환하며, `exposed-workshop`의 기존 `IntEntity` 예제와는 다른 계약이다. 이 이슈에서는 정확한 기존 JetBrains DAO 이름을 사용하고 서로 같은 API라고 설명하지 않는다.

## 대안과 결정

| 대안 | 판단 |
|---|---|
| 기존 JDBC workshop 예제와 `exposed-161-jdbc` fixture를 함께 확장 | **선택.** 현재 JDBC 조회·변경 예제를 설명하고, 이미 CI에 연결된 fixture에서 published graph를 검증한다. 별도 CI job과 중복 fixture 설정을 만들지 않는다. |
| #283 전용 published fixture와 CI job 신설 | 기각. 기존 JDBC fixture가 같은 Exposed 1.6.1 consumer 경로와 증거 단계를 이미 제공한다. 별도 build를 추가하면 repository와 verification 설정이 중복된다. |
| 기존 README만 수정 | 기각. issue 완료 기준인 clean published-coordinate compile/test와 R2DBC DAO negative assertion을 증명하지 못한다. |

## 선택한 설계

### JDBC 예제와 문서

1. 기존 `ExposedDaoExample`의 조건 조회와 `User.findById` 후 update 검증을 JDBC DAO 예제로 명시한다. `ExposedDaoSuspendedExample`도 `JdbcTransaction`을 받으므로 `newSuspendedTransaction` 사용이 JDBC DAO 경로임을 분명히 한다.
2. `README.md`와 `README.ko.md`에 같은 backend 선택 표를 추가한다. JDBC 열은 `DataSource`/JDBC `Database`, `transaction { }`, `IntEntity`/`IntEntityClass` 및 기존 `newSuspendedTransaction` 예제를 설명한다. R2DBC 열은 caller-owned `ConnectionFactory`/`R2dbcDatabase`, `suspendTransaction`/`withTransaction`, 별도 `bluetape4k-exposed-r2dbc-dao` artifact, `ExperimentalR2dbcDaoApi` opt-in을 설명한다.
3. 문서에서 `bluetape4k-exposed#1004`와 production `exposed/r2dbc-dao/README.md` 설명을 연결한다. R2DBC API를 이 workshop에 복사하거나 JDBC module에 추가하지 않는다.
4. 기존 ERD와 domain diagram을 유지한다. 이번 변경에는 새 type relationship, runtime flow, persistence contract가 없으므로 backend 선택은 bilingual README의 짧은 표로 설명한다. raw Mermaid를 README에 넣지 않는다.

### Published consumer fixture

1. `consumer-fixtures/exposed-161-jdbc`를 확장한다. root `settings.gradle.kts`에는 include하지 않고 `mavenLocal()`, `project(...)`, `includeBuild`, dependency substitution을 사용하지 않는다. graph assertion은 `moduleVersion`으로 좌표를 추리기 전에 component identifier를 검사한다. root project component만 허용하고 다른 `ProjectComponentIdentifier`가 있으면 실패한다. 기존처럼 project component를 `moduleVersion == null`로 필터링해 버리지 않으며 이 차단 조건을 회귀 검사한다.
2. fixture dependency repository에 Central Snapshots를 추가한다. Gradle `exclusiveContent` filter를 `io.github.bluetape4k`와 `io.github.bluetape4k.exposed` 두 group에만 적용한다. JetBrains Exposed와 그 외 좌표는 기존 Maven Central에서만 해결한다.
3. `bluetape4k-exposed-bom:2.2.0-SNAPSHOT`과 `bluetape4k-exposed-dao:2.2.0-SNAPSHOT`를 fixture에 추가한다. positive graph는 두 정확한 좌표와 JetBrains Exposed 1.6.1을 요구하고 선택된 버전을 성공 receipt에 남긴다. fixture 테스트는 published `bluetape4k-exposed-dao`의 `Entity.idValue`를 컴파일해 해당 artifact가 graph-only 의존성이 되지 않게 한다.
4. fixture의 provenance manifest에 실제로 선택된 모든 `io.github.bluetape4k` 및 `io.github.bluetape4k.exposed` 개발 버전 좌표를 기록한다. 각 좌표의 예상 `maven-metadata.xml` unique 값, 사용하는 POM/module/JAR의 SHA-256, `.asc` 서명 지문을 함께 고정한다. provenance 스크립트는 현재 metadata가 manifest와 다르면 의존성을 해석하기 전에 중단하고, Central sidecar digest와 서명을 pinned fingerprint로 검사한다. CI strict verification은 동일 artifact bytes가 체크인된 SHA-256과 일치하는지 별도로 확인한다.
5. `assertPublishedGraph`의 forbidden set에 `io.github.bluetape4k.exposed:bluetape4k-exposed-r2dbc-dao`를 추가하고, 기존 JetBrains R2DBC artifact 및 R2DBC driver 금지 항목을 유지한다. graph에 나타난 Bluetape 개발 버전 좌표 집합이 provenance manifest 좌표 집합과 일치하지 않으면 실패한다.
6. 기존 `consumer-fixture-jdbc` CI job을 재사용한다. `github.run_attempt`별 단계 상태 manifest를 provenance 단계 전에 `not_run`으로 초기화하고 각 단계의 실제 outcome으로 갱신한다. `if: always()` 최종 단계가 GitHub step outcome과 JUnit XML의 테스트·실패·skip 수를 manifest로 기록하고 artifact로 업로드한다. 선행 단계 실패로 XML이 없으면 테스트 수를 0으로 쓰지 않고 `not_run`으로 남긴다. graph/compile/test/provenance 로그 업로드는 `if-no-files-found: warn`으로 설정해 누락 결과가 원래 Gradle 실패를 가리지 않게 한다. manifest 생성기는 success/failure/skipped/not_run과 XML 누락을 구분하는 self-test를 제공한다.

## 범위 제외

- `bluetape4k-exposed` production source/API와 중앙 catalog/BOM, R2DBC workshop은 수정하지 않는다.
- workshop 전체 catalog를 `2.2.0-SNAPSHOT`으로 올리지 않는다.
- 새 Gradle module이나 별도 CI job을 만들지 않는다.
- `ExposedJdbcRepository`라는 존재하지 않는 API를 문서나 코드에 만들지 않는다. `JdbcRepository` DTO 계약을 Exposed DAO Entity 계약과 동일하다고 설명하지 않는다.
- Testcontainers 기반 DB 검증, benchmark, 성능 주장은 이 issue 범위가 아니다. H2 fixture와 기존 JDBC DAO baseline을 사용한다.

## 실패 모드와 대응

| 실패 모드 | 탐지 증거 | 대응 |
|---|---|---|
| Central Snapshots metadata가 provenance manifest보다 새로움 | unique value가 manifest와 일치하지 않음 | provenance preflight가 graph/compile/test 전에 중단하고 좌표·metadata 변경을 보고한다. 최신 artifact의 hash·서명을 재검증한 뒤 manifest와 Gradle verification metadata를 함께 갱신한다. |
| R2DBC DAO나 R2DBC driver가 JDBC graph에 유입됨 | `assertPublishedGraph`의 forbidden 좌표 또는 `dependencyInsight` | positive consumer 경로를 추적하고 불필요한 dependency edge를 제거한다. 금지 목록을 줄이지 않는다. |
| 개발 버전 artifact의 digest 또는 서명이 예상값과 다름 | provenance script 또는 Gradle strict verification 실패 | 해당 artifact를 검증 불가로 처리하고 provenance를 다시 확인한다. checksum 검증을 끄거나 TOFU 값으로 덮어쓰지 않는다. |
| Exposed version alignment가 깨짐 | required coordinate assertion에서 JetBrains Exposed selected version이 1.6.1이 아님 | 두 BOM과 fixture constraints를 점검한 뒤 graph assertion을 다시 실행한다. |
| graph/compile/test 단계가 실행되지 않거나 테스트가 skip됨 | 단계 상태 manifest, JUnit XML, CI `run_attempt` artifact | 단계 결과를 `success`/`failure`/`skipped`/`not_run`으로 구분한다. 재실행은 별도 `run_attempt`로 보존하고 retry-green을 최초 실패를 지우는 근거로 쓰지 않는다. 테스트가 실행되어야 하는 단계에서 XML이 없으면 pass나 skip으로 집계하지 않는다. |

## 호환성, 복구, 운영 경계

- 변경은 workshop example, standalone test fixture, dependency verification evidence에 한정한다. production ABI/behavior, root catalog, stable release coordinate는 바뀌지 않는다.
- fixture는 published coordinates만 사용한다. `exclusiveContent`로 Central Snapshots를 Bluetape group에만 허용하고 다른 upstream 의존성의 저장소 경로는 기존 Maven Central로 유지한다.
- `2.2.0-SNAPSHOT` 좌표가 가리키는 artifact는 저장소 metadata에 따라 바뀔 수 있다. provenance manifest의 예상 unique 값과 strict SHA-256 목록으로 검증한 bytes를 고정한다. Central Snapshots metadata가 바뀌면 CI는 소비 테스트 전에 멈춘다. 갱신은 실제 `.sha256`/`.asc`와 pinned signer fingerprint를 확인하고 Gradle strict verification metadata를 검토한 뒤 수행한다.
- rollback은 README와 fixture 변경을 함께 되돌린다. production repository, central catalog, 다른 workshop은 수정하지 않는다.

## 완료 기준

- 영문·한국어 README가 JDBC Entity query/update와 R2DBC DAO 선택·artifact 경계를 같은 의미로 설명하고, `newSuspendedTransaction` 예제가 JDBC임을 명시한다.
- published fixture가 JetBrains Exposed 1.6.1과 `io.github.bluetape4k.exposed:bluetape4k-exposed-dao:2.2.0-SNAPSHOT`을 요구하고, `Entity.idValue` 사용을 compile/test한다.
- fixture graph가 `bluetape4k-exposed-r2dbc-dao`, JetBrains R2DBC DAO 및 R2DBC driver를 포함하지 않고, root project 외의 `ProjectComponentIdentifier`나 다른 Bluetape dependency source를 사용하지 않음을 assert한다. project component guard를 회귀 검사한다.
- provenance manifest가 graph의 모든 Bluetape 개발 버전 좌표와 일치하고 unique metadata, sidecar SHA-256, pinned PGP signer를 검증한다. Gradle strict dependency verification도 통과한다.
- 기존 `consumer-fixture-jdbc` CI가 `run_attempt`별 graph/compile/test/provenance 단계 상태 manifest와 별도 artifact를 보존한다. 실패, 재실행 통과, 테스트 내 skip, 선행 단계로 인한 not-run을 구분하며, 상태 생성기 self-test가 네 상태와 XML 누락을 검증한다.
- `git diff --check`, bilingual README 링크·명령 parity 검사를 통과한다.

## Step 2-R 설계 검토 결과

| 관점 | 최초 지적 | 설계 반영 | 최종 판정 |
|---|---|---|---|
| 성능 | 운영 코드·쿼리 경로·부하 변경 없음 | 벤치마크를 추가하지 않는 범위를 유지 | PASS (N/A) |
| 안정성 | 가변 개발 버전의 drift, 실패·재실행·skip 증거 구분 부족 | expected unique metadata와 strict SHA/서명 manifest, 단계 상태 manifest 및 누락 로그 경고를 명시 | PASS |
| 보안 | Bluetape PGP 출처와 Central Snapshots repository fallback 범위가 불명확 | 모든 선택 좌표의 provenance를 고정하고 `exclusiveContent` 및 project component guard를 명시 | PASS |
| 운영 | 신규 artifact의 재현 가능한 서명 receipt가 없음 | provenance log와 단계 상태를 `run_attempt`별 artifact로 보존 | PASS |
| 개발/API | positive Bluetape 좌표 누락 가능성, JDBC suspending 예제 오분류 가능성 | 정확한 DAO 좌표와 `Entity.idValue` 사용, `JdbcTransaction` 근거, backend 선택 표를 명시 | PASS |
| 사용자/caller | 코루틴 사용만으로 JDBC와 R2DBC를 구별하기 어려움 | `DataSource`와 JDBC 예제를 `ConnectionFactory`·R2DBC artifact·실험 API opt-in과 대비 | PASS |

통합 결과: 여섯 관점의 수정 사항을 반영하고 재검토했다. 미해결 P0/P1/P2/P3는 없으며 Step 2-R은 PASS다.

## 검증 명령

```bash
./gradlew :exposed-dao-example:test -PuseFastDB=true --no-daemon
python3 consumer-fixtures/exposed-161-jdbc/scripts/verify_upstream_provenance.py
python3 consumer-fixtures/exposed-161-jdbc/scripts/consumer_fixture_status.py --self-test
./gradlew -p consumer-fixtures/exposed-161-jdbc dependencies --configuration testRuntimeClasspath --refresh-dependencies --dependency-verification=strict --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc dependencyInsight --dependency bluetape4k-exposed-r2dbc-dao --configuration testRuntimeClasspath --refresh-dependencies --dependency-verification=strict --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc assertPublishedGraph --refresh-dependencies --dependency-verification=strict --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc compileTestKotlin --refresh-dependencies --dependency-verification=strict --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc cleanTest test --refresh-dependencies --dependency-verification=strict --no-daemon --no-configuration-cache
git diff --check
```

Production code and public API are not changed; ABI checks, Testcontainers, and benchmarks are not applicable to this issue.
