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

## Verification metadata 차단

Gradle `--write-verification-metadata sha256`는 실행했지만, 생성 결과를
신뢰 원본으로 사용하지 않고 제거했다. Maven Central의 직접 artifact
checksum availability를 확인한 결과는 다음과 같다.

| 좌표 | POM `.sha256` | JAR `.sha256` | `.module.sha256` |
|---|---:|---:|---:|
| Exposed BOM `1.6.1` | 200 | 404 (JAR 없음) | 200 |
| Exposed core/crypt/dao/json/jdbc `1.6.1` | 200 | 200 | 200 |
| H2 `2.5.250` | 404 | **404** | 404 |

H2 JAR에는 Maven Central `.sha1`, `.md5`, `.asc`가 있지만 계획의 strict
검증 계약은 POM/JAR/`.module` SHA-256 availability를 요구한다. 따라서
`gradle/verification-metadata.xml`은 추가하지 않았으며, 누락 checksum을
local Gradle hash로 채우는 TOFU도 수행하지 않았다.

**상태: BLOCKED — H2 `2.5.250` upstream SHA-256 checksum 부재.**

이 blocker가 해소되기 전에는 fixture의 verification metadata 계약을
완료했다고 보고하지 않는다.

## 2026-12-05 재검증

다음 명령을 `--refresh-dependencies`로 다시 실행했다.

```text
./gradlew -p consumer-fixtures/exposed-161-jdbc cleanTest test assertPublishedGraph \
  --refresh-dependencies --no-daemon --no-configuration-cache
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
못했다. H2 버전과 검증 계약을 완화하는 변경은 별도 승인 없이는 적용하지
않는다.
