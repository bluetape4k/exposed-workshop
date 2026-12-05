# Issue #280 Exposed 1.6.1 JDBC/DAO 소비자 검증 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Exposed 1.6.1 JDBC/DAO published consumer와 workshop 전체 migration을
실행하고 Hasher/JSON parameter 계약을 회귀 테스트로 고정한다.

**Architecture:** catalog/BOM 변경 전에 독립 published fixture를 완성하고
통과시킨다. 이후 root catalog와 BOM을 전역 정렬하고 기존 crypt/json module을
확장한다. 사용자 승인에 따라 중앙 `.sha256`가 없는 artifact는 SHA-1 sidecar와
pinned PGP fingerprint 서명을 함께 검증한다. production API와 dependencies
repository는 수정하지 않는다.

**현재 실행 상태 (2026-12-05):** Task 1 fixture, graph, RED→GREEN 테스트와
승인된 SHA-1+PGP fallback provenance가 통과했다. H2의 미게시 `.module`은
POM/JAR provenance가 검증되는 경우 허용한다. standalone fixture CI job과
Python 3.11 실행 환경도 등록했으며, 다음 단계는 Task 2 전역 정렬이다.

## 변경 파일 지도

| 책임 | 경로 |
|---|---|
| catalog/BOM | gradle/libs.versions.toml, build.gradle.kts |
| crypt regression | 06-advanced/01-exposed-crypt/build.gradle.kts, src/test/**/Ex05_Hasher161Consumer.kt |
| JSON regression | 06-advanced/04-exposed-json/src/test/**/Ex03_JsonParameterBinding.kt |
| published fixture | consumer-fixtures/exposed-161-jdbc/settings.gradle.kts, build.gradle.kts, gradle/verification-metadata.xml, scripts/verify_upstream_provenance.py, src/test/kotlin/consumer/Exposed161JdbcConsumerTest.kt |
| fixture CI | .github/workflows/ci.yml (standalone published-coordinate fixture job and evidence upload) |
| docs/evidence | affected README.md, README.ko.md, root README*, CHANGELOG.md, docs/superpowers/evidence/, docs/superpowers/reviews/, docs/lessons/ |

## Task 1: baseline와 독립 published fixture 선행 gate

- [x] develop baseline을 고정한다. ./gradlew test --no-daemon
  --no-configuration-cache를 실행하고 XML executed/failure/error/skipped를
  기록한다.
- [x] root settings에 include하지 않는 최소 fixture(settings, build, positive H2
  DAO test)를 먼저 만든다. repository는
  https://repo.maven.apache.org/maven2 하나만 허용하고 mavenLocal(), project(...),
  includeBuild, substitution을 금지한다.
- [x] fixture에 exposed-core, exposed-crypt, exposed-dao, exposed-json,
  exposed-jdbc 1.6.1과 H2를 선언하고 upstream checksum/signature와 대조한
  version-controlled gradle/verification-metadata.xml을 작성한다. 최초 실행
  결과를 신뢰 원본으로 삼는 TOFU는 허용하지 않는다. H2 POM/JAR의 중앙
  `.sha256`가 404인 경우 `scripts/verify_upstream_provenance.py`가 SHA-1
  sidecar, PGP `.asc`, pinned signer fingerprint를 모두 확인하며 H2의
  미게시 `.module`은 명시적으로 허용한다.
- [x] repository root에서 다음 명령을 실행한다. 모두 expected exit 0이다.
  ./gradlew -p consumer-fixtures/exposed-161-jdbc dependencies --configuration testRuntimeClasspath --no-daemon --no-configuration-cache
  ./gradlew -p consumer-fixtures/exposed-161-jdbc dependencyInsight --dependency org.jetbrains.exposed --configuration testRuntimeClasspath --no-daemon --no-configuration-cache
  ./gradlew -p consumer-fixtures/exposed-161-jdbc compileTestKotlin test --no-daemon --no-configuration-cache
  python3 consumer-fixtures/exposed-161-jdbc/scripts/verify_upstream_provenance.py
- [x] graph에 1.6.1 좌표만 selected 되고 exposed-r2dbc, exposed-dao-r2dbc,
  exposed-migration-r2dbc, exposed-migration-jdbc, 그리고
  `io.r2dbc:r2dbc-spi`, `io.r2dbc:r2dbc-pool`, `io.r2dbc:r2dbc-h2`,
  `org.postgresql:r2dbc-postgresql`, `org.mariadb:r2dbc-mariadb`,
  `io.asyncer:r2dbc-mysql`, local workshop artifact가 없음을 assertion한다.
  POM/JAR/.module checksum은 strict verification으로 재검증한다. `.sha256`
  404만으로는 차단하지 않지만 SHA-1/PGP mismatch, fingerprint drift 또는
  expected SHA-256 drift면 Task 2로 진행하지 않고 BLOCKED evidence를 남긴다.
- [x] `.github/workflows/ci.yml`에 `consumer-fixture-jdbc` job을 추가한다.
  exact-head PR에서 setup-java/setup-gradle 후 위 dependencies,
  dependencyInsight, compileTestKotlin, test 명령을 실행하고 graph/checksum와
  test XML을 `consumer-fixture-${{ github.sha }}-${{ github.run_attempt }}-jdbc-{graph|compile|test|checksum}`
  이름으로 upload한다. stage 집합은 graph, compile, test, checksum으로 고정하고
  retry는 `${{ github.run_attempt }}`를 증가시키며 기존 artifact를 덮어쓰지 않는다.

## Task 2: 전역 version/BOM 정렬

- [ ] Task 1 PASS 후 gradle/libs.versions.toml의 exposed와 exposed-hashing을
  1.6.1로 변경한다.
- [ ] root build.gradle.kts의 api/implementation/testImplementation에
  org.jetbrains.exposed:exposed-bom:1.6.1 platform을 추가한다.
- [ ] 모든 Exposed configuration의 requested/selected graph에서 1.6.1 이외가
  없음을 fail-closed assertion으로 확인한다.

## Task 3: crypt와 JSON TDD

- [ ] Hasher nullable round-trip, Hashed 재할당, BCrypt cost metadata와 truth
  table을 검증한다. same algorithm/cost 차이는 matches=true, algorithm/pepper
  tag 불일치와 malformed format은 controlled false, cross-column policy
  불일치는 거부, old verifier 성공 후에만 DelegatingPasswordEncoder migration을
  수행한다. 실제 `Pbkdf2Hasher`는 test-only low iterations로 같은 secret이
  성공하고 secret 변경이 실패하는지 검증하며, low iterations는 production
  권장값 대체가 아니다.
- [ ] JSON 특수문자와 "' OR 1=1 --" payload를 prepared parameter로 조회하고
  raw stringLiteral을 금지한다. generated SQL에 payload literal이 없고 bind
  placeholder가 있는지 assertion한다.
- [ ] appender scan으로 plaintext, encoded hash, SQL credential 비노출을 고정한다.
- [ ] targeted RED → 최소 수정 → targeted GREEN 순서를 지킨다.

## Task 4: 전체 검증

- [ ] H2 targeted test → 영향 module compile/test → 전체 test와 detekt를 순차
  실행한다. full-suite timeout은 20분이다.
- [ ] Testcontainers backend는 --max-workers=1로 하나씩 실행하고 각 backend
  timeout은 20분, retry는 최대 1회로 제한한다. 첫 실패/retry-green/skip을
  별도 기록한다.
- [ ] test XML, dependency graph, verification metadata/checksum, log scan,
  git diff --check, locale parity와 deprecated import scan을 evidence에 보존한다.
  CI fixture job 결과와 local 결과의 exact-head/attempt/backend key를 대조한다.

## Task 5: 문서와 closeout

- [ ] affected README와 CHANGELOG에 1.6.1 좌표, Hasher truth table, parameter
  binding, fixture 실행법을 한영으로 반영한다. Hasher 문서에는 same-version
  runtime contract만 보장하고 1.6.0→1.6.1 encoded value 호환성을 검증하지
  않았다는 경계, old verifier `matches` 성공 후 새 hasher로 교체하는 명시적
  migration 예제, 자동 rehash를 제공하지 않는다는 점을 포함한다.
- [ ] review/lesson 문서에 rejected alternatives, known gaps와 benchmark N/A를
  기록한다.
- [ ] clean worktree와 exact HEAD를 확인하고 Lore commit 및 Fixes #280 PR을 준비한다.

## Rollback

검증 실패 시 catalog/BOM → fixture → module tests/docs 순서로 되돌린다.
local dependency substitution, mavenLocal, production API 변경은 사용하지 않는다.
