# Issue #280 JDBC 게시 좌표 fixture 증거

## 범위

- 대상: `consumer-fixtures/exposed-161-jdbc/`
- 저장소: `https://repo.maven.apache.org/maven2` 단일 Maven Central 저장소
- 직접 선언: Exposed BOM/core/crypt/dao/json/jdbc `1.6.1`, H2 `2.5.250`
- 금지 경로: `mavenLocal()`, `project(...)`, `includeBuild`, dependency substitution, R2DBC 좌표

## TDD 실행

placeholder 테스트를 먼저 실행했을 때 다음 RED를 확인했다.

```text
./gradlew -p consumer-fixtures/exposed-161-jdbc compileTestKotlin test \
  --no-daemon --no-configuration-cache
1 test completed, 1 failed
java.lang.IllegalStateException at Exposed161JdbcConsumerTest.kt:27
BUILD FAILED
```

이후 H2 DAO Entity 생성, JSON read/write 및 parameter binding, BCrypt Hasher의
`matches`/encoded-value 계약을 구현했다. DAO 리플렉션이 외부 소비자 타입을
생성할 수 있도록 Table/Entity 타입은 공개 타입으로 두었다.

최종 targeted 실행 결과:

```text
./gradlew -p consumer-fixtures/exposed-161-jdbc compileTestKotlin test \
  --no-daemon --no-configuration-cache
BUILD SUCCESSFUL
```

## Published graph 검증

다음 명령은 모두 exit `0`이다.

```text
./gradlew -p consumer-fixtures/exposed-161-jdbc dependencies \
  --configuration testRuntimeClasspath --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc dependencyInsight \
  --dependency org.jetbrains.exposed --configuration testRuntimeClasspath \
  --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc compileTestKotlin test \
  --no-daemon --no-configuration-cache
./gradlew -p consumer-fixtures/exposed-161-jdbc assertPublishedGraph \
  --no-daemon --no-configuration-cache
```

`assertPublishedGraph`가 다음 직접 좌표를 정확히 선택했으며, R2DBC 좌표와
로컬 workshop artifact가 없음을 확인했다.

```text
org.jetbrains.exposed:exposed-core:1.6.1
org.jetbrains.exposed:exposed-crypt:1.6.1
org.jetbrains.exposed:exposed-dao:1.6.1
org.jetbrains.exposed:exposed-json:1.6.1
org.jetbrains.exposed:exposed-jdbc:1.6.1
com.h2database:h2:2.5.250
PUBLISHED_GRAPH_OK
```

## Verification metadata 및 승인된 fallback provenance

Gradle `--write-verification-metadata sha256`로
`consumer-fixtures/exposed-161-jdbc/gradle/verification-metadata.xml`을
생성하고 strict 실행으로 재검증했다. Maven Central의 직접 artifact checksum
availability를 확인한 결과는 다음과 같다.

| 좌표 | POM `.sha256` | JAR `.sha256` | `.module.sha256` |
|---|---:|---:|---:|
| Exposed BOM `1.6.1` | 200 | 404 (JAR 없음) | 200 |
| Exposed core/crypt/dao/json/jdbc `1.6.1` | 200 | 200 | 200 |
| H2 `2.5.250` | 404 | **404** | 404 |

H2 `2.5.250` JAR/POM과 Kotlin JVM 및 serialization plugin marker POM은
`.sha256`가 없으므로 사용자 승인 fallback을 적용했다. 다음 스크립트는
version-controlled metadata의 SHA-256 값, Maven Central `.sha1` sidecar,
pinned PGP fingerprint의 `.asc` 서명을 모두 확인한다.

```text
python3 consumer-fixtures/exposed-161-jdbc/scripts/verify_upstream_provenance.py
PROVENANCE_OK:h2-2.5.250.jar:mode=sha1+pgp-fallback:sha1=c04a84d307abe871451edbcc71e00b43a2a3ee33:sha256=82a80a2ac06901b03cdb233c663d21c4f49c884bf6d0cf85022729e8db9ab86f:fingerprint=D09CCACA34B6BCB1A98068DD739D53C0A4CF0287
PROVENANCE_OK:h2-2.5.250.pom:mode=sha1+pgp-fallback:sha1=81fdc30428403b8d4b133e0cec07783ff8f11323:sha256=2255472c91077db93edf5d937ee3ead49954364164493a7b4eebd4fa55d0b51c:fingerprint=D09CCACA34B6BCB1A98068DD739D53C0A4CF0287
PROVENANCE_OK:kotlin-serialization-plugin-marker-2.4.0.pom:mode=sha1+pgp-fallback:sha1=69acbe8227712af7180632c88aabc71b1c423388:sha256=64a5d4a494b04d240d18cab73f1ec271f12079971b38144701a1e045efc647fb:fingerprint=6F538074CCEBF35F28AF9B066A0975F8B1127B83
UPSTREAM_PROVENANCE_OK:sha256-or-sha1-plus-pgp
```

이 fallback audit은 fixture가 직접 선택하거나 plugin resolution에 필요한 H2
POM/JAR와 Kotlin marker에만 적용한다. 나머지 transitive graph는 Gradle strict
verification metadata로 고정하며, 각 transitive artifact의 독립 PGP attestation을
주장하지 않는다.

H2의 미게시 `.module`은 POM/JAR provenance가 검증되는 경우 허용하는 정책으로
명시했으며, artifact가 새로 게시되면 다음 실행에서 다시 확인한다.

## CI 등록

`.github/workflows/ci.yml`의 `consumer-fixture-jdbc` job은 Python 3.11로
provenance script를 실행한 뒤 published graph, positive compile/test를 수행한다.
graph/checksum/test XML은 `github.sha`와 `github.run_attempt`를 포함한 4개 stage
artifact로 업로드한다.

정적 workflow 검증:

```text
actionlint .github/workflows/ci.yml
EXIT=0
```

## 2026-12-05 재검증

다음 명령을 `--refresh-dependencies`로 다시 실행했다.

```text
./gradlew -p consumer-fixtures/exposed-161-jdbc cleanTest test assertPublishedGraph \
  --refresh-dependencies --no-daemon --no-configuration-cache
python3 consumer-fixtures/exposed-161-jdbc/scripts/verify_upstream_provenance.py
EXIT=0
BUILD SUCCESSFUL in 13s
TEST_XML tests=1 failures=0 errors=0 skipped=0
```

`PUBLISHED_GRAPH_OK`에는 Exposed BOM/core/crypt/dao/json/jdbc `1.6.1`과 H2
`2.5.250`이 포함되고 R2DBC 금지 좌표는 없다. 재확인 시에도 H2 POM/JAR/
`.module`은 각각 HTTP `200/200/404`이고 `.sha256`는 세 항목 모두 HTTP `404`였다.
Exposed core JAR와 `.module`의 `.sha256`는 HTTP `200`으로 유지된다.

## 대체 버전 bounded probe

Maven Central metadata에 노출된 H2 2.x 후속 버전을 제한적으로 확인했다.
`2.3.232`까지는 POM/JAR `.sha256`가 HTTP 200이지만 Gradle module metadata가
없고, `2.4.240` 이상은 확인 대상 POM/JAR `.sha256`도 HTTP 404였다. 따라서
현재 계획의 POM/JAR/`.module` strict 계약을 만족하는 대체 버전은 확인하지
못했지만, 사용자 승인 fallback이 POM/JAR의 SHA-1+PGP provenance를
대체 검증한다. H2 버전은 변경하지 않는다.
