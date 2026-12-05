# Issue #280 Exposed 1.6.1 JDBC/DAO 소비자 검증 설계

## 목표

exposed-workshop#280은 JetBrains Exposed 1.6.1을 JDBC/DAO 소비자 경로에서
검증한다. 공용 catalog를 갱신하는 전역 변경이므로 모든 workshop module의
compile/test/detekt를 완료 조건으로 포함하고, 실제 Maven Central 좌표 경계는
root settings에 포함하지 않는 standalone fixture에서 별도로 증명한다.
bluetape4k-exposed production API와 중앙 dependencies repository는 변경하지 않는다.

## 현재 근거

- gradle/libs.versions.toml의 exposed와 exposed-hashing은 1.6.0이다.
- 06-advanced/01-exposed-crypt는 BCryptHasher, nullable column, Hashed.matches와
  이미 저장된 Hashed 재할당 예제를 갖고 있다.
- 06-advanced/04-exposed-json은 JSON DSL 예제는 있으나 특수문자와 injection
  payload를 prepared parameter로 검증하지 않는다.
- develop baseline은 전체 테스트 4,226건 실행, failure 0, error 0, skipped
  331건이었다. 이 값은 변경 전 기준이며 변경 후 동일한 XML 집계를 보존한다.

## 대안과 결정

| 대안 | 결정 |
|---|---|
| 새 crypt/json module | 기존 학습 경로와 중복되어 기각 |
| 기존 module만 확장 | 전역 catalog 영향과 published 경계를 증명하지 못해 불충분 |
| 기존 module 확장 + 전역 migration + standalone fixture | **선택** |

## 선택한 설계

1. gradle/libs.versions.toml의 exposed와 exposed-hashing을 1.6.1로 맞춘다.
   root convention의 api, implementation, testImplementation에
   org.jetbrains.exposed:exposed-bom:1.6.1 platform을 추가하여 모든
   org.jetbrains.exposed:*의 selected version이 1.6.1인지 fail-closed로
   검증한다. module별 inline version은 만들지 않는다.
2. 기존 crypt/json module에 실행 가능한 regression test와 한영 README를 추가한다.
   - nullable Hashed 값은 null을 그대로 왕복한다.
   - 읽은 Hashed를 재할당해도 encoded value를 다시 해시하지 않는다.
   - BCrypt strength가 달라져도 encoded value의 cost metadata로 검증되는
     동작을 확인하며, strength 불일치를 항상 실패한다고 주장하지 않는다.
   - algorithm, pepper, encoded-format 변경은 hasher 구현의 provenance 정책에
     따라 별도 truth table로 기록한다. cross-column Hashed 대입은 자동 변환이나
     rehash를 수행하지 않으며, 애플리케이션이 source/target policy를 확인한
     경우에만 허용한다.
   - JSON의 apostrophe, quote, backslash, newline 및 "' OR 1=1 --" payload가
     prepared parameter로 조회되고 raw stringLiteral fragment가 사용되지 않는다.
     generated SQL에는 payload가 literal로 포함되지 않고 bind placeholder가
     존재한다는 assertion을 둔다.
   - plaintext, encoded hash, SQL credential은 로그와 문서에 기록하지 않으며
     test appender scan으로 이를 확인한다.
3. consumer-fixtures/exposed-161-jdbc를 독립 Gradle build로 추가한다.
   root settings.gradle.kts에 include하지 않으며 Maven Central
   https://repo.maven.apache.org/maven2만 사용한다. fixture는
   mavenLocal(), project(...), includeBuild와 dependency substitution을
   금지한다. 검증 좌표는 다음과 같다.
   - org.jetbrains.exposed:exposed-core:1.6.1
   - org.jetbrains.exposed:exposed-crypt:1.6.1
   - org.jetbrains.exposed:exposed-dao:1.6.1
   - org.jetbrains.exposed:exposed-json:1.6.1
   - org.jetbrains.exposed:exposed-jdbc:1.6.1
   fixture graph는 위 좌표가 selected 되었는지와 다음 금지 좌표가 없는지를
   좌표 기준으로 검사한다: exposed-r2dbc, exposed-dao-r2dbc,
   exposed-migration-r2dbc, exposed-migration-jdbc, 그리고 다음 R2DBC 좌표:
   `io.r2dbc:r2dbc-spi`, `io.r2dbc:r2dbc-pool`, `io.r2dbc:r2dbc-h2`,
   `org.postgresql:r2dbc-postgresql`, `org.mariadb:r2dbc-mariadb`,
   `io.asyncer:r2dbc-mysql`, local workshop artifact.
   H2 smoke test는 DAO Entity, parameter binding, Hasher round-trip을 실제
   published artifact만으로 실행한다.
4. Hasher 검증은 다음 truth table을 실행 가능한 테스트 데이터로 고정한다.
   Hashed는 encoded value만 보존하고 provenance를 자동으로 복구하지 않으므로
   source/target column policy를 consumer가 먼저 확인한다.

   | 입력/정책 | 기대 결과 | 조치 |
   |---|---|---|
   | 같은 BCrypt algorithm, cost만 다름 | 원래 plaintext의 matches는 true; encoded cost가 검증에 사용됨 | 필요 시 application policy로 rehash를 판정하고 자동 변환하지 않음 |
   | algorithm 또는 pepper tag 불일치 | false 또는 지원하지 않는 tag를 controlled false로 매핑 | old verifier 성공 후 새 hasher로 교체하는 migration만 허용 |
   | malformed/unknown encoded format | false; 예외를 secret과 함께 로그하지 않음 | fail-closed, 원문을 저장하거나 출력하지 않음 |
   | cross-column policy 불일치 | 대입 거부 | provenance/policy ID를 확인하기 전 Hashed를 대입하지 않음 |
   | DelegatingPasswordEncoder migration | old verifier matches 성공 시에만 새 hash를 기록 | 한 transaction에서 replace하고 old 값은 다시 출력하지 않음 |

   위 표의 algorithm/pepper 행은 deterministic tagged Hasher test double로
   policy/provenance를 검증하고, 실제 `Pbkdf2Hasher`도 test-only low
   iterations로 같은 secret 성공과 secret 변경 실패를 검증한다. low
   iterations는 테스트 비용을 낮추기 위한 값이며 production 권장값을
   대체하지 않는다. BCrypt 행은 실제 BCryptHasher로 검증한다. Hasher
   자체에 rehash API를 추가하거나 Tink MAC을 변환하지 않는다.

5. Hasher 검증의 범위는 same-version runtime contract다. 1.6.0에서 생성한
   encoded value의 cross-version compatibility는 별도 provenance/migration
   fixture 없이는 주장하지 않는다. rehash가 필요한 경우의 절차는
   matches(old) 성공 후 새 hasher로 hash하고 값을 교체하는 애플리케이션
   migration으로만 문서화한다.
6. README와 CHANGELOG에는 실제 실행한 계약과 좌표만 기록한다. 성능 수치는
   주장하지 않으며 benchmark/throughput/allocation은 N/A다.

## Published fixture 선행 게이트

코드 변경 전에 standalone fixture에서 dependencies, dependencyInsight, compile,
test를 실행한다. 1.6.1 POM/JAR 또는 DAO 좌표가 404이거나 selected version이
다르면 workshop catalog와 예제를 수정하지 않고 BLOCKED evidence를 남긴다.
fixture에는 version-controlled Gradle verification-metadata.xml을 포함한다.
최초 metadata는 Maven Central이 제공하는 upstream checksum 또는 서명과
대조한 뒤 저장하며, 단순 TOFU 결과는 승인하지 않는다. 실행마다 POM/JAR 및
Gradle module metadata의 checksum을 strict mode로 재검증한다.

## 검증 계약

- standalone fixture preflight → H2 targeted test → 전 module compile/test →
  Testcontainers backend 순서로 실행한다.
- 모든 org.jetbrains.exposed:* configuration의 requested/selected graph에서
  1.6.1 이외의 selected version이 발견되면 실패한다.
- backend는 --max-workers=1로 하나씩 실행한다. 첫 실패와 최대 1회 retry-green,
  skip/unsupported를 별도 기록하며 skip을 성공으로 집계하지 않는다.
- PR exact-head CI의 standalone-fixture job도 위 순서를 실행해야 한다. CI는
  fixture graph/compile/test 로그와 verification metadata를
  `consumer-fixture-${{ github.sha }}-${{ github.run_attempt }}-jdbc-{graph|compile|test|checksum}`
  이름으로 업로드하며, stage 집합은 graph, compile, test, checksum으로 고정하고
  retry 시 `github.run_attempt`를 증가시켜 파일을 덮어쓰지 않는다. test XML,
  dependencyInsight, fixture checksum/compile/run, log scan, git diff --check, 한영 README
  heading/link parity, deprecated import 검색을 보존한다.

## 실패 모드와 중단/복구

| 실패 모드 | 탐지 증거 | 중단 지점 | 복구/재실행 |
|---|---|---|---|
| 1.6.1 artifact 미해석 | fixture resolution/HTTP 404/checksum 불일치 | published gate 직후 | catalog 변경 없이 좌표와 저장소를 다시 확인 |
| BOM alignment 실패 | selected graph에서 1.6.1 이외 발견 | graph assertion 직후 | root platform 선언과 affected module을 수정 후 graph 재실행 |
| 공용 upgrade로 module 실패 | exact task/log와 test XML | 첫 실패 module | 해당 module 재현 또는 catalog rollback 후 전체 순서 재실행 |
| dialect capability 차이 | DB 이름, 원시 exception, retry/skip 결과 | 해당 backend | 기능 실패와 unsupported skip을 분리하고 지원 backend 재실행 |
| secret/hash/log 노출 | appender 또는 SQL log scan | targeted test 직후 | 출력 제거 후 해당 test와 diff audit 재실행 |

부분 변경을 local dependency나 Tink MAC 변환으로 우회하지 않는다. rollback은
catalog/BOM → fixture → module test/docs 순서로 되돌리며 production tree는
건드리지 않는다.

## 완료 조건

- catalog, root Exposed BOM, crypt/json 테스트와 두 locale README가 1.6.1 계약과
  일치한다.
- standalone fixture가 DAO를 포함한 published coordinate graph, checksum,
  H2 compile/run을 통과하고 R2DBC/local artifact를 제외한다.
- 전체 compile/test/detekt가 exact head에서 통과하며 backend 실패/retry/skip
  evidence가 분리되어 있다.
- Fixes #280 PR이 exact-head CI fixture job, fixture graph, full-suite,
  log-scan 결과를 연결한다.
