# Exposed 1.6.1 JDBC MySQL Vector consumer fixture

[English](README.md) | 한국어

이 standalone fixture는 게시된
`bluetape4k-exposed-mysql8:2.2.0-SNAPSHOT` adapter와 Exposed `1.6.1`을
사용하여 JDBC 애플리케이션이 MySQL 9+의 고정 길이 embedding을 저장하고
조회하는 방법을 보여준다. workshop 루트 빌드와 분리했으므로 project
substitution이 아닌 published-coordinate consumer 경계를 검증한다.

## 검증하는 계약

- `Table.mysqlVector(name, dimensions)`가 table 선언 시 transaction을
  요구하지 않고 native `VECTOR(dimensions)` column을 등록한다.
- 고정 길이와 nullable `FloatArray` 값이 JDBC를 통해 round-trip되고, update도
  선언된 dimension 계약을 지킨다.
- Exposed의 게시된 SQL builder를 사용해 DDL과
  `DISTANCE(..., 'COSINE')` expression을 검증한다.
- dimension이 다른 값은 MySQL로 전송되기 전에 실패한다.
- published graph에는 Exposed `1.6.1` JDBC와 MySQL adapter만 포함되고,
  R2DBC·DAO·Oracle·MariaDB·PostgreSQL driver는 유입되지 않는다.

production API와 capability guard는
[bluetape4k-exposed#1007](https://github.com/bluetape4k/bluetape4k-exposed/issues/1007)에
구현되어 있다. 이 fixture는
[exposed-workshop#286](https://github.com/bluetape4k/exposed-workshop/issues/286)의
JDBC 예제다. Oracle과 `pgvector`는 의도적으로 지원 범위에서 제외한다.

## 실행

기본 테스트는 Docker 없이 lazy registration과 unsupported-context guard를
검증한다.

```bash
./gradlew -p consumer-fixtures/exposed-161-jdbc-vector test \
  --dependency-verification=strict --no-daemon --no-configuration-cache
```

MySQL 9 통합 lane은 명시적으로 순차 실행한다. 기본 image는 `mysql:9.0`이며
`MYSQL_VECTOR_IMAGE`로 바꿀 수 있다.

```bash
MYSQL_VECTOR_RUN=true \
  ./gradlew -p consumer-fixtures/exposed-161-jdbc-vector cleanTest test \
  --dependency-verification=strict --no-daemon --no-configuration-cache
```

fixture는 credential이나 connection URL을 출력하지 않는다. 결정론적인
SQL 생성 검증에는 원격 HeatWave endpoint가 필요하지 않으며, capability별
실제 query는 별도의 보안된 test 환경에서만 제공하고 기본 실행에서는
활성화하지 않는다.

## Graph와 provenance 검증

```bash
python3 consumer-fixtures/exposed-161-jdbc-vector/scripts/verify_consumer_repository_contract.py --self-test
python3 consumer-fixtures/exposed-161-jdbc-vector/scripts/run_consumer_graph_checks.py \
  --fixture consumer-fixtures/exposed-161-jdbc-vector
```

graph assertion은 fail-closed로 동작하며, resolve된 published coordinate와
edge를 `scripts/approved-dependency-closure.json`과 비교한다. 사전 공개
coordinate는 allowlist와 고정 manifest·signer trust file로 검증하고, Maven
Central dependency는 Gradle verification metadata로 보호한다. 검토 없이
verification metadata를 갱신하지 않는다.
