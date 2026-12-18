# 06 Advanced: Custom Entities (07)

[English](./README.md) | 한국어

기본 `Int`/`Long`/`UUID` 이외의 ID 전략을 사용하는 Entity 패턴을 다루는 모듈입니다. 도메인별 ID 생성 규칙을 Exposed 모델에 반영하는 방법을 학습합니다.

## 개요

Exposed의 `IdTable`을 확장하여 KSUID, ULID, Snowflake, 시간 기반 UUID 등 커스텀 ID 전략을 구현합니다. `bluetape4k-exposed` 라이브러리가 제공하는
`KsuidTable`, `UlidTable`, `SnowflakeIdTable`, `TimebasedUUIDTable`, `KotlinUuidTable` 등을 사용하여 도메인 요구에 맞는 ID를 자동 생성합니다.

## 학습 목표

- `IdTable<T>`를 상속하는 커스텀 ID 테이블 구조를 이해한다.
- KSUID, ULID, Snowflake, 시간 기반 UUID 각 전략의 특성을 비교한다.
- 동기/코루틴 환경에서 커스텀 ID Entity를 생성·조회한다.
- 배치 INSERT와 코루틴 병렬 처리에서 ID 충돌 없음을 검증한다.
- published JDBC consumer에서 `java.util.UUID`와 `kotlin.uuid.Uuid` EntityID API를 구분한다.

## 선수 지식

- [`../../05-exposed-dml/README.md`](../../05-exposed-dml/README.md)

## 커스텀 ID 전략 비교

| ID 전략                      | 저장 타입                          | 정렬 가능       | 분산 생성       | 길이       | 설명                                      |
|----------------------------|-----------------------------------|----------------|-------------|----------|-----------------------------------------|
| `KsuidTable`               | `VARCHAR(27)`                     | 가능 (시간순)    | 가능          | 27자      | K-Sortable Unique ID, 시간+랜덤 조합         |
| `KsuidMillisTable`         | `VARCHAR(27)`                     | 가능 (시간순)    | 가능          | 27자      | 밀리초 정밀도 KSUID                          |
| `UlidTable`                | `VARCHAR(26)`                     | 가능 (시간순)    | 가능          | 26자      | 작고 정렬 가능한 단조 증가 ULID 문자열 ID      |
| `SnowflakeIdTable`         | `BIGINT`                          | 가능 (시간순)    | 가능          | 64비트 정수 | Snowflake 기계 ID·시퀀스·타임스탬프 조합       |
| `TimebasedUUIDTable`       | 방언별 UUID (`UUID`)              | 가능 (시간순)    | 가능          | 16바이트   | `java.util.UUID`로 제공되는 시간 기반 UUID v7 |
| `KotlinUuidTable`          | 방언별 UUID (`UUID`)              | V7 선택 시      | 가능          | 16바이트   | V4/V7 생성 방식을 선택하는 Kotlin `Uuid`     |
| `TimebasedUUIDBase62Table` | `VARCHAR(24)`                     | 가능 (시간순)    | 가능          | 24자      | Base62 인코딩 시간 기반 UUID (URL 친화적)     |
| `IntIdTable`               | `INT`                             | 가능           | 불가 (DB 시퀀스) | 32비트 정수 | 기본 자동 증가 정수 ID                       |
| `LongIdTable`              | `BIGINT`                          | 가능           | 불가 (DB 시퀀스) | 64비트 정수 | 기본 자동 증가 Long ID                     |
| `UUIDTable`                | 방언별 UUID (`UUID`)              | 불가           | 가능          | 16바이트   | 표준 UUID v4 (랜덤)                         |

## JDBC Consumer 계약

`CustomIdStrategyComparisonTest.kt`는 JDBC consumer 관점에서 public API를
검증합니다. 생성된 ID를 삽입하고 조건으로 조회한 뒤, KSUID·ULID·Snowflake·
Base62 UUID 테이블의 DB `orderBy` 결과를 Kotlin의 정렬 결과와 비교합니다. 또한
다음 UUID ABI 경계를 검증합니다.

- `TimebasedUUIDTable`은 `EntityID<java.util.UUID>`와
  `TimebasedUUIDEntity`/`TimebasedUUIDEntityClass` 쌍을 사용합니다.
- `KotlinUuidTable`은 `EntityID<kotlin.uuid.Uuid>`와 Exposed의
  `UuidEntity`/`UuidEntityClass` 쌍을 사용합니다.

두 타입은 의도적으로 서로 치환할 수 없습니다. 최소 DSL/DAO consumer 사용법은
다음과 같습니다.

```kotlin
import org.jetbrains.exposed.v1.core.Table.UuidVersion
import org.jetbrains.exposed.v1.core.eq
import org.jetbrains.exposed.v1.jdbc.insertAndGetId
import org.jetbrains.exposed.v1.jdbc.selectAll

object Events: KotlinUuidTable("events", uuidVersion = UuidVersion.V7) {
    val name = varchar("name", 80)
}

val eventId = Events.insertAndGetId { it[name] = "created" }
val event = Events.selectAll()
    .where { Events.id eq eventId }
    .single()
```

published 좌표 기반 JDBC fixture도 Exposed `1.6.1`과
`bluetape4k-exposed:2.2.0-SNAPSHOT`에서 같은 최소 계약을 검증합니다.

```bash
./gradlew -p consumer-fixtures/exposed-161-jdbc test
```

코루틴/R2DBC counterpart는
[`exposed-r2dbc-workshop custom entities`](https://github.com/bluetape4k/exposed-r2dbc-workshop/tree/develop/06-advanced/07-exposed-r2dbc-custom-entities)와
[이슈 #251](https://github.com/bluetape4k/exposed-r2dbc-workshop/issues/251)을
참조하세요. 이 JDBC 예제는 [이슈 #287](https://github.com/bluetape4k/exposed-workshop/issues/287)에서 추적합니다.

## 아키텍처 흐름

![07 custom entities Class Structure diagram](../../docs/images/readme-diagrams/06-advanced-07-custom-entities-class-01.png)

## 커스텀 ID 전략 비교 플로우

![ID diagram](../../docs/images/readme-diagrams/06-advanced-07-custom-entities-architecture-02.png)

## 핵심 개념

### KSUID 기반 Entity

```kotlin
// 테이블 정의 — VARCHAR(27) PK 자동 생성
object T1: KsuidTable("t_ksuid") {
    val name = varchar("name", 255)
    val age = integer("age")
}

// Entity 정의
class E1(id: KsuidEntityID): KsuidEntity(id) {
    companion object: KsuidEntityClass<E1>(T1)

    var name by T1.name
    var age by T1.age
}
```

생성되는 DDL (PostgreSQL):

```sql
CREATE TABLE IF NOT EXISTS t_ksuid (
    id   VARCHAR(27) PRIMARY KEY,   -- "2h9cJNfVHDsYm7X5Qp..." 형태
    name VARCHAR(255) NOT NULL,
    age  INT NOT NULL
)
```

사용:

```kotlin
withTables(testDB, T1) {
    // INSERT — KSUID 자동 생성
    T1.insert {
        it[T1.name] = "Alice"
        it[T1.age] = 30
    }

    // DAO 방식
    val entity = E1.new {
        name = "Bob"
        age = 25
    }
    println(entity.id.value)  // "2h9cJNfVHDsYm7X5Qp..." (27자 KSUID)
}
```

### Snowflake ID 기반 Entity

```kotlin
// 테이블 정의 — BIGINT PK, 분산 환경에서 고유성 보장
object T1: SnowflakeIdTable("t_snowflake") {
    val name = varchar("name", 255)
    val age = integer("age")
}

class E1(id: SnowflakeIdEntityID): SnowflakeIdEntity(id) {
    companion object: SnowflakeIdEntityClass<E1>(T1)

    var name by T1.name
    var age by T1.age
}
```

생성되는 DDL (PostgreSQL):

```sql
CREATE TABLE IF NOT EXISTS t_snowflake
(
    id   BIGINT PRIMARY KEY, -- 1234567890123456789 형태 (64비트)
    name VARCHAR(255) NOT NULL,
    age  INT          NOT NULL
)
```

### 코루틴 병렬 배치 INSERT

```kotlin
// 코루틴 환경에서 배치 병렬 INSERT — ID 충돌 없음 검증
runSuspendIO {
    withSuspendedTables(testDB, T1) {
        val records = List(1000) { Record(faker.name().fullName(), Random.nextInt(10, 80)) }

        records.chunked(100).map { chunk ->
            suspendedTransactionAsync(Dispatchers.IO) {
                T1.batchInsert(chunk, shouldReturnGeneratedValues = false) {
                    this[T1.name] = it.name
                    this[T1.age] = it.age
                }
            }
        }.awaitAll()

        T1.selectAll().count() shouldBeEqualTo 1000L
    }
}
```

### insertIgnore + Flow 패턴

```kotlin
// Flow 기반 스트리밍 INSERT (MySQL/PostgreSQL)
entities.asFlow()
    .buffer(16)
    .take(entityCount)
    .flatMapMerge(16) { (name, age) ->
        flow {
            val insertCount = T1.insertIgnore {
                it[T1.name] = name
                it[T1.age] = age
            }
            emit(insertCount)
        }
    }
    .collect()
```

## 예제 구성

| 파일                                | 설명                                     |
|-----------------------------------|----------------------------------------|
| `AbstractCustomIdTableTest.kt`    | 공통 테스트 픽스처 (faker, recordCount 파라미터)   |
| `KsuidTableTest.kt`               | KSUID 기반 DSL/DAO CRUD, 배치/코루틴/Flow 테스트 |
| `KsuidMillisTableTest.kt`         | 밀리초 정밀도 KSUID 테스트                      |
| `SnowflakeIdTableTest.kt`         | Snowflake ID 기반 DSL/DAO, 배치/코루틴 테스트    |
| `TimebasedUUIDTableTest.kt`       | 시간 기반 UUID v7 테스트                      |
| `TimebasedUUIDBase62TableTest.kt` | Base62 인코딩 시간 기반 UUID 테스트              |
| `CustomIdStrategyComparisonTest.kt` | JDBC consumer ID 비교와 UUID ABI 계약         |

## 테스트 실행 방법

```bash
# 전체 테스트
./gradlew :07-custom-entities:test

# H2만 대상으로 빠른 테스트
./gradlew :07-custom-entities:test -PuseFastDB=true

# 특정 테스트 클래스만 실행
./gradlew :07-custom-entities:test \
    --tests "exposed.examples.custom.entities.SnowflakeIdTableTest"

# published 좌표 기반 JDBC consumer 계약 검증
./gradlew -p consumer-fixtures/exposed-161-jdbc test
```

## 실습 체크리스트

- 동시 생성 상황에서 ID 충돌 가능성을 검증한다.
- 정렬 가능한 ID 전략(KSUID, Snowflake)과 비정렬 UUID를 비교한다.
- ID 길이 증가에 따른 인덱스 비용을 검토한다.
- 생성기 시계 의존성(시간 역행 등) 리스크를 확인한다.

## 다음 모듈

- [`../08-exposed-jackson/README.md`](../08-exposed-jackson/README.md)
