# Issue #283 JDBC/R2DBC Consumer 경계 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use `subagent-driven-development` (recommended) or `executing-plans`. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 기존 JDBC DAO workshop과 published-coordinate fixture를 확장해 JDBC 소비 graph에 Bluetape4k R2DBC DAO가 들어오지 않는 경계와 선택 기준을 검증한다.

**Architecture:** 기존 `exposed-161-jdbc` standalone fixture와 `consumer-fixture-jdbc` CI job을 확장한다. Central Snapshots의 가변 `2.2.0-SNAPSHOT`은 Gradle 해석 전 승인 좌표 allowlist, unique metadata, sidecar SHA-256, 독립 출처로 고정한 PGP signer trust로 검증한다. 해석 뒤 metadata와 candidate checksum을 다시 대조한 후에만 Gradle strict verification metadata를 채택하고, graph assertion으로 소비 경계를 확인한다. CI는 명령별 결과와 run/head identity를 receipt로 남긴다. workshop 문서는 기존 JDBC DAO 예제에 붙이고 production API나 전역 catalog는 바꾸지 않는다.

**Tech Stack:** Gradle Kotlin DSL, JetBrains Exposed 1.6.1, Kotlin 2.4.0, Python 3.11 표준 라이브러리, GitHub Actions, JUnit 5 XML.

---

## 선행 근거와 범위

- 승인된 설계: [`2026-12-11-issue-283-jdbc-r2dbc-boundary-design.md`](../specs/2026-12-11-issue-283-jdbc-r2dbc-boundary-design.md), 커밋 `8b1682962f6da2b0d7f8f74f778aa56f72da6e64`.
- 실행 대상: [exposed-workshop#283](https://github.com/bluetape4k/exposed-workshop/issues/283), `2.2.0` 마일스톤, 담당자 `debop`. #1003 Epic은 열려 있고 production API 선행 이슈 [bluetape4k-exposed#1004](https://github.com/bluetape4k/bluetape4k-exposed/issues/1004)는 닫혀 있다.
- 현재 기준선은 branch `feat/issue-283-jdbc-r2dbc-boundary`, `origin/develop`에서 시작한 격리 worktree다. 기준선 fixture는 Exposed 1.6.1, H2 및 기존 checksum/PGP 검사를 갖추고 있다. 기존 provenance 검사는 H2 2.5.250의 POM/JAR와 Kotlin serialization plugin marker POM에 승인된 SHA-1+PGP fallback을 적용한다. H2 `.module`은 게시되지 않았고 별도 artifact처럼 검증하지 않는다. 이 경계와 결과는 [`issue-280` fixture 증거](../evidence/2026-12-05-issue-280-exposed-161-jdbc-fixture.md)에 기록되어 있다.
- 적용 근거: `03-exposed-basic/exposed-dao-example/README.md`, `README.ko.md`, `src/test/kotlin/exposed/dao/example/{ExposedDaoExample.kt,ExposedDaoSuspendedExample.kt,Schema.kt}`; `consumer-fixtures/exposed-161-jdbc/{settings.gradle.kts,build.gradle.kts,src/test/kotlin/consumer/Exposed161JdbcConsumerTest.kt,scripts/verify_upstream_provenance.py,gradle/verification-metadata.xml}`; `.github/workflows/ci.yml`의 `consumer-fixture-jdbc` job. `idValue`의 production anchor는 `bluetape4k-exposed/exposed/dao/src/main/kotlin/io/bluetape4k/exposed/dao/EntityExtensions.kt`다.
- `newSuspendedTransaction` 예제의 receiver는 `JdbcTransaction`이므로 JDBC DAO 경로로 설명한다. R2DBC 기본 transaction 문서는 caller-owned `ConnectionFactory`/`R2dbcDatabase`와 `suspendTransaction`을 다루고, DAO 문서는 `withTransaction`, 별도 DAO artifact, `ExperimentalR2dbcDaoApi` opt-in을 다룬다. 링크는 `https://github.com/bluetape4k/bluetape4k-exposed/blob/develop/exposed/r2dbc/README.md`와 `https://github.com/bluetape4k/bluetape4k-exposed/blob/develop/exposed/r2dbc-dao/README.md`다.
- 미확정 값: 구현 시점의 Central Snapshots unique metadata, 실제 `.sha256` 대조값과 PGP signer fingerprint, BOM/DAO POM에서 유도한 전체 Bluetape graph를 새로 조회한다. 설계 작성 때 sidecar endpoint만 확인했으므로 hash/signature가 확인됐다고 가정하지 않는다.
- 범위 제외: root `gradle/libs.versions.toml`, production source/API, `bluetape4k-dependencies`, R2DBC workshop, 새 Gradle module/job, Testcontainers matrix, benchmark, PR 생성과 merge. PR은 구현 검증 후 별도 실행 권한을 확인한다.

## 변경 파일 지도

| 책임 | 경로 | 변경 내용 |
|---|---|---|
| published repository 경계 | `consumer-fixtures/exposed-161-jdbc/settings.gradle.kts` | Central Snapshots를 Bluetape 두 group에만 `exclusiveContent`로 제한 |
| positive/negative graph 계약 | `consumer-fixtures/exposed-161-jdbc/build.gradle.kts` | Exposed BOM/DAO 요구, forbidden R2DBC 좌표, 모든 component identifier fail-closed 처리, 승인 closure 일치, 개발 버전 artifact별 설정 URL·계산 artifact URL·redirect chain·SHA-256 receipt |
| published DAO consumer | `consumer-fixtures/exposed-161-jdbc/src/test/kotlin/consumer/Exposed161JdbcConsumerTest.kt` | `io.bluetape4k.exposed.dao.idValue`를 컴파일하고 H2 DAO 동작 확인 |
| upstream provenance | `consumer-fixtures/exposed-161-jdbc/scripts/upstream-provenance.json`, `scripts/approved-upstream-coordinates.json`, `scripts/approved-dependency-closure.json`, `scripts/upstream-signer-trust.json`, `scripts/verify_upstream_provenance.py`, `scripts/test_upstream_provenance.py` | 수동 승인 좌표 allowlist, 전체 선택 dependency closure, 고유 버전·artifact SHA-256, 정확한 bytes에 대한 서명 검증, 독립된 서명자 신뢰 기록과 실패 경로 검증 |
| repository/graph 경계 회귀 | `consumer-fixtures/exposed-161-jdbc/scripts/verify_consumer_repository_contract.py` | 저장소 URL/group filter 계약, metadata 없는 JAR 거부, subproject 및 included-build root component guard를 검증 |
| Gradle strict evidence | `consumer-fixtures/exposed-161-jdbc/gradle/verification-metadata.xml` | 서명/sidecar 검증 후 새 POM/module/JAR SHA-256을 strict metadata에 고정 |
| attempt 상태 receipt | `consumer-fixtures/exposed-161-jdbc/scripts/consumer_fixture_status.py` | `not_run` 초기화, 단계 결과와 JUnit 수집, timeout·byte-cap·XML·identity 누락 self-test |
| per-command graph 증거 | `consumer-fixtures/exposed-161-jdbc/scripts/run_consumer_graph_checks.py` | 여섯 check의 종료 코드와 bounded logs를 보존하고 정규화된 경로·hash를 status에 기록 |
| 다운로드 evidence bundle 검사 | `scripts/verify_consumer_evidence_bundle.py`, `scripts/test_consumer_evidence_bundle.py` | 허용 파일 경로, 일반 파일만 허용, bundle 전체 크기 제한과 해시 대조 |
| CI와 evidence bundle | `.github/workflows/ci.yml`의 기존 `consumer-fixture-jdbc` job | bounded result/log/receipt/JUnit bundle을 exact run/head/attempt로 업로드; trusted verifier는 별도 선행 issue 범위 |
| bilingual caller 문서 | `03-exposed-basic/exposed-dao-example/README.md`, `README.ko.md` | 같은 의미의 JDBC/R2DBC 선택 표와 production README/#1004 링크 |
| README locale parity | `scripts/verify_workshop_backend_readme_parity.py` | 두 backend 표의 API 식별자와 외부 링크를 비교하고 불일치 사례를 self-test |

## Task 1: Provenance verifier를 manifest 기반으로 고정

**Files:**
- Modify: `consumer-fixtures/exposed-161-jdbc/scripts/verify_upstream_provenance.py`
- Create: `consumer-fixtures/exposed-161-jdbc/scripts/upstream-provenance.json`
- Create: `consumer-fixtures/exposed-161-jdbc/scripts/approved-upstream-coordinates.json`
- Create: `consumer-fixtures/exposed-161-jdbc/scripts/approved-dependency-closure.json`
- Create: `consumer-fixtures/exposed-161-jdbc/scripts/upstream-signer-trust.json`
- Create: `consumer-fixtures/exposed-161-jdbc/scripts/test_upstream_provenance.py`

- [ ] **Step 1: 실패 경로 테스트를 먼저 작성한다.** `parse_snapshot_metadata(data, base_version)`이 `(extension, classifier)`별 `snapshotVersion` 값을 읽고, `verify_snapshot_coordinate(coordinate, fetcher, trust, allowlist)`가 승인 좌표, pinned artifact SHA-256, signer fingerprint/key digest를 확인하도록 함수 계약을 먼저 정한다. 표준 `unittest`로 metadata drift와 중복, mixed unique value, sidecar SHA-256 불일치, 정확한 artifact bytes와 일치하지 않는 detached signature, 잘못된 signer/subkey, signer fingerprint/key digest 불일치, allowlist 밖의 dependency 및 새 비-Bluetape dependency edge, metadata가 preflight와 post-resolution 사이에 바뀐 경우, candidate artifact의 timestamped filename/configured artifact URL/SHA-256 불일치, redirect 중간 hop의 host/path 변경·HTTPS downgrade·hop 한도 초과, 중복·누락 receipt mapping, candidate metadata의 추가·누락 항목, metadata 상속/BOM cycle, edge·request·response-byte·시간 한도 초과를 고정한다. 반복 참조는 중복 처리하지 않아야 한다. 모든 네트워크 접근은 `unittest.mock`으로 대체한다.

```bash
python3 -m unittest discover \
  -s consumer-fixtures/exposed-161-jdbc/scripts \
  -p test_upstream_provenance.py
```

예상 결과: 현재 verifier에 새 함수가 없으므로 테스트가 import/속성 오류로 실패한다. 테스트의 실패 원인이 의도한 미구현 함수인지 확인한 뒤 verifier를 구현한다.

- [ ] **Step 2: Central Snapshots의 기대 좌표와 전체 dependency closure를 출처에서 모은다.** 먼저 `bluetape4k-exposed-bom`과 `bluetape4k-exposed-dao`의 `maven-metadata.xml`을 읽어 실제 게시된 `(extension, classifier)` 쌍별 unique value를 확인한다. 같은 쌍의 값이 여러 개이거나 사용 중인 POM/module/JAR 쌍의 unique value가 서로 다르면 중단한다. 이어서 그 unique value의 POM과 Gradle module metadata를 가져와 `dependency` 및 `dependencyConstraint`를 재귀적으로 읽고, Bluetape 좌표뿐 아니라 fixture의 전체 선택 dependency closure를 계산한다. `approved-dependency-closure.json`에는 모든 group/artifact/version, 선택 edge와 metadata 원본을 기록한다. 최초 파일은 현재 fixture의 Exposed BOM/DAO 및 기존 dependency graph를 독립적으로 검토해 승인한 baseline으로 만든다. 구현 후 선택 graph가 이 baseline에 없는 G:A:V 또는 새 edge를 추가하면, 비-Bluetape 좌표라도 실패시킨다. 새 edge는 출처 metadata와 선택 이유가 있는 별도 검토 diff로 승인하기 전까지 자동 허용하지 않는다. POM만 있는 edge는 부모 POM, import BOM, `dependencyManagement`까지 풀어 버전이 결정되는 근거를 기록한다. 버전을 결정할 수 없는 edge가 있으면 Gradle resolution으로 추측하지 말고 중단한다.

```bash
curl -fsS https://central.sonatype.com/repository/maven-snapshots/io/github/bluetape4k/exposed/bluetape4k-exposed-bom/2.2.0-SNAPSHOT/maven-metadata.xml
curl -fsS https://central.sonatype.com/repository/maven-snapshots/io/github/bluetape4k/exposed/bluetape4k-exposed-dao/2.2.0-SNAPSHOT/maven-metadata.xml
```

각 coordinate에서 `maven-metadata.xml`에 실제로 게시된 extension/classifier 쌍을 열거한다. 이 계획에서 사용하는 POM, Gradle module metadata(`.module`), JAR의 unique value를 각각 읽으며, 존재하지 않는 extension은 검증 대상인 것처럼 만들지 않는다. 각 coordinate의 실제 사용 artifact bytes와 `.sha256`/`.asc`를 고정하기 전에 Bluetape4k publisher의 공개 release-signing key를 독립된 공식 출처에서 확인한다. artifact signature만 보고 signer fingerprint를 정하면 안 된다. 신뢰할 공개 key 지문 출처를 확인할 수 없으면 provenance 작업을 멈추고 manifest 값을 만들지 않는다.

`approved-upstream-coordinates.json`에는 리뷰 대상 dependency metadata에서 독립적으로 수동 확인한 Bluetape `group:artifact` 집합을 기록한다. `approved-dependency-closure.json`의 고정 schema는 `schemaVersion`, `configuration`(`testRuntimeClasspath`), 정렬·중복 제거된 `coordinates`(`group:module:version` 문자열 배열), 정렬·중복 제거된 `edges`(각 edge를 `[from, requested.displayName, selected.group:module:version]` 3개 문자열 JSON 배열로 직렬화한 문자열 배열), `metadata`(출처 `coordinate`, `kind`, `sourceUrl`, SHA-256 배열)이다. consumer root는 edge의 `from`에서만 `consumer-root`로 표기한다. Gradle assertion과 closure file은 같은 selector 문자열 및 JSON tuple 직렬화를 사용하고, tuple을 구분자 결합 문자열로 만들지 않는다. closure 생성기는 두 승인 파일을 자동 수정하지 않는다. 이미 승인한 closure에 없는 group/artifact/version 또는 새 resolved edge가 나오면 실패시키고, 변경은 출처 metadata와 선택 이유를 함께 보여 주는 검토 가능한 diff로만 수행한다. Dependency constraint 및 BOM/parent management 선언은 입력 metadata provenance에 보존하고 선택 graph의 좌표·resolved edge 결과와 구별한다. `upstream-provenance.json`에는 Bluetape allowlist의 각 좌표에 대해 group/artifact/base version, 실제 사용 extension/classifier별 unique value, POM/module/JAR SHA-256을 저장한다. manifest의 Bluetape 좌표 집합은 allowlist 및 strict graph에서 선택된 집합과 각각 정확히 같아야 하고, 전체 graph도 승인 closure와 정확히 일치해야 한다.

`upstream-signer-trust.json`은 artifact 배포 경로와 독립된 공식 출처 URL, primary signer fingerprint, 허용 signing subkey fingerprint 집합, public key SHA-256, 출처 문서/content digest, 조회일과 검증 근거를 저장소에 고정한다. verifier는 key를 import하기 전에 그 SHA-256을 검사하고, import 뒤 primary fingerprint 및 허용 subkey 집합이 고정값과 같은지 검사한다. detached signature는 내려받은 정확한 artifact bytes를 대상으로 검증한다. 키서버 조회나 artifact signature만으로 새 신뢰값을 자동 등록하지 않는다. 이 기록이 없거나 달라졌다면 provenance 검사를 중단한다. 공식 독립 출처를 확인할 수 없으면 manifest를 만들지 않는다.

POM의 Bluetape 의존성은 부모 POM과 import BOM을 포함한 `dependencyManagement`까지 따라가 버전을 결정한다. Gradle module metadata의 `dependency`와 `dependencyConstraint`도 재귀 처리한다. traversal은 `(group, artifact, version, metadata kind)`를 visited set에 넣어 반복 edge를 한 번만 처리하고, 현재 stack에서 상속/BOM cycle이 발견되면 실패시킨다. 안전 상한은 unique metadata node 1,024개, 최대 깊이 64, edge 8,192개, HTTP 요청 8,192회, 단일 metadata 응답 2 MiB, metadata 전체 64 MiB, 단일 artifact 64 MiB, 검증 artifact 합계 256 MiB, 요청별 timeout 30초, 전체 provenance 10분으로 둔다. 구현 시 현재 승인 closure의 실제 사용량을 기록하고 상한은 관측량의 최소 2배 이상으로 유지한다. 상한이 현재 closure보다 낮으면 임의로 넘기지 말고 계획과 self-test의 상한을 근거와 함께 조정한다. 모든 제한과 timeout은 mock 테스트에서 경계값 및 초과값을 검증한다. Bluetape closure 또는 전체 dependency closure를 완성하지 못하면 manifest 생성을 멈춘다.

- [ ] **Step 3: verifier를 기존 H2/Kotlin plugin 검사와 함께 확장한다.** H2 2.5.250 POM/JAR와 Kotlin serialization plugin marker POM의 기존 SHA-1+PGP fallback 및 pinned fingerprint 검사를 그대로 보존한다. 특히 게시되지 않은 H2 `.module` checksum을 새로 요구하지 않는다. 새로운 Bluetape manifest 검증은 먼저 각 실제 artifact extension/classifier의 `maven-metadata.xml` unique value를 비교하고 각 사용 파일의 `.sha256` sidecar를 검사한 뒤 `.asc` detached signature가 해당 artifact의 정확한 bytes에 대해 유효한지 확인한다. `gpgv` 또는 동등한 detached-signature 검증을 수행하고 서명에 사용된 key/subkey가 독립 출처로 고정한 primary fingerprint 아래에 있는지 검사한다. 잘못된 bytes, untrusted key, 다른 primary key, 신뢰하지 않은 subkey는 모두 거부한다. 기본 redirect 정책은 모든 redirect를 거부한다. endpoint가 redirect를 요구한다고 확인된 경우에만 사전 검토한 host/path allowlist를 추가하고, 각 hop의 HTTPS scheme, 승인 host, 예상 Maven path 및 최대 hop 수를 검사하며 중간 hop 위반도 거부한다. manifest drift가 하나라도 있으면 non-zero로 종료하고 Gradle 의존성 해석을 시작하지 않는다.

```python
def parse_snapshot_metadata(data: bytes, base_version: str) -> dict[tuple[str, str], str]:
    """Return unique values keyed by (extension, classifier-or-empty)."""


def verify_snapshot_coordinate(coordinate, fetcher, trust, allowlist) -> None:
    """Fail unless metadata, allowlist, artifact proofs, and signer trust agree."""


def verify_metadata_unchanged(before, after) -> None:
    """Fail if a post-resolution unique version differs from the preflight value."""
```

- [ ] **Step 4: 오프라인 테스트를 통과시킨다.**

```bash
python3 -m unittest discover \
  -s consumer-fixtures/exposed-161-jdbc/scripts \
  -p test_upstream_provenance.py
```

예상 결과: 정상 metadata, extension 간 mixed unique version, manifest drift, sidecar/key digest mismatch, 잘못된 payload/signature·signer/subkey, allowlist 밖 dependency, 새 외부 dependency edge, redirect 중간 hop 위반, preflight/post-resolution metadata drift, cycle 및 모든 traversal/network/resource 상한 테스트가 실행되어 통과하고 네트워크를 호출하지 않는다. 오류 메시지는 좌표와 실패 원인을 포함하되 public key material이나 credential을 출력하지 않는다.

## Task 2: JDBC consumer와 published graph assertion 확장

**Files:**
- Modify: `consumer-fixtures/exposed-161-jdbc/settings.gradle.kts`
- Modify: `consumer-fixtures/exposed-161-jdbc/build.gradle.kts`
- Modify: `consumer-fixtures/exposed-161-jdbc/src/test/kotlin/consumer/Exposed161JdbcConsumerTest.kt`
- Create: `consumer-fixtures/exposed-161-jdbc/scripts/verify_consumer_repository_contract.py`
- Modify: `consumer-fixtures/exposed-161-jdbc/gradle/verification-metadata.xml`

- [ ] **Step 1: published API consumer RED를 만든다.** fixture test에서 `io.bluetape4k.exposed.dao.idValue`를 import해 생성된 JetBrains `IntEntity`의 raw id와 `id.value`를 비교한다. 이때 fixture에는 Bluetape DAO dependency를 아직 추가하지 않았으므로 컴파일이 새 import에서 실패해야 한다.

```kotlin
import io.bluetape4k.exposed.dao.idValue

assertEquals(created.id.value, created.idValue)
```

- [ ] **Step 2: repository를 group 범위에 한정한다.** `settings.gradle.kts`의 dependency repositories에 `https://central.sonatype.com/repository/maven-snapshots/`를 추가하고 `exclusiveContent` filter에 `io.github.bluetape4k`와 `io.github.bluetape4k.exposed`만 포함한다. Maven Central 설정은 그대로 둔다. root catalog, `mavenLocal()`, `project(...)`, `includeBuild`, substitution은 넣지 않는다.

```kotlin
exclusiveContent {
    forRepository {
        maven {
            name = "centralSnapshots"
            url = uri("https://central.sonatype.com/repository/maven-snapshots/")
            metadataSources {
                gradleMetadata()
                mavenPom()
            }
        }
    }
    filter {
        includeGroup("io.github.bluetape4k")
        includeGroup("io.github.bluetape4k.exposed")
    }
}
```

- [ ] **Step 3: published BOM과 DAO artifact를 추가한다.** consumer `implementation`에 `bluetape4k-exposed-bom:2.2.0-SNAPSHOT` platform과 `bluetape4k-exposed-dao:2.2.0-SNAPSHOT`을 선언한다. Exposed BOM `1.6.1` 정렬과 기존 fixture dependency는 유지한다.

```kotlin
implementation(platform("io.github.bluetape4k.exposed:bluetape4k-exposed-bom:2.2.0-SNAPSHOT"))
implementation("io.github.bluetape4k.exposed:bluetape4k-exposed-dao:2.2.0-SNAPSHOT")
```

- [ ] **Step 4: graph assertion을 좌표 변환 전에 fail-closed로 만든다.** `allComponents`의 모든 identifier를 명시적으로 분류한다. `ProjectComponentIdentifier`는 `component.buildTreePath == project.buildTreePath`와 `component.projectPath == project.path`가 모두 참인 현재 consumer root만 허용하고, `ModuleComponentIdentifier`는 허용된 module component로 처리한다. `FileComponentIdentifier`, flatDir의 opaque component 및 알 수 없는 모든 identifier는 좌표 변환 전에 실패시킨다. `resolutionResult.allDependencies`에서 unresolved edge를 모두 실패 처리하고, resolved edge의 from component, requested selector, selected G:A:V를 정규화해 `approved-dependency-closure.json`의 전체 edge 집합과 정확히 비교한다. root consumer는 고정된 `consumer-root` endpoint로만 표현한다. Component node 집합만 비교해 새 dependency edge를 놓치지 않는다. `projectPath`는 각 build 안에서만 유일하고 included build의 root도 `:`이므로 단독 비교하지 않는다. 이후 JetBrains Exposed 필수 좌표·정확한 Bluetape BOM/DAO 좌표, manifest와 graph의 모든 Bluetape 좌표 집합 일치, 전체 선택 G:A:V 및 요청→선택 edge 집합, JetBrains R2DBC와 driver 및 `io.github.bluetape4k.exposed:bluetape4k-exposed-r2dbc-dao` 부재를 확인한다. `ResolvedArtifactResult`도 매 항목 identifier가 `ModuleComponentIdentifier`인지 확인하고, 아니면 실패시킨다. 그룹 필터는 지원되는 module component에만 적용한다. Bluetape JAR의 실제 선택 파일은 `ResolvedArtifactResult.file.name`과 streaming SHA-256으로 receipt에 기록하고, 파일 크기 상한을 초과하면 즉시 실패시킨다. `readBytes()`로 artifact 전체를 메모리에 올리지 않는다. POM/module metadata 파일명과 SHA-256은 candidate `verification-metadata.xml`에서 읽는다. Receipt는 각 항목의 `group`, `artifact`, base version, 확장자, classifier, timestamped unique value, 파일명, 고정된 `configuredRepositoryUrl`, Maven 경로로 계산한 `configuredArtifactUrl`, `expectedPath`, ordered `redirectChain`의 scheme/host/path/status, SHA-256을 보존한다. 설정 URL은 Gradle의 저장소 설정과 경로를 나타내며 실제 HTTP 응답 경로라고 주장하지 않는다. 별도 provenance fetcher는 각 파일·sidecar 요청의 모든 redirect hop을 기록하고 승인 정책과 다르면 실패시킨다. Gradle 9.9.3 wrapper가 `buildTreePath` API를 지원한다. 근거: [ProjectComponentIdentifier](https://docs.gradle.org/9.9.3/javadoc/org/gradle/api/artifacts/component/ProjectComponentIdentifier.html), [Project](https://docs.gradle.org/9.9.3/javadoc/org/gradle/api/Project.html), [ResolvedArtifactResult](https://docs.gradle.org/9.9.3/javadoc/org/gradle/api/artifacts/result/ResolvedArtifactResult.html). `ResolvedArtifactResult`는 repository/HTTP URL을 제공하지 않으므로 저장소 경계는 `exclusiveContent` 설정 검사로 입증한다.

Gradle이 기록하는 원본 receipt는 `group`, `artifact`, base version, 파일명, `configuredRepositoryUrl`, `configuredArtifactUrl`, SHA-256 필드를 가진다. `--verify-resolved`는 manifest 각 `(extension, classifier, unique value)`에서 계산한 정확한 파일명으로 이 원본 receipt와 candidate verification metadata 항목을 정규화해 연결한다. JAR는 `ResolvedArtifactResult` receipt의 파일명·SHA-256·설정 URL까지 같은 manifest 항목과 일치해야 한다. Python provenance fetcher는 POM/module/JAR 및 sidecar 요청의 전체 ordered `redirectChain`을 scheme/host/path/status와 함께 수집한다. 기본 정책은 redirect 거부이며, 필요할 경우 모든 hop이 승인된 HTTPS host와 동일 Maven path를 사용하고 hop 수 상한 안에 있는지 검사한다. 저장소 설정 검사에서는 `centralSnapshots` URL이 지정한 Central Snapshots endpoint 하나이며, `exclusiveContent`의 Bluetape group filter가 정확히 두 group으로 제한되고 추가 repository가 해당 좌표를 받을 수 없는지 확인한다. Gradle의 configured URL과 실제 HTTP request chain은 별도 필드로 보존한다. 모든 manifest 항목과 선택된 graph artifact 사이에 1:1 mapping을 요구하고, 누락·중복·추가 artifact, 다른 unique value, digest 불일치, 승인되지 않은 hop은 실패시킨다. metadata 항목을 resolved receipt에 연결할 수 없으면 base version이나 좌표만으로 추정하지 않고 실패시킨다. 정규화한 receipt는 required diagnostic bundle에 경로/hash 참조로 포함한다.

```kotlin
import org.gradle.api.artifacts.component.ProjectComponentIdentifier
import org.gradle.api.artifacts.component.ModuleComponentIdentifier
import org.gradle.api.artifacts.result.ResolvedDependencyResult
import org.gradle.api.artifacts.result.UnresolvedDependencyResult
import org.gradle.api.artifacts.result.ResolvedArtifactResult
import java.security.MessageDigest
import java.util.Locale

val resolutionResult = configurations.testRuntimeClasspath.get().incoming.resolutionResult
val components = resolutionResult.allComponents
val currentBuildTreePath = project.buildTreePath
val currentProjectPath = project.path
components.forEach { component ->
    when (val id = component.id) {
        is ProjectComponentIdentifier -> check(
            id.buildTreePath == currentBuildTreePath && id.projectPath == currentProjectPath,
        ) { "non-root project components are forbidden: ${id.displayName}" }
        is ModuleComponentIdentifier -> Unit
        else -> error("unsupported component identifier: ${id.displayName}")
    }
}
val coordinates = components.mapNotNull { component ->
    when (val id = component.id) {
        is ProjectComponentIdentifier -> null // The current consumer root is not a dependency coordinate.
        is ModuleComponentIdentifier -> "${id.group}:${id.module}:${id.version}"
        else -> error("unsupported component identifier: ${id.displayName}")
    }
}.toSet()
val approvedDependencyClosure = groovy.json.JsonSlurper()
    .parse(layout.projectDirectory.file("scripts/approved-dependency-closure.json").asFile)
check(coordinates == approvedDependencyClosure.coordinates.toSet()) {
    "selected dependency components differ from the reviewed closure"
}
val dependencyResults = resolutionResult.allDependencies
val unresolved = dependencyResults.filterIsInstance<UnresolvedDependencyResult>()
check(unresolved.isEmpty()) { "unresolved dependency edges: ${unresolved.map { it.requested.displayName }}" }
val selectedEdges = dependencyResults.filterIsInstance<ResolvedDependencyResult>().map { dependency ->
    val from = when (val id = dependency.from.id) {
        is ProjectComponentIdentifier -> {
            check(id.buildTreePath == currentBuildTreePath && id.projectPath == currentProjectPath)
            "consumer-root"
        }
        is ModuleComponentIdentifier -> "${id.group}:${id.module}:${id.version}"
        else -> error("unsupported dependency-edge source: ${id.displayName}")
    }
    val selected = dependency.selected.id as? ModuleComponentIdentifier
        ?: error("unsupported dependency-edge target: ${dependency.selected.id.displayName}")
    groovy.json.JsonOutput.toJson(
        listOf(from, dependency.requested.displayName, "${selected.group}:${selected.module}:${selected.version}"),
    )
}.toSortedSet()
check(selectedEdges == approvedDependencyClosure.edges.toSortedSet()) {
    "selected dependency edges differ from the reviewed closure"
}
val artifacts = configurations.testRuntimeClasspath.incoming.artifacts.artifacts
    .mapNotNull { artifact: ResolvedArtifactResult ->
        val module = artifact.id.componentIdentifier as? ModuleComponentIdentifier
            ?: error("unsupported resolved artifact identifier: ${artifact.id.componentIdentifier.displayName}")
        if (module.group !in setOf("io.github.bluetape4k", "io.github.bluetape4k.exposed")) {
            return@mapNotNull null
        }
        val file = artifact.file
        check(file.length() <= MAX_ARTIFACT_BYTES) { "artifact exceeds byte limit: ${file.name}" }
        val digest = MessageDigest.getInstance("SHA-256")
        var bytesRead = 0L
        file.inputStream().buffered().use { input ->
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                bytesRead += count
                check(bytesRead <= MAX_ARTIFACT_BYTES) { "artifact exceeds byte limit: ${file.name}" }
                digest.update(buffer, 0, count)
            }
        }
        val sha256 = digest.digest()
            .joinToString("") { byte -> String.format(Locale.ROOT, "%02x", byte.toInt() and 0xff) }
        val repositoryUrl = "https://central.sonatype.com/repository/maven-snapshots/"
        val configuredArtifactUrl = repositoryUrl +
            "${module.group.replace('.', '/')}/${module.module}/${module.version}/${file.name}"
        mapOf(
            "group" to module.group,
            "artifact" to module.module,
            "baseVersion" to module.version,
            "fileName" to file.name,
            "configuredRepositoryUrl" to repositoryUrl,
            "configuredArtifactUrl" to configuredArtifactUrl,
            "expectedPath" to configuredArtifactUrl.removePrefix("https://central.sonatype.com"),
            "sha256" to sha256,
        )
    }
    .sortedWith(compareBy({ it["group"] }, { it["artifact"] }, { it["fileName"] }))
check(artifacts.map { "${it["group"]}:${it["artifact"]}:${it["fileName"]}" }.distinct().size == artifacts.size)
val receiptFile = layout.buildDirectory.file("verification/resolved-snapshot-artifacts.json").get().asFile
receiptFile.parentFile.mkdirs()
receiptFile.writeText(
    groovy.json.JsonOutput.prettyPrint(
        groovy.json.JsonOutput.toJson(mapOf("schemaVersion" to 1, "artifacts" to artifacts)),
    ),
)
```

Gradle receipt에는 실제 resolved JAR만 기록한다. Python verifier는 candidate `verification-metadata.xml`의 Bluetape POM/module/JAR artifact 항목을 읽어 같은 receipt 계약에 결합하고, 파일명에서 manifest의 unique value가 정확히 하나만 일치하는지 검증한다. `ResolvedArtifactResult`나 candidate XML에서 필요한 artifact identity를 얻지 못하면 검사를 완화하지 않고 실패시킨다.

- [ ] **Step 5: 저장소와 component guard의 음성 대조를 작성한다.** `verify_consumer_repository_contract.py`는 Python 표준 라이브러리 `tempfile`과 `zipfile`로 임시 build를 만들고 일곱 계약을 검사한다. 첫 번째는 실제 `settings.gradle.kts`에서 `centralSnapshots` URL과 두 `exclusiveContent` group filter를 검사하고, 추가 repository가 해당 group을 받을 수 없는지 확인한다. 두 번째는 Central Snapshots URL만 임시 local Maven repo로 바꿔 `pom`/`.module` 없이 유효한 dummy JAR만 둔다. 복사 설정과 같은 `exclusiveContent`/`metadataSources`로 resolve해 metadata-less artifact fallback을 거부하는지 확인한다. 세 번째는 fixture의 임시 복사본에 `include(":guardProbe")`, `guardProbe/build.gradle.kts`와 root `implementation(project(":guardProbe"))`를 넣고 `assertPublishedGraph`를 실행한다. 네 번째는 `guardIncluded` composite build의 root project를 dependency substitution으로 소비 graph에 넣어, `guardIncluded`의 root `project.path`가 `:`이어도 `component.buildTreePath`와 `project.buildTreePath`가 달라 거부되는지 확인한다. 다섯째는 `implementation(files("libs/local.jar"))`를 넣어 `FileComponentIdentifier`를, 여섯째는 `flatDir { dirs("libs/flat") }`에서 resolve한 dependency를 넣어 opaque component를 각각 assertPublishedGraph가 거부하는지 검증한다. 일곱째는 unsupported identifier를 검증 helper에 직접 주입해 unknown component를 거부한다.

두 번째 control은 `tempfile.TemporaryDirectory()`에서 유효한 JAR와 Maven 경로를 만들고, production settings 복사본의 Central Snapshots URL만 그 `file:` URI로 교체한다. `metadataSources`에는 `gradleMetadata()`와 `mavenPom()`만 남겨 `artifact()`를 금지한다. 최소 Java consumer에서 `runtimeClasspath`를 resolve했을 때 fixture coordinate의 POM/module metadata가 없어 실패해야 한다. resolve 성공, `Could not find`가 아닌 wrapper/configuration 오류, 혹은 다른 coordinate 오류는 테스트 실패다.

```kotlin
plugins { java }
dependencies { implementation("io.github.bluetape4k.exposed:metadata-only:1.0") }
tasks.register("resolveMetadataOnly") {
    doLast { configurations.getByName("runtimeClasspath").resolve() }
}
```

세 번째 control은 같은 임시 디렉터리 안에 published fixture를 복사해 아래 변경을 적용한다.

```kotlin
// temporary settings.gradle.kts
include(":guardProbe")

// temporary root build.gradle.kts
dependencies { implementation(project(":guardProbe")) }

// temporary guardProbe/build.gradle.kts
plugins { `java-library` }
```

네 번째 control은 composite build root를 추가한다. `guardIncluded/build.gradle.kts`는 `java-library`, group `io.github.bluetape4k.exposed`, version `2.2.0-SNAPSHOT`을 선언한다.

```kotlin
// temporary settings.gradle.kts
includeBuild("guardIncluded") {
    dependencySubstitution {
        substitute(module("io.github.bluetape4k.exposed:guard-root:2.2.0-SNAPSHOT"))
            .using(project(":"))
    }
}

// temporary root build.gradle.kts
dependencies { implementation("io.github.bluetape4k.exposed:guard-root:2.2.0-SNAPSHOT") }

// temporary guardIncluded/build.gradle.kts
plugins { `java-library` }
group = "io.github.bluetape4k.exposed"
version = "2.2.0-SNAPSHOT"
```

두 project-control은 저장소 root의 `./gradlew`를 임시 fixture에 지정해 `assertPublishedGraph --dependency-verification=strict`를 실행한다. 둘 다 `non-root project components are forbidden` 진단을 반환할 때만 통과한다. included-build control은 `projectPath`만 검사하는 guard라면 통과할 수 있으므로 build identity 회귀를 고정한다.

두 번째 fixture는 JAR 단독 artifact를 `runtimeClasspath`로 resolve할 때 metadata가 없어 실패해야 한다. project, included-build, file dependency, flatDir, unknown identifier control은 root project에서 `testRuntimeClasspath`의 component를 읽는 `assertPublishedGraph`를 각각 실행해 해당 guard 오류로 실패해야 한다.

```bash
python3 consumer-fixtures/exposed-161-jdbc/scripts/verify_consumer_repository_contract.py
```

예상 결과: 저장소 설정 검사는 고정 URL과 group 경계를 확인하고, metadata-only control은 metadata 없음 때문에, project/included-build control은 `non-root project components are forbidden` 때문에, file/flatDir/unknown control은 `unsupported component identifier` 때문에 실패한다. script는 각 control이 기대한 원인으로 실패했을 때만 exit 0을 반환한다. dependency resolution, strict checksum 또는 wrapper 오류는 성공적인 negative-control 증거가 아니다.

- [ ] **Step 6: sidecar 검증 후 Gradle strict SHA-256 candidate를 만든다.** Task 1 preflight가 PASS한 뒤 fixture를 temporary directory에 복사하고 candidate `verification-metadata.xml`만 갱신한다. 온라인 `--refresh-dependencies` 해석은 이 candidate를 만드는 한 번만 수행한다. Gradle의 live refresh 결과를 곧바로 checked-in metadata에 쓰지 않는다. verifier는 candidate의 모든 Bluetape POM/module/JAR 항목이 provenance manifest 및 resolved artifact receipt와 1:1로 일치하고, 전체 선택 G:A:V/edge closure가 `approved-dependency-closure.json`과 정확히 일치하는지 확인한다. 기존 비-Bluetape verification metadata 항목은 삭제·변경하지 않는다. 새로 선택된 non-Bluetape artifact는 승인 closure에 있는 경우만 candidate에 추가하고, 새 edge는 별도 검토 전까지 거부한다. 기존 H2/Kotlin marker SHA-1+PGP fallback 및 H2 `.module` 부재 조건도 그대로 유지한다. 해석 뒤 `maven-metadata.xml`을 다시 읽어 preflight의 모든 `(extension, classifier, unique value)`가 그대로인지 확인한다. 하나라도 다르면 candidate를 버리고 checked-in 파일을 바꾸지 않는다. 기존 파일의 backup과 SHA-256을 보존한 뒤 candidate를 기존 target과 같은 디렉터리의 임시 파일에 복사해 재검증하고 `os.replace`/same-filesystem atomic rename으로 교체한다. 교체 후 strict 검증이 실패하면 backup을 같은 방식으로 복원한다. 기존 `<verify-signatures>false</verify-signatures>`는 유지하며 Bluetape 서명 검증은 별도 trust record의 pinned fingerprint와 key digest를 사용하는 provenance verifier가 담당한다.

```bash
candidate_root="$(mktemp -d)"
trap 'rm -rf "$candidate_root"' EXIT
CANDIDATE_FIXTURE="$candidate_root/exposed-161-jdbc"
cp -R consumer-fixtures/exposed-161-jdbc "$CANDIDATE_FIXTURE"
python3 consumer-fixtures/exposed-161-jdbc/scripts/verify_upstream_provenance.py
./gradlew -p "$CANDIDATE_FIXTURE" assertPublishedGraph \
  --refresh-dependencies --write-verification-metadata sha256 \
  --no-daemon --no-configuration-cache
python3 consumer-fixtures/exposed-161-jdbc/scripts/verify_upstream_provenance.py \
  --verify-resolved \
  --verification-metadata "$CANDIDATE_FIXTURE/gradle/verification-metadata.xml" \
  --resolved-artifact-receipt \
    "$CANDIDATE_FIXTURE/build/verification/resolved-snapshot-artifacts.json" \
  --normalized-receipt \
    "$CANDIDATE_FIXTURE/build/verification/verified-snapshot-artifacts.json"
TARGET=consumer-fixtures/exposed-161-jdbc/gradle/verification-metadata.xml
BACKUP=$(mktemp "${TARGET}.backup.XXXXXX")
TEMP_TARGET=$(mktemp "${TARGET}.candidate.XXXXXX")
OLD_SHA256=$(shasum -a 256 "$TARGET" | cut -d ' ' -f 1)
cp "$TARGET" "$BACKUP"
cp "$CANDIDATE_FIXTURE/gradle/verification-metadata.xml" "$TEMP_TARGET"
python3 consumer-fixtures/exposed-161-jdbc/scripts/verify_upstream_provenance.py \
  --verify-candidate "$TEMP_TARGET" \
  --approved-closure consumer-fixtures/exposed-161-jdbc/scripts/approved-dependency-closure.json
test "$(shasum -a 256 "$TARGET" | cut -d ' ' -f 1)" = "$OLD_SHA256"
mv "$TEMP_TARGET" "$TARGET"
if ! ./gradlew -p consumer-fixtures/exposed-161-jdbc assertPublishedGraph \
    --offline --dependency-verification=strict --no-daemon --no-configuration-cache; then
  RESTORE=$(mktemp "${TARGET}.restore.XXXXXX")
  cp "$BACKUP" "$RESTORE"
  mv "$RESTORE" "$TARGET"
  exit 1
fi
rm -f "$BACKUP"
```

`CANDIDATE_FIXTURE`는 `mktemp -d` 아래 임시 fixture 복사본이다. `test_upstream_provenance.py`는 mocked fetcher로 preflight value `v1` 뒤 post-resolution value `v2`를 반환하고 verifier가 실패하는지, candidate checksum이 manifest와 다를 때 checked-in metadata를 바꾸지 않는지 검증한다.

- [ ] **Step 7: graph와 소비자 테스트를 strict mode로 검증한다.**

```bash
./gradlew -p consumer-fixtures/exposed-161-jdbc assertPublishedGraph \
  --offline --dependency-verification=strict \
  --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc dependencyInsight \
  --dependency bluetape4k-exposed-r2dbc-dao \
  --configuration testRuntimeClasspath --offline \
  --dependency-verification=strict --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc compileTestKotlin \
  --offline --dependency-verification=strict \
  --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc cleanTest test \
  --offline --dependency-verification=strict \
  --no-daemon --no-configuration-cache
```

Task 2 Step 6의 candidate resolution이 검증 artifact와 dependency metadata를 공용 `GRADLE_USER_HOME` cache에 채운다. 이 strict 검증 단계는 provenance postflight 및 전체 closure 비교가 성공한 경우에만 cache를 그대로 쓰고 `--offline`으로 실행해 추가 개발 버전 metadata 조회와 drift를 막는다. 선행 단계가 실패했으면 offline graph/insight check는 실행하지 않고 `not_run`으로 기록한다.

예상 결과: `assertPublishedGraph`의 required/forbidden 집합과 manifest 좌표 집합이 정확히 일치하고, `idValue` consumer가 컴파일되며 H2 테스트가 실행된다.

## Task 3: retry-aware CI status manifest 추가

**Files:**
- Create: `consumer-fixtures/exposed-161-jdbc/scripts/consumer_fixture_status.py`
- Create: `consumer-fixtures/exposed-161-jdbc/scripts/run_consumer_graph_checks.py`
- Create: `scripts/verify_consumer_evidence_bundle.py`
- Create: `scripts/test_consumer_evidence_bundle.py`
- Modify: `.github/workflows/ci.yml`의 기존 `consumer-fixture-jdbc` job

**신뢰 경계 선행 조건:** 현재 저장소에는 protected/default-branch verifier가 없다. PR branch가 수정할 수 있는 runner의 `status.json`과 로그는 진단 자료일 뿐 authoritative attestation으로 취급할 수 없다. trusted verifier와 required check는 별도 이슈·PR에서 default branch에 먼저 배포해야 하며, 그 check가 활성화되기 전에는 이 계획의 artifact read-back을 보안 보증이나 merge gate로 주장하지 않는다. 해당 선행 이슈를 이 계획 범위에 추가 승인하기 전까지 #283의 CI artifact는 기록·진단 용도로만 사용한다.

- [ ] **Step 1: status, graph runner와 다운로드 bundle 검사기의 실패 경로를 고정한다.** status generator `--self-test`는 `success`, `failure`, `skipped`, `not_run`, `cancelled`, JUnit skip, XML 누락/파싱 오류, test case 미실행, graph 결과/로그 누락, online resolution 성공 뒤 artifact receipt 누락, 초기화/최종 identity 불일치, timeout, 개별·전체 artifact byte 한도 초과를 검사한다. `run_consumer_graph_checks.py --self-test`는 첫 online graph resolution을 의도적으로 실패시킨 뒤 provenance postflight, dependency report, 두 dependency insight를 `not_run`으로 남기고, 독립 실행되는 `repository-contract`만 계속 실행한다. 각 check의 exit code/state/log를 남기며 aggregate step은 실패해야 한다. `verify_consumer_evidence_bundle.py --self-test`와 `test_consumer_evidence_bundle.py`는 허용 경로 밖 파일, symlink, 누락된 필수 파일, 중복/예상 밖 파일, 파일·전체 byte 한도 초과, malformed status/JUnit/log 입력을 거부한다. `provenance`는 선행 단계가 없고 `graph`는 provenance, compile은 graph, test는 compile 성공을 필요로 한다. graph 내부에서 postflight와 세 cache-dependent check는 앞선 online resolution 및 postflight 성공을 필요로 한다. raw GitHub outcome과 raw process exit code는 receipt에 보존한다. `cancelled`는 `failure`로 정규화하되 raw 값을 유지하고, timeout은 별도 원인을 보존하면서 check를 실패로 기록한다. outcome 누락은 `not_run`, 미지원 값은 `failure`로 기록하고 finalizer를 실패시킨다. 모든 로그는 check별 1 MiB, 전체 evidence bundle은 16 MiB로 제한한다. 초과 시 성공 로그를 잘라서 통과시키지 말고 check를 실패시킨다.

```json
{
  "runAttempt": 1,
  "identity": {"repository": "bluetape4k/exposed-workshop", "workflow": "CI", "job": "consumer-fixture-jdbc", "runId": "123", "runAttempt": 1, "event": "pull_request", "runHeadSha": "<github.sha>", "sourceHeadSha": "<pull-request-head-sha>"},
  "steps": {"provenance": {"state": "not_run", "rawOutcome": null}, "graph": {"state": "not_run", "rawOutcome": null}, "compile": {"state": "not_run", "rawOutcome": null}, "test": {"state": "not_run", "rawOutcome": null}},
  "graphChecks": [{"id": "published-graph-online", "state": "not_run", "exitCode": null, "logPath": null}, {"id": "provenance-postflight", "state": "not_run", "exitCode": null, "logPath": null}, {"id": "dependency-report", "state": "not_run", "exitCode": null, "logPath": null}, {"id": "exposed-dao-insight", "state": "not_run", "exitCode": null, "logPath": null}, {"id": "r2dbc-dao-insight", "state": "not_run", "exitCode": null, "logPath": null}, {"id": "repository-contract", "state": "not_run", "exitCode": null, "logPath": null}],
  "resolvedArtifactReceipt": null,
  "evidenceCompleteness": null,
  "junit": {"status": "not_run", "tests": null, "failures": null, "errors": null, "skipped": null}
}
```

```bash
python3 consumer-fixtures/exposed-161-jdbc/scripts/consumer_fixture_status.py --self-test
```

예상 결과: RED 단계에서는 두 self-test가 실패하고, GREEN 후 intentional skip(해당 단계의 모든 prerequisite 성공), prerequisite 실패/skip/not_run/cancelled/timeout 때문에 실행되지 않은 단계, missing outcome, cancellation, JUnit skip과 XML 누락을 구분한다. `test` outcome이 성공인데 XML이 없거나 `tests - skipped == 0`이면 manifest를 저장한 뒤 finalizer가 non-zero로 종료한다. 개별/전체 byte cap과 timeout을 초과하면 truncated evidence를 성공으로 취급하지 않는다.

- [ ] **Step 2: manifest 초기화와 outcome 정규화를 구현한다.** provenance 실행 전에 identity와 네 단계 상태를 초기화한다. 이 초기 receipt에서는 아직 생성되지 않은 결과 파일을 완전성 판정 대상으로 삼지 않으므로 `evidenceCompleteness`는 `null`로 둔다. finalizer만 실행 결과와 prerequisite에 따라 완전성을 계산한다. finalizer가 받은 repository/workflow/job/event/run/runAttempt/runHeadSha/sourceHeadSha가 초기 identity와 다르면 receipt를 실패로 기록하고 non-zero로 종료한다. `success`와 `failure`는 그대로 기록하고, `cancelled`는 `failure`로 정규화해 raw 값과 함께 남긴다. 각 단계의 prerequisite는 `graph <- provenance`, `compile <- graph`, `test <- compile`이다. outcome이 `skipped`이고 prerequisite가 하나라도 `success`가 아니면 실행되지 않은 `not_run`으로 정규화한다. prerequisite가 모두 성공한 상태에서 현재 단계가 `skipped`이면 의도된 `skipped`로 남긴다. outcome 누락은 `not_run`, 미지원 outcome은 `failure`로 기록하고 finalizer가 non-zero로 종료한다. JUnit XML의 tests/failures/errors/skipped 합계는 step outcome과 별도 필드로 기록한다. XML이 없으면 JUnit 상태는 `not_run`, counts는 null이다. graph step이 prerequisite 미충족으로 실행되지 않은 경우 graph results/log가 없는 것은 정상 `not_run`이다. graph가 시작되었는데 results record나 예상 로그가 없으면 `evidenceCompleteness.complete=false`, `missingFiles`에 경로를 기록하고 finalizer를 실패시킨다. `complete=true`는 증거 파일이 모두 존재한다는 뜻이며 모든 check 통과를 뜻하지 않는다. `resolvedArtifactReceipt`에는 receipt 전체를 중복 삽입하지 않고 bundle 안의 상대 경로와 SHA-256만 기록한다.

```yaml
- name: Initialize JDBC fixture status
  env:
    EVIDENCE_DIR: ${{ runner.temp }}/consumer-fixture-evidence
    SOURCE_HEAD_SHA: ${{ github.event.pull_request.head.sha || github.sha }}
  run: |
    python3 consumer-fixtures/exposed-161-jdbc/scripts/consumer_fixture_status.py \
      --initialize --run-id "$GITHUB_RUN_ID" --run-attempt "$GITHUB_RUN_ATTEMPT" \
      --repository "$GITHUB_REPOSITORY" --workflow "$GITHUB_WORKFLOW" \
      --job "$GITHUB_JOB" --event "$GITHUB_EVENT_NAME" \
      --run-head-sha "$GITHUB_SHA" --source-head-sha "$SOURCE_HEAD_SHA" \
      --output "$EVIDENCE_DIR/status.json"
```

이 명령은 provenance보다 먼저 실행되는 workflow step에서 수행한다. 그 step, graph runner, finalizer, status upload가 동일한 `EVIDENCE_DIR: ${{ runner.temp }}/consumer-fixture-evidence`를 사용한다. `SOURCE_HEAD_SHA`는 PR 이벤트에서 `${{ github.event.pull_request.head.sha }}`, 그 외 이벤트에서 `${{ github.sha }}`로 설정한다. receipt에는 GitHub가 checkout 대상으로 준 `GITHUB_SHA`를 `runHeadSha`로, PR branch의 source commit을 `sourceHeadSha`로 각각 기록한다. PR workflow가 merge ref를 checkout하더라도 두 값을 하나로 가장하지 않는다.

Initialize step은 evidence directory를 만들고 checked-in `verification-metadata.xml`을 `EVIDENCE_DIR`에 복사한다. `test` step 다음에는 `if: always()` staging step이 build의 JUnit XML을 존재할 때만 `EVIDENCE_DIR/junit/`으로 복사한다. 복사 실패는 별도 실패로 기록하고 누락을 성공으로 취급하지 않는다.

- [ ] **Step 3: 기존 workflow steps에 고정 ID와 이름을 주고 초기화를 provenance 전으로 옮긴다.** `id: provenance`, `id: graph`, `id: compile`, `id: test`를 사용하고 표시 이름을 각각 `Verify upstream provenance`, `Verify published graph`, `Compile JDBC consumer`, `Test JDBC consumer`로 고정한다. `provenance`는 기존 검증기와 새 manifest의 preflight를 실행한다. 그 뒤 `graph` runner는 먼저 `assertPublishedGraph --refresh-dependencies --dependency-verification=strict`를 딱 한 번 실행해 선택 artifact를 검증하고 Gradle cache와 JAR receipt를 채운다. 이 명령은 checked-in `verification-metadata.xml`만 읽고 `--write-verification-metadata`를 사용하지 않는다. 성공 뒤 `verify_upstream_provenance.py --verify-resolved`가 `verification-metadata.xml`과 Gradle receipt의 exact filename/SHA-256/configured artifact URL을 manifest에 대조하고 `maven-metadata.xml`을 다시 읽는다. Python fetcher는 redirect chain의 모든 hop을 검사해 승인 정책과 다른 hop을 실패 처리한다. 저장소 설정 검사로 Central Snapshots URL, `exclusiveContent` group filter, 해당 group에 대한 추가 저장소 부재를 확인한다. `repository-contract`는 별도 local repository만 쓰므로 online resolution에 독립적으로 실행한다. `dependencies --configuration testRuntimeClasspath`, JetBrains `org.jetbrains.exposed:exposed-dao` insight, Bluetape `bluetape4k-exposed-r2dbc-dao` insight는 온라인 graph와 postflight가 모두 성공한 경우에만 동일한 `GRADLE_USER_HOME` cache를 `--offline`으로 실행한다. 선행 단계가 실패·timeout·취소되면 이 세 check는 `not_run`으로 남겨 부분 cache를 증거처럼 사용하지 않는다. 한 번의 online resolution과 postflight metadata 확인 뒤에는 추가 Gradle refresh가 없다. 모든 Gradle graph 명령은 `--dependency-verification=strict`를 사용한다. 성공 전제가 없는 graph closure를 얻으려고 strict mode를 끄지 않는다. status artifact에는 `runHeadSha`, `sourceHeadSha`, `github.run_attempt`를 모두 쓴다. 모든 HTTP 요청은 30초, 전체 provenance는 10분, 개별 Gradle subprocess는 10분, job은 30분으로 제한한다. timeout 시 subprocess process group을 종료하고 check를 failure로 기록하며, job 강제 종료로 artifact가 없으면 `artifact unavailable`로 남긴다.

기존 step의 이름은 그대로 두고 `id`만 각각 `provenance`, `graph`, `compile`, `test`로 고정한다. provenance 전에 실행하는 초기화 step도 `EVIDENCE_DIR`와 `SOURCE_HEAD_SHA`를 같은 값으로 설정한다.

`graph` step outcome 하나는 여섯 check의 aggregate result다. graph runner는 시작 시 여섯 check를 `not_run`으로 초기화한 results 파일을 만들고 각 command 완료 뒤 exit code/state를 원자적으로 갱신한다. `--results-path`, `--resolved-receipt-path`, `--log-dir`, `--junit-root`의 정규화된 절대 경로를 하나의 evidence directory에서 계산해 runner와 finalizer에 명시적으로 전달한다. finalizer는 runner가 실제 쓴 동일한 `--resolved-receipt-path`를 받아야 하며 다른 기본 경로를 추측하지 않는다. stdout/stderr는 `graph-logs/<check>.log`에 분리하고 check별 1 MiB 및 전체 bundle 16 MiB를 넘으면 해당 check와 aggregate를 실패시킨다. 온라인 graph resolution이나 postflight가 실패하면 해당 단계와 그 세 dependent check를 `not_run`으로 기록하고, 독립적인 `repository-contract`만 실행한다. 다른 check 실패 뒤에도 prerequisite를 충족한 독립 check는 시도한다. 각 log, results, receipt 및 JUnit을 임시 파일에 기록해 성공적으로 닫은 뒤 atomic rename한다. online graph resolution이 성공했는데 normalized receipt가 없거나 불완전하면 finalizer가 `evidenceCompleteness.complete=false`로 남기고 job을 실패시킨다. resolution이 prerequisite failure로 실행되지 않았다면 receipt 부재는 예상된 상태로 기록한다. status finalizer는 여섯 check record와 모든 expected artifact 경로를 확인해 `graphChecks` 및 `evidenceCompleteness`를 기록한다. check 실패와 evidence 누락을 서로 다른 상태로 보존한다. 하나의 필수 artifact bundle에 `status.json`, graph results/logs, normalized receipt, raw receipt, checked-in verification metadata, JUnit XML과 file hashes를 포함한다. status는 receipt 전체를 복제하지 않고 상대 경로와 digest를 참조한다.

```yaml
- name: Verify published JDBC graph
  id: graph
  env:
    FIXTURE: consumer-fixtures/exposed-161-jdbc
    EVIDENCE_DIR: ${{ runner.temp }}/consumer-fixture-evidence
  run: |
    python3 "$FIXTURE/scripts/run_consumer_graph_checks.py" \
      --gradle ./gradlew --fixture "$FIXTURE" \
      --results-path "$EVIDENCE_DIR/graph-results.json" \
      --resolved-receipt-path "$EVIDENCE_DIR/verified-snapshot-artifacts.json" \
      --log-dir "$EVIDENCE_DIR/graph-logs" \
      --command-timeout-seconds 600 --max-log-bytes 1048576 \
      --max-evidence-bytes 16777216
```

`run_consumer_graph_checks.py`는 Gradle raw receipt `"$FIXTURE/build/verification/resolved-snapshot-artifacts.json"`를 provenance postflight에 전달하고 normalized receipt를 runner의 `--resolved-receipt-path`에만 쓴다. Workflow는 checked-in verification metadata를 `"$EVIDENCE_DIR/verification-metadata.xml"`로 복사한다. `test` step이 끝난 뒤 JUnit XML이 생성되었을 때만 `"$FIXTURE/build/test-results/test/"`의 내용을 `"$EVIDENCE_DIR/junit/"`에 복사한다. Finalizer는 이 staging 경로를 읽어 bundle의 상대 경로와 digest를 기록하며 원본 build path를 추측하지 않는다.

- [ ] **Step 4: outcome mapping, finalizer와 필수 evidence bundle을 추가한다.** `steps.provenance.outcome` 등 GitHub 값을 `env`로 직접 전달한다. manifest `identity`에는 `github.repository`, `github.workflow`, `github.job`, `github.run_id`, `github.run_attempt`, `github.event_name`, 실행 `github.sha`와 PR source head SHA를 각각 기록한다. PR source head는 `github.event.pull_request.head.sha`, 그 외에는 `github.sha`다. artifact name은 run, attempt, workflow SHA, source head가 구별되는 값으로 만들고 retention은 14일로 고정한다. 필수 bundle에는 `status.json`, `graph-results.json`, bounded graph logs, raw/normalized receipt, checked-in verification metadata와 JUnit XML을 포함한다. status는 receipt 전체를 중복 저장하지 않고 bundle 내 상대 경로와 SHA-256을 기록한다. finalizer와 upload는 `if: always()`이며 `if-no-files-found: error`를 유지한다. `actions/upload-artifact`는 공식 저장소의 검증된 full 40-character commit SHA로 pin한다. 현재 plan 작성 시 확인한 `v7` commit은 `cf430e030ddbb5b0abf93d22962f4752f3646cd9`; 구현 때 tag 및 commit을 다시 확인한다. 업로드 대상 파일은 allowlist 경로만 지정해 runner의 다른 파일을 포함하지 않는다. 기존 provenance/compile/test 로그와 XML upload는 `if-no-files-found: warn`으로 바꿔 본래 Gradle 실패가 upload 오류로 가려지지 않게 한다. `ci-status.needs`에서 `consumer-fixture-jdbc`를 제거하지 않는다.

```yaml
- name: Finalize JDBC fixture status
  if: always()
  env:
    FIXTURE: consumer-fixtures/exposed-161-jdbc
    EVIDENCE_DIR: ${{ runner.temp }}/consumer-fixture-evidence
    SOURCE_HEAD_SHA: ${{ github.event.pull_request.head.sha || github.sha }}
    PROVENANCE_OUTCOME: ${{ steps.provenance.outcome }}
    GRAPH_OUTCOME: ${{ steps.graph.outcome }}
    COMPILE_OUTCOME: ${{ steps.compile.outcome }}
    TEST_OUTCOME: ${{ steps.test.outcome }}
  run: |
    python3 "$FIXTURE/scripts/consumer_fixture_status.py" \
      --finalize --run-id "$GITHUB_RUN_ID" --run-attempt "$GITHUB_RUN_ATTEMPT" \
      --provenance-outcome "$PROVENANCE_OUTCOME" \
      --graph-outcome "$GRAPH_OUTCOME" \
      --compile-outcome "$COMPILE_OUTCOME" \
      --test-outcome "$TEST_OUTCOME" \
      --repository "$GITHUB_REPOSITORY" --workflow "$GITHUB_WORKFLOW" \
      --job "$GITHUB_JOB" --event "$GITHUB_EVENT_NAME" \
      --run-head-sha "$GITHUB_SHA" --source-head-sha "$SOURCE_HEAD_SHA" \
      --graph-results "$EVIDENCE_DIR/graph-results.json" \
      --resolved-artifact-receipt "$EVIDENCE_DIR/verified-snapshot-artifacts.json" \
      --log-dir "$EVIDENCE_DIR/graph-logs" \
      --junit-root "$EVIDENCE_DIR/junit" \
      --output "$EVIDENCE_DIR/status.json"
```

```yaml
- name: Upload status manifest
  if: always()
  env:
    EVIDENCE_DIR: ${{ runner.temp }}/consumer-fixture-evidence
    SOURCE_HEAD_SHA: ${{ github.event.pull_request.head.sha || github.sha }}
  uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
  with:
    name: consumer-fixture-${{ github.run_id }}-${{ github.run_attempt }}-${{ github.sha }}-${{ env.SOURCE_HEAD_SHA }}-jdbc-evidence
    path: |
      ${{ env.EVIDENCE_DIR }}/status.json
      ${{ env.EVIDENCE_DIR }}/graph-results.json
      ${{ env.EVIDENCE_DIR }}/graph-logs/**
      ${{ env.EVIDENCE_DIR }}/resolved-snapshot-artifacts.json
      ${{ env.EVIDENCE_DIR }}/verified-snapshot-artifacts.json
      ${{ env.EVIDENCE_DIR }}/verification-metadata.xml
      ${{ env.EVIDENCE_DIR }}/junit/**
    if-no-files-found: error
    retention-days: 14
```

receipt 보장은 초기화 step이 성공한 뒤 runner가 finalizer와 upload를 실행할 수 있는 동안이다. 그 경우 finalizer는 raw `cancelled`와 정규화한 `failure`를 기록한다. 초기화 전 취소나 GitHub의 강제 runner 종료로 finalizer/upload가 실행되지 않으면 status artifact가 없을 수 있다. 이를 `not_run` receipt로 추정하지 않고 `artifact unavailable`로 보고한다. 보장 가능한 범위에서 finalizer와 status upload는 `if: always()`로 실행하며, manifest 업로드는 `if-no-files-found: error`를 유지한다.

최종 PR/CI delivery 단계에서는 exact run attempt의 API 결과, job/step 결과, run에 연결된 PR source head, artifact metadata, bundle hash를 각각 대조한다. GitHub의 [run attempt API](https://docs.github.com/en/rest/actions/workflow-runs#get-a-workflow-run-attempt)에서 repository, workflow path, event, run head SHA, attempt와 해당 PR의 source head를 읽고, [attempt별 jobs API](https://docs.github.com/en/rest/actions/workflow-jobs#list-jobs-for-a-workflow-run-attempt)에서 `consumer-fixture-jdbc` job과 필요한 step 결과를 확인한다. [workflow run artifacts API](https://docs.github.com/en/rest/actions/artifacts#list-workflow-run-artifacts)에서 run ID와 artifact 이름에 run attempt가 일치하는 bundle 하나만 고른다. 다운로드한 파일은 untrusted input으로 취급해 실행하지 않고, artifact metadata와 각 파일 hash를 확인한 뒤 JSON/JUnit/log schema를 독립적으로 파싱한다. 이 read-back은 별도 trusted default-branch verifier issue가 배포되기 전에는 diagnostic evidence이며 required check 또는 보안 attestation이 아니다. 현재 계획은 push와 PR 생성을 허가하지 않는다.

```bash
gh api "repos/bluetape4k/exposed-workshop/actions/runs/$RUN_ID/attempts/$RUN_ATTEMPT" \
  > "$EVIDENCE_DIR/attempt.json"
jq -e --argjson run "$RUN_ID" --argjson attempt "$RUN_ATTEMPT" \
  --argjson pr "$PR_NUMBER" \
  '.id == $run and .run_attempt == $attempt and .event == "pull_request" and
   .repository.full_name == "bluetape4k/exposed-workshop" and
   (.path | startswith(".github/workflows/ci.yml@")) and
   ([.pull_requests[] | select(.number == $pr)] | length == 1)' \
  "$EVIDENCE_DIR/attempt.json"
EXPECTED_RUN_HEAD_SHA="$(jq -r '.head_sha' "$EVIDENCE_DIR/attempt.json")"
EXPECTED_SOURCE_HEAD_SHA="$(jq -r --argjson pr "$PR_NUMBER" \
  '[.pull_requests[] | select(.number == $pr)][0].head.sha' \
  "$EVIDENCE_DIR/attempt.json")"
gh api --paginate --jq '.jobs[]' \
  "repos/bluetape4k/exposed-workshop/actions/runs/$RUN_ID/attempts/$RUN_ATTEMPT/jobs?per_page=100" \
  > "$EVIDENCE_DIR/jobs.ndjson"
jq -se --arg runHeadSha "$EXPECTED_RUN_HEAD_SHA" '
  [.[] | select(.name == "consumer-fixture-jdbc")] as $jobs |
  ($jobs | length) == 1 and
  ($jobs[0].head_sha == $runHeadSha and
   $jobs[0].status == "completed" and $jobs[0].conclusion == "success") and
  ([$jobs[0].steps[] |
    select(.name == "Verify upstream provenance" or
           .name == "Verify published graph" or
           .name == "Compile JDBC consumer" or
           .name == "Test JDBC consumer")] as $steps |
   ($steps | length) == 4 and all($steps[]; .conclusion == "success"))' \
  "$EVIDENCE_DIR/jobs.ndjson"
ARTIFACT_NAME="consumer-fixture-${RUN_ID}-${RUN_ATTEMPT}-${EXPECTED_RUN_HEAD_SHA}-${EXPECTED_SOURCE_HEAD_SHA}-jdbc-evidence"
gh api "repos/bluetape4k/exposed-workshop/actions/runs/$RUN_ID/artifacts?per_page=100&name=$ARTIFACT_NAME" \
  > "$EVIDENCE_DIR/artifacts.json"
jq -e --arg name "$ARTIFACT_NAME" --arg run "$RUN_ID" \
  '.total_count == 1 and .artifacts[0].name == $name and
   (.artifacts[0].workflow_run.id | tostring) == $run and
   .artifacts[0].expired == false and .artifacts[0].size_in_bytes <= 33554432' \
  "$EVIDENCE_DIR/artifacts.json"
gh run download "$RUN_ID" --repo bluetape4k/exposed-workshop \
  --name "$ARTIFACT_NAME" \
  --dir "$EVIDENCE_DIR/downloaded"
jq -e '.resolvedArtifactReceipt.path == "verified-snapshot-artifacts.json" and
       (.resolvedArtifactReceipt.sha256 | test("^[0-9a-f]{64}$"))' \
  "$EVIDENCE_DIR/downloaded/status.json"
EXPECTED_RECEIPT_SHA="$(jq -r '.resolvedArtifactReceipt.sha256' \
  "$EVIDENCE_DIR/downloaded/status.json")"
ACTUAL_RECEIPT_SHA="$(shasum -a 256 \
  "$EVIDENCE_DIR/downloaded/verified-snapshot-artifacts.json" | cut -d ' ' -f 1)"
test "$ACTUAL_RECEIPT_SHA" = "$EXPECTED_RECEIPT_SHA"
python3 scripts/verify_consumer_evidence_bundle.py \
  --root "$EVIDENCE_DIR/downloaded" --max-bytes 16777216 \
  --allowlist status.json graph-results.json graph-logs \
    resolved-snapshot-artifacts.json verified-snapshot-artifacts.json \
    verification-metadata.xml junit
jq -e --arg runHeadSha "$EXPECTED_RUN_HEAD_SHA" \
  --arg sourceHeadSha "$EXPECTED_SOURCE_HEAD_SHA" \
  --arg repo "bluetape4k/exposed-workshop" \
  --arg workflow "CI" --arg job "consumer-fixture-jdbc" \
  --arg run "$RUN_ID" --arg attempt "$RUN_ATTEMPT" \
  '.identity.event == "pull_request" and .identity.runHeadSha == $runHeadSha and
   .identity.sourceHeadSha == $sourceHeadSha and
   .identity.repository == $repo and
   .identity.workflow == $workflow and .identity.job == $job and
   .identity.runId == $run and (.identity.runAttempt|tostring) == $attempt and
   .evidenceCompleteness.complete == true and
   .steps.provenance.state == "success" and
   .steps.graph.state == "success" and
   .steps.compile.state == "success" and .steps.test.state == "success" and
   (.graphChecks | map(.id) | sort) ==
     ["dependency-report", "exposed-dao-insight", "provenance-postflight",
      "published-graph-online", "r2dbc-dao-insight", "repository-contract"] and
   (.graphChecks | all(.[];
     .state == "success" and .exitCode == 0 and
     (.logPath | type == "string" and length > 0))) and
   (.junit.tests > .junit.skipped and
    .junit.failures == 0 and .junit.errors == 0) and
   .resolvedArtifactReceipt.path == "verified-snapshot-artifacts.json" and
   (.resolvedArtifactReceipt.sha256 | test("^[0-9a-f]{64}$")) and
   (.graphChecks | all(.[];
     .logPath as $p | .logSha256 as $h |
     ($p | type == "string" and startswith("graph-logs/")) and
     ($h | type == "string" and test("^[0-9a-f]{64}$")))) and
   (.graphChecks | all(.[]; .state == "success" and .exitCode == 0))' \
  "$EVIDENCE_DIR/downloaded/status.json"
jq -e '
   .schemaVersion == 1 and
   (.artifacts |
     type == "array" and length > 0 and
     all(.[];
       has("classifier") and
       (.group | type == "string" and length > 0) and
       (.artifact | type == "string" and length > 0) and
       (.baseVersion | type == "string" and length > 0) and
       (.extension == "pom" or .extension == "module" or .extension == "jar") and
       (.uniqueValue | type == "string" and length > 0) and
       (.fileName | type == "string" and length > 0) and
       (.configuredRepositoryUrl | type == "string" and length > 0) and
       (.configuredArtifactUrl | type == "string" and length > 0) and
       (.expectedPath | type == "string" and startswith("/repository/maven-snapshots/")) and
       (. as $artifact | .redirectChain | type == "array" and length > 0 and
         all(.[]; .scheme == "https" and .host == "central.sonatype.com" and
           .path == $artifact.expectedPath)) and
       (.sha256 | type == "string" and test("^[0-9a-f]{64}$"))))' \
  "$EVIDENCE_DIR/downloaded/verified-snapshot-artifacts.json"
```

- [ ] **Step 5: workflow와 generator를 검증한다.**

```bash
python3 consumer-fixtures/exposed-161-jdbc/scripts/consumer_fixture_status.py --self-test
python3 consumer-fixtures/exposed-161-jdbc/scripts/run_consumer_graph_checks.py --self-test
actionlint .github/workflows/ci.yml
git diff --check
```

예상 결과: status self-test와 workflow lint가 통과하고, 각 upload 정책과 `run_attempt` 이름을 diff에서 확인할 수 있다.

## Task 4: workshop README에 backend 선택 경계 설명

**Files:**
- Modify: `03-exposed-basic/exposed-dao-example/README.md`
- Modify: `03-exposed-basic/exposed-dao-example/README.ko.md`
- Create: `scripts/verify_workshop_backend_readme_parity.py`

- [ ] **Step 1: 동기·suspend JDBC 예제가 이미 검증하는 사실을 고정한다.** `ExposedDaoExample`의 조회/update와 `ExposedDaoSuspendedExample`/`Schema.withSuspendedCityUsers`의 `JdbcTransaction` receiver를 다시 확인한다. 코루틴 사용만으로 R2DBC라고 설명하지 않는다.

- [ ] **Step 2: 두 README의 같은 위치에 backend 선택 표를 추가한다.** 표 앞뒤에 `<!-- BACKEND-CHOICE-TABLE:START -->`와 `<!-- BACKEND-CHOICE-TABLE:END -->` marker를 각각 두고 JDBC 열은 `DataSource`/JDBC `Database`, `transaction { }`, `IntEntity`/`IntEntityClass`, 기존 `newSuspendedTransaction`이 여전히 JDBC임을 적는다. R2DBC 열은 caller-owned `ConnectionFactory`/`R2dbcDatabase`, `suspendTransaction`/`withTransaction`, `bluetape4k-exposed-r2dbc-dao`, `ExperimentalR2dbcDaoApi` opt-in을 연결한다. production 문서의 `exposed/r2dbc/README.md`와 `exposed/r2dbc-dao/README.md`, 그리고 [#1004](https://github.com/bluetape4k/bluetape4k-exposed/issues/1004)를 링크한다.

- [ ] **Step 3: 재현 가능한 locale parity 검사를 추가한다.** `verify_workshop_backend_readme_parity.py`는 두 README에 marker가 각각 1회 존재하는지 확인하고, marker 안에 필요한 backend/API 식별자가 있는지, 외부 Markdown link target 집합이 같은지 비교한다. 두 README의 실행 명령 parity도 확인한다. 각 fenced `bash`/`sh`/`shell` block에서 명령 행을 추출해 공백과 `\\` line continuation만 정규화하고 prose 주석은 제외한 ordered command list를 비교한다. 명령 수·순서·인자 차이는 실패시킨다. `--self-test`는 marker 누락, API 식별자 누락, link target 불일치, 명령 argument 변경을 각각 주입해 거부해야 한다. 새 다이어그램이나 예제 모듈은 만들지 않는다.

## Task 5: 통합 검증 및 구현 closeout

**Files:** 위 task에서 변경한 파일만 포함한다.

- [ ] **Step 1: provenance와 Python 회귀를 fresh 상태에서 실행한다.**

```bash
python3 -m unittest discover \
  -s consumer-fixtures/exposed-161-jdbc/scripts \
  -p test_upstream_provenance.py
python3 -m unittest scripts.test_consumer_evidence_bundle
python3 scripts/verify_consumer_evidence_bundle.py --self-test
python3 consumer-fixtures/exposed-161-jdbc/scripts/verify_upstream_provenance.py
python3 consumer-fixtures/exposed-161-jdbc/scripts/verify_consumer_repository_contract.py
python3 consumer-fixtures/exposed-161-jdbc/scripts/consumer_fixture_status.py --self-test
python3 consumer-fixtures/exposed-161-jdbc/scripts/run_consumer_graph_checks.py --self-test
```

예상 결과: 로컬 failure-path 테스트는 네트워크 없이 통과하고, 실제 provenance는 현재 metadata·allowlist·승인된 전체 dependency closure·독립 출처 signer trust·정확한 bytes의 서명·모든 redirect hop·sidecar를 검증한다. 사전 검사 뒤 개발 버전 metadata가 바뀌면 candidate verification metadata는 폐기된다.

- [ ] **Step 2: standalone published fixture를 전체 경로로 실행한다.**

```bash
./gradlew -p consumer-fixtures/exposed-161-jdbc dependencies \
  --configuration testRuntimeClasspath --offline \
  --dependency-verification=strict --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc assertPublishedGraph \
  --offline --dependency-verification=strict \
  --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc compileTestKotlin \
  --offline --dependency-verification=strict \
  --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc cleanTest test \
  --offline --dependency-verification=strict \
  --no-daemon --no-configuration-cache
```

예상 결과: Exposed 1.6.1과 Bluetape `2.2.0-SNAPSHOT` positive coordinates가 일치하고, 모든 금지 좌표 및 local project component가 없으며 JUnit XML에 consumer test 실행 수가 기록된다.

- [ ] **Step 3: 기존 JDBC DAO 예제와 workflow를 확인한다.**

```bash
./gradlew :exposed-dao-example:test -PuseFastDB=true --no-daemon --no-configuration-cache
actionlint .github/workflows/ci.yml
```

예상 결과: 기존 H2 DAO 예제가 통과하고 `consumer-fixture-jdbc`가 하나의 기존 job으로 유지된다. Testcontainers, Nightly, Kover 변경은 없다.

- [ ] **Step 4: 문서·diff·범위 검사를 마친다.** 두 README의 표 marker, API 식별자, 외부 link target과 ordered command parity를 script self-test와 실제 검사로 확인한다. 한국어 prose는 `bluetape-writer` naturalness/terminology checklist로 수동 검토하고 clinic-specific `clinic-appointment` audit ruleset은 workshop README에 실행하지 않는다. `git diff --check`와 변경 경로 검사를 통과시킨다. root catalog, production repo, R2DBC workshop, 신규 module 파일이 diff에 없어야 한다. 새 trusted verifier workflow는 별도 이슈의 선행 조건이므로 이 issue의 변경 파일로 추가하지 않는다.

```bash
python3 scripts/verify_workshop_backend_readme_parity.py --self-test
python3 scripts/verify_workshop_backend_readme_parity.py \
  --english 03-exposed-basic/exposed-dao-example/README.md \
  --korean 03-exposed-basic/exposed-dao-example/README.ko.md
git diff --check
git status --short
```

구현 계획 승인 후 실행되는 task들이므로 현재는 어떠한 코드/README/workflow도 수정하거나 검증 명령을 실행하지 않는다. PR 생성·push·merge는 이 계획에 포함하지 않는다.

## 위험 예측 및 복구

| 위험 | 신호 | 예방·대응 | 되돌림/재검증 |
|---|---|---|---|
| 개발 버전 메타데이터가 manifest보다 새로워짐 | unique value mismatch | preflight에서 조기 실패. 새 POM/module/JAR bytes의 `.sha256`와 정확한 bytes의 pinned detached signature를 검증한 뒤 manifest와 strict metadata를 함께 갱신한다. | 고유 버전 manifest/verification metadata/fixture dependency를 한 단위로 되돌린다. strict mode를 끄지 않는다. |
| provenance 조회와 Gradle resolution 사이에 개발 버전 정보가 바뀜 | post-resolution metadata value 또는 candidate SHA가 preflight와 다름 | unique metadata를 resolution 뒤 재조회하고 candidate verification metadata를 allowlist/전체 closure/manifest와 대조한다. 다르면 candidate를 폐기한다. | preflight 결과를 다시 만들고 exact metadata·artifact 증거로 재검증한다. checked-in verification metadata는 검증된 same-filesystem temp와 atomic replace 전까지 바꾸지 않고, 뒤 단계 실패 시 backup을 atomic restore한다. |
| upstream이 새 dependency edge 또는 승인하지 않은 signer를 추가함 | baseline closure에 없는 G:A:V/edge, signature 검증 실패, primary/subkey 불일치 | 전체 선택 closure 및 edge를 baseline과 비교한다. allowlist·closure·trust를 자동 수정하지 않고 독립 출처와 선택 이유가 검토된 변경만 허용한다. | 출처를 확인할 수 없거나 잘못된 payload/signature이면 중단하고 candidate/manifest 갱신을 버린다. |
| 기존 H2/Kotlin plugin provenance 계약이 candidate 갱신으로 바뀜 | H2 2.5.250 POM/JAR 또는 Kotlin marker의 기존 verification entry 삭제·변경, H2 `.module`이 새 검증 대상으로 잘못 추가됨 | H2/Kotlin marker의 승인된 SHA-1+PGP fallback을 보존하고 게시되지 않은 H2 `.module`은 요구하지 않는다. candidate에서 기존 비-Bluetape verification entry 변경은 실패로 처리한다. | 기존 `verification-metadata.xml`로 되돌리고 provenance script 및 strict fixture를 다시 검증한다. |
| Bluetape artifact의 저장소 경계 또는 HTTP 응답 출처가 달라짐 | 설정 URL/group filter 불일치 또는 redirect chain의 허용되지 않은 hop | 단일 Central Snapshots repository와 두 Bluetape group의 `exclusiveContent`를 계약 검사한다. redirect가 불가피하면 모든 hop의 scheme/host/path/개수를 검사한다. 모든 project/component identity를 fail-closed로 확인한다. | settings, provenance verifier, graph assertion을 함께 되돌리고 기대 URL·source 증거를 새로 검증한다. |
| test 단계 성공으로 보였지만 XML/실행 결과가 없음 | status receipt의 JUnit `not_run`, null counts | finalizer가 status receipt를 남기고, 성공 outcome에 XML이 없으면 CI job을 실패시킨다. 필수 evidence bundle에 status, graph outputs, logs, receipts와 JUnit을 함께 업로드한다. | finalizer/upload 변경을 분리해 원인 수정 후 각 `run_attempt`를 비교한다. |
| graph 명령이 중간 실패해 후속 boundary 증거가 빠짐 | `graph-results.json`에 결과/로그가 없거나 `evidenceCompleteness.complete=false` | runner와 finalizer가 같은 명시적 absolute path를 받는다. receipt/results/log/JUnit은 atomic write 후 manifest에 path/hash를 기록한다. 실패 뒤 dependent check는 `not_run`, 독립 `repository-contract`만 실행한다. | 새 run attempt로 재실행하고 path/hash/read-back을 비교한다. cache-dependent check는 온라인 resolution과 postflight 성공 뒤에만 실행한다. |
| PR workflow가 자체 status/log를 바꿔 성공처럼 기록함 | artifact status와 GitHub API run/job identity 또는 raw files 불일치 | status JSON은 PR workflow가 만들기 때문에 diagnostic-only로 분류한다. trusted default-branch verifier가 별도 issue/PR로 배포되기 전에는 해당 artifact를 보안 attestation/required check로 사용하지 않는다. | trusted workflow가 없는 상태에서는 CI 경계 보증을 주장하지 않고, 선행 issue에서 trusted check를 활성화한다. |
| verifier/Gradle/log 생성이 지연되거나 evidence가 커짐 | timeout, request/byte cap 초과, log truncate | 요청 30초, provenance 10분, Gradle subprocess 10분, job 30분, 각 log 1 MiB, evidence bundle 16 MiB 제한을 강제한다. 초과를 check failure로 기록하며 성공처럼 잘라 저장하지 않는다. | 로그에는 제한 원인과 마지막 정상 단계만 남기고, 비밀 출력 없이 새 attempt를 수행한다. |
| workflow 취소로 receipt를 만들지 못함 | exact run의 required status artifact가 없음 | 초기화 후 runner가 살아 있으면 `always()` finalizer/upload를 시도한다. hard cancellation으로 artifact가 없으면 `artifact unavailable`로 판단하고 `not_run` 상태를 추정하지 않는다. | 실패 run을 성공으로 간주하지 않고, 새 run attempt의 exact-head artifact를 다시 읽는다. |
| 코루틴 DAO 예제가 R2DBC로 오분류됨 | README에서 `newSuspendedTransaction`을 R2DBC라고 기술 | source의 `JdbcTransaction` receiver를 근거로 JDBC 열에 둔다. R2DBC 용어는 `ConnectionFactory`와 별도 artifact/opt-in에만 연결한다. | README 표를 양 locale 함께 되돌리고 source 기반 parity 검사를 반복한다. |

runtime/query benchmark는 production behavior를 바꾸지 않으므로 N/A지만 CI 검증 비용은 측정한다. provenance는 HTTP request 수와 metadata/artifact bytes, verifier 시간, closure node/edge 수를 기록한다. graph 단계는 Gradle subprocess/job 시간과 측정 가능한 peak RSS, log/evidence byte 수를 기록한다. 구현 시 실제 승인 closure와 현재 fixture의 관측치를 baseline으로 남기고 위 상한을 만족하는지 확인한다. candidate 생성 및 CI마다 `--refresh-dependencies`는 online resolution 한 번에만 사용하고, 같은 `GRADLE_USER_HOME`을 공유하는 dependent graph/compile/test 명령은 선행 성공 뒤 `--offline`으로 실행한다. preflight/postflight의 metadata 재조회는 drift 증거에 필요한 요청이며 호출·byte budget 안에 포함한다. 측정 불가 항목은 N/A로 숨기지 않고 명시한다.

## 승인된 설계의 완료 기준 추적

| 설계 완료 기준 | 실행 task |
|---|---|
| 영어·한국어 README가 JDBC Entity query/update와 R2DBC artifact/API 선택을 구분하고 `newSuspendedTransaction`을 JDBC로 설명 | Task 4, Task 5 Step 4 |
| published fixture가 Exposed 1.6.1과 Exposed BOM/DAO `2.2.0-SNAPSHOT`을 사용하고 `Entity.idValue`를 컴파일·실행 | Task 2 Steps 1–3, 6–7; Task 5 Step 2 |
| graph가 R2DBC DAO/driver, subproject/included-build root, file/flatDir/unknown component를 배제하고 전체 선택 closure를 검사 | Task 2 Steps 4–7; Task 5 Step 2 |
| unique metadata, Bluetape allowlist, 전체 G:A:V edge closure, 정확한 artifact bytes의 signer signature, redirect chain, sidecar SHA-256, post-resolution drift, Gradle strict checksum을 검증 | Task 1; Task 2 Step 6; Task 5 Step 1–2 |
| CI가 명시적 artifact path, bounded results/logs, run/head identity, 여섯 graph check, exact filename/configured URL/redirect chain/SHA receipt, compile/test outcome과 JUnit counts를 기록 | Task 3; Task 5 Step 1; trusted exact-head attestation은 별도 default-branch verifier 이슈/PR 배포 전까지 diagnostic-only |
| README 링크·API·ordered command parity 및 한국어 자연성 검토와 전체 변경 범위가 맞음 | Task 4 Step 3; Task 5 Step 4 |

## Step 3 — 구현 계획 작성 결과

- **Action:** 승인된 #283 설계를 현재 source/CI와 대조해 dependency 순서, 정확한 파일, TDD, 위험, 복구, 검증 명령이 포함된 실행 계획으로 기록한다.
- **Expected DoD:** 각 설계 기준이 task/명령에 연결되고 `SPW-01`–`SPW-05`를 완료한다. 여섯 리뷰 관점(Security, Performance, Stability/Ops, Developer/API, Build/CI, User/Caller)의 P0/P1 지적은 계획에 반영하거나 별도 이슈 선행 조건으로 명시한다. 중단된 Developer/API와 Build/CI lane은 같은 model routing으로 재시도된 뒤에도 terminal 상태이므로, 독립 pass로 가장하지 않고 최종 exact-head 인라인 fallback 보고서를 남긴다. 계획·교훈·보고서를 로컬 커밋하며 implementation/CI/PR/push/merge는 별도 권한 전까지 수행하지 않는다.
- **Plan review:** 사용자 승인 전에 구현을 시작하지 않는다.
- **Step DoD:** 계획 문서의 여섯 관점 리뷰와 로컬 커밋이 끝나면 완료한다. 구현은 사용자의 별도 승인을 받은 뒤 시작한다.
