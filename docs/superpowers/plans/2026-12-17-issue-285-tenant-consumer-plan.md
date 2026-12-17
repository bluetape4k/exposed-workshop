# Issue #285 JDBC tenant registry 비교 예제 구현 계획

## 목표와 선행 조건

설계 명세는
[`2026-12-17-issue-285-tenant-consumer-design.md`](../specs/2026-12-17-issue-285-tenant-consumer-design.md)로
승인됐다. 이 계획은 기존
`10-multi-tenant/05-database-per-tenant-spring-web`을 확장하여 JDBC
tenant registry 정책을 executable consumer 예제와 R2DBC counterpart 링크로
고정한다. production `TenantJdbcResourceRegistry`와 중앙 catalog는 변경하지
않는다.

작업 worktree와 branch:

- worktree: `/Users/debop/work/bluetape4k/exposed-workshop/.worktrees/feat/issue-285-tenant-example`
- branch: `feat/issue-285-tenant-example`
- base: `origin/develop` (`fbb37fd9d24c16ff41d34c33b8b915571c5ffd7f`)
- issue: [`exposed-workshop#285`](https://github.com/bluetape4k/exposed-workshop/issues/285)

## Task 0 — 기준선과 범위 잠금

1. 현재 branch가 `origin/develop`과 동일하고, 설계·리뷰 문서 외의 dirty file이
   없는지 확인한다.
2. 기존 H2 통합 테스트를 실행해 RED와 기준선 실패를 구분한다.

```bash
./gradlew :05-database-per-tenant-spring-web:test --no-daemon --console=plain
```

예상 결과: 기준선 테스트가 통과한다. Docker/Testcontainers는 이 module 범위가
아니며 H2 경로만 사용한다.

## Task 1 — RED: 문서 정책과 exact lookup 회귀 계약 추가

### 변경 파일

- `10-multi-tenant/05-database-per-tenant-spring-web/src/test/kotlin/exposed/multitenant/database/DatabasePerTenantApplicationTest.kt`
- `10-multi-tenant/05-database-per-tenant-spring-web/src/test/kotlin/exposed/multitenant/database/TenantPolicyDocumentationTest.kt`

### 구현 순서

1. 기존 AssertJ 신규 assertion을 만들지 않고
   `io.bluetape4k.assertions`의 `shouldBeEqualTo`, `shouldBeNull`,
   `shouldContain` 계열을 사용하도록 테스트 imports와 새 단언문을 정리한다.
2. `DatabasePerTenantApplicationTest`에 다음 exact lookup 계약을 추가한다.
   - `registry.databaseFor(TenantId.ACME)`와 `GLOBEX`가 서로 다른 database를
     반환한다.
   - `registry.databaseFor(TenantId.fromHeaderOrNull("initech") ?: ...)`는
     `UnknownTenantJdbcResourceException`으로 실패한다.
   - registry close 이후 lookup은 고정 closed 오류로 실패한다.
3. `TenantPolicyDocumentationTest`를 추가해 같은 module의 `README.md`와
   `README.ko.md`가 다음을 모두 포함하는지 검사한다.
   - R2DBC counterpart issue/module 링크
   - tenant A/B exact routing, missing/unknown fail-closed, no default datasource
   - `TenantJdbcResourceRegistry` ownership과 explicit `transaction(database)`
   - 실행·테스트 명령
   - 영문·한국어 heading 및 정책 표의 parity
4. README를 아직 수정하지 않은 상태에서 targeted test를 실행해 문서 계약이
   실패하는 RED 증거를 저장한다. 기존 runtime 테스트가 실패하면 첫 실패 로그와
   문서 계약 실패를 분리한다.

```bash
./gradlew :05-database-per-tenant-spring-web:test --tests '*TenantPolicyDocumentationTest' --no-daemon --console=plain
./gradlew :05-database-per-tenant-spring-web:test --tests '*DatabasePerTenantApplicationTest' --no-daemon --console=plain
```

RED 완료 조건: 문서 계약 test가 예상한 누락으로 non-zero가 되고, 기존
`DatabasePerTenantApplicationTest`의 실패가 있다면 원인이 새 assertion 또는
환경이 아니라는 것이 로그로 분리된다.

## Task 2 — GREEN: JDBC 테스트와 문서 구현

1. `DatabasePerTenantApplicationTest`의 새 assertion이 `bluetape4k-assertions`
   의미론에 맞게 통과하도록 수정한다. production registry API를 보정하거나
   default database를 추가하지 않는다.
2. `README.md`와 `README.ko.md`에 다음 표를 같은 순서로 추가한다.
   - 테넌트 전달: servlet filter + `ThreadLocal` cleanup
   - 리소스 조회: `TenantJdbcResourceRegistry.databaseFor`
   - transaction: `transaction(database = ...)`
   - missing/unknown fail-closed와 기본 datasource 없음
   - R2DBC 대응 예제의 `TenantR2dbcResourceRegistry.databaseFor`와
     `suspendTransaction`
   - borrowed/owned lifecycle 차이와 인증·인가 비범위
3. 두 README에 상호 counterpart 링크와 현재 module의 실행/검증 명령을 둔다.
   기존 diagram SVG/PNG는 의미가 바뀌지 않으므로 수정하지 않는다.
4. 문서 계약 test와 application test를 순차적으로 GREEN으로 전환한다.

```bash
./gradlew :05-database-per-tenant-spring-web:test --tests '*TenantPolicyDocumentationTest' --no-daemon --console=plain
./gradlew :05-database-per-tenant-spring-web:test --tests '*DatabasePerTenantApplicationTest' --no-daemon --console=plain
```

## Task 3 — 정적 검증과 소비자 문서 품질

1. README의 영문·한국어 heading, 표 행, URL, 명령 parity를 검사한다.
2. `git diff --check`와 한국어 용어 감사 findings 0건을 확인한다.
3. 변경 파일에 AssertJ 신규 사용이 없는지, `assertThat(a == b)` 형태가 새로
   생기지 않았는지 검색한다.

```bash
git diff --check
node /Users/debop/.codex/skills/bluetape-writer/scripts/audit-korean-terms.mjs --json \
  10-multi-tenant/05-database-per-tenant-spring-web/README.md \
  10-multi-tenant/05-database-per-tenant-spring-web/README.ko.md
rg -n 'org.assertj|assertThat\([^\n]*==' \
  10-multi-tenant/05-database-per-tenant-spring-web/src/test || true
```

## Task 4 — 최종 검증 증거

- H2 targeted tests를 `--no-daemon --console=plain`으로 재실행한다.
- 전체 workshop test는 counterpart와 병렬 실행하지 않고, 각 저장소의 RED/GREEN
  결과를 먼저 고정한 뒤 별도 순서로 실행한다.
- CI에서 exact head의 module test, README parity, diff check 증거를 확인한다.
- PR 본문은 한국어로 작성하고 `Fixes #285`, counterpart issue/PR 링크,
  테스트 명령과 결과를 포함한다.

## 실패 모드와 복구

| 실패 | 판정 | 복구 |
|---|---|---|
| 문서 계약만 실패 | RED 정상 | README.md/README.ko.md parity를 먼저 수정 |
| 기존 MVC 테스트 실패 | 회귀 또는 환경 | 첫 실패 로그를 원인별로 분리하고 production API를 임의 변경하지 않음 |
| Bluetape assertion import 미해석 | dependency scope 문제 | 기존 `bluetape4k-junit5`/assertions 경계를 확인하고 새 dependency를 추가하지 않음 |
| counterpart 링크/명령 불일치 | 문서 계약 실패 | R2DBC issue #249의 실제 path/task를 live 상태로 재확인 |
| diagram diff 발생 | 범위 확대 | diagram 의미 변경 여부를 확인하고 필요할 때만 diagram checklist를 실행 |

rollback은 테스트 계약 → README → 기타 예제 변경 순서로 원복한다. production
repository와 중앙 dependencies repository는 이 branch에서 수정하지 않는다.

## 완료 조건

- [ ] Task 1 RED 로그가 보존되고 Task 2에서 같은 테스트가 GREEN이다.
- [ ] tenant A/B, missing/unknown, no-fallback, ThreadLocal cleanup, close 계약이
      기존 JDBC 통합 테스트에서 통과한다.
- [ ] 두 README가 counterpart와 상호 링크되고 정책·명령 parity를 갖는다.
- [ ] diff check, 한국어 용어 감사, assertion 규칙 검사가 통과한다.
- [ ] PR이 `Fixes #285`와 exact-head CI evidence를 연결한다.
