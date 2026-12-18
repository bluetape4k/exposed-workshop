# Exposed 1.6.1 JDBC custom ID consumer fixture

[English](README.md) | 한국어

이 standalone fixture는 Exposed `1.6.1`과
`bluetape4k-exposed-dao:2.2.0-SNAPSHOT`의 published-coordinate JDBC 경계에서
커스텀 ID 전략을 검증한다. workshop 루트 빌드와 분리했으므로 게시된 artifact를
소비하며 JDBC 전용 dependency graph를 확인할 수 있다.

## 검증하는 계약

- `KsuidTable`이 생성한 ID를 JDBC consumer가 삽입·조건 조회·정렬할 수 있다.
- `TimebasedUUIDTable`을 `EntityID<java.util.UUID>`로 소비하고
  `TimebasedUUIDEntity`/`TimebasedUUIDEntityClass`를 사용한다.
- `KotlinUuidTable`을 `EntityID<kotlin.uuid.Uuid>`로 소비하고 Exposed의
  `UuidEntity`/`UuidEntityClass`를 사용한다.
- 커스텀 ID 계약을 위해 dependency를 추가하지 않으며, published graph에
  Exposed R2DBC와 R2DBC driver 좌표가 유입되지 않는다.

JDBC workshop 예제와 비교 테스트는
[exposed-workshop#287](https://github.com/bluetape4k/exposed-workshop/issues/287)에서
추적한다. 코루틴/R2DBC counterpart는
[exposed-r2dbc-workshop#251](https://github.com/bluetape4k/exposed-r2dbc-workshop/issues/251)에서
추적한다.

## 실행

테스트는 H2를 사용하며 Docker가 필요하지 않다.

```bash
./gradlew -p consumer-fixtures/exposed-161-jdbc test \
  --dependency-verification=strict --no-daemon --no-configuration-cache
```

## Graph와 provenance 검증

```bash
python3 consumer-fixtures/exposed-161-jdbc/scripts/verify_consumer_repository_contract.py --self-test
python3 consumer-fixtures/exposed-161-jdbc/scripts/run_consumer_graph_checks.py \
  --fixture consumer-fixtures/exposed-161-jdbc
```

graph 검증은 fail-closed로 동작하며 resolve된 published coordinate와 edge를
승인된 closure와 비교한다. 검토 없이 verification metadata나 승인 graph를
갱신하지 않는다.
