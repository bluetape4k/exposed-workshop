# 이슈 #286 설계 명세: Exposed 1.6.1 JDBC MySQL Vector consumer fixture

## 결정 요약

`exposed-workshop`에 기존 fixture와 분리된
`consumer-fixtures/exposed-161-jdbc-vector` standalone fixture를 추가한다. 이
fixture는 게시된 `org.jetbrains.exposed:exposed-bom:1.6.1`과
`io.github.bluetape4k.exposed:bluetape4k-exposed-bom:2.2.0-SNAPSHOT` 및
`bluetape4k-exposed-mysql8`만 소비하고, workshop 루트 프로젝트나 로컬
composite build를 참조하지 않는다.

사용자 승인인 “계획대로 #286/#250부터 진행해”를 이 설계의 실행 승인으로
기록한다. #286은 #1007에서 이미 배포된 production API의 소비자 경계를
검증하는 예제 이슈이며, production API를 다시 구현하지 않는다.

## 문제와 현재 근거

- #286은 MySQL 9.0+ native `VECTOR` column 등록, 고정/nullable 값의
  round-trip, dimension 검증, DDL 및 거리 SQL 생성을 실제 published
  consumer에서 보여줄 것을 요구한다.
- production API는
  `io.bluetape4k.exposed.mysql8.vector`의 `Table.mysqlVector`,
  `mysqlCosineDistance`/`mysqlEuclideanDistance`/`mysqlDotDistance`,
  `MysqlVectorSupport`를 공개한다.
- `MysqlVectorSupport`는 활성 Exposed transaction, `MysqlDialect`, MySQL
  9.0 이상을 함께 요구한다. 따라서 table 선언은 transaction 밖에서도
  가능하지만 SQL rendering·binding·읽기는 지원 transaction 안에서만
  수행한다.
- Exposed 1.6.1의 JDBC API는 `org.jetbrains.exposed.v1.*` namespace를
  사용한다. fixture는 이 namespace와 Bluetape assertions를 사용한다.

## 대안 검토

| 대안 | 장점 | 기각/채택 이유 |
| --- | --- | --- |
| 기존 `exposed-161-jdbc` Hasher fixture에 테스트 추가 | 파일 수가 적음 | Hasher/DAO 그래프와 MySQL 9 Docker·secret capability가 섞여 독립 소비자 계약을 읽기 어렵다. 기각 |
| workshop 루트의 일반 예제 모듈에만 추가 | 예제 탐색이 쉽다 | published BOM/의존성 그래프와 project substitution이 검증되지 않는다. 기각 |
| **새 standalone JDBC vector fixture** | published coordinates, MySQL-only graph, README 실행법을 독립 검증 | **채택**. 이슈의 consumer 경계와 가장 정확히 일치한다 |

## 범위와 계약

### 포함

1. `consumer-fixtures/exposed-161-jdbc-vector`의 settings/build와 strict
   dependency/provenance/graph 검사.
2. `Exposed161JdbcVectorConsumerTest`의 public API 소비 예제.
   - transaction 밖의 lazy table 등록과 지원 guard 실패.
   - MySQL 9.0 Testcontainers에서 `VECTOR(3)` 고정/nullable column의
     insert, select, update round-trip.
   - wrong dimension 입력의 `IllegalArgumentException`.
   - `DISTANCE(..., 'COSINE'|'EUCLIDEAN'|'DOT')` SQL 생성 확인.
   - vector capability report에 image와 서버 버전만 기록하고 credential은
     기록하지 않는다.
3. README.md/README.ko.md의 신규 사용자용 business context, 실행 명령,
   capability matrix, MySQL 전용 범위와 Oracle/pgvector 제외 설명.

### 명시적 제외

- Oracle, PostgreSQL pgvector, MariaDB, MySQL 8 이하 호환 계층.
- `DISTANCE()` 실제 결과를 HeatWave가 아닌 Community 이미지에서 강제하는
  것. HeatWave endpoint와 `MYSQL_VECTOR_DISTANCE_CAPABILITY=heatwave`가
  명시된 경우에만 별도 순차 테스트를 활성화한다.
- production `bluetape4k-exposed-mysql8` 소스 수정.
- workshop 루트 `settings.gradle.kts`에 fixture를 include하는 것.

## 테스트와 capability branch

- 빠른 기본 테스트는 Docker가 없어도 실행되는 guard/lazy registration과
  published graph를 검증한다.
- MySQL 9 round-trip 테스트는 `MYSQL_VECTOR_RUN=true`일 때만 활성화하며,
  `MYSQL_VECTOR_IMAGE`가 없으면 `mysql:9.0`을 사용한다. Testcontainers
  typed `MySQLContainer`를 한 번만 시작하고 종료 시 정리한다.
- 실제 거리 결과 테스트는 `MYSQL_VECTOR_DISTANCE_CAPABILITY=heatwave`와
  명시된 endpoint가 동시에 있을 때만 실행한다. 값·비밀번호·URL query의
  secret은 report와 로그에 남기지 않는다.
- JDBC 테스트는 fixture Gradle process 안에서 순차 실행하며
  `maxParallelForks = 1`을 고정한다. 컨테이너 오류는 코드 성공으로
  분류하지 않고 별도 infrastructure 결과로 기록한다.

## 의존성 그래프 경계

필수 좌표는 Exposed core/jdbc 1.6.1, `bluetape4k-exposed-bom` 및
`bluetape4k-exposed-mysql8` 2.2.0-SNAPSHOT, MySQL Connector/J와
Testcontainers MySQL이다. graph assertion은 `exposed-r2dbc`, R2DBC SPI/driver,
PostgreSQL JDBC, Oracle JDBC 및 JDBC DAO artifact가 우연히 유입되는 것을
실패시킨다. fixture의 local project component와 `mavenLocal()`/`includeBuild`
는 허용하지 않는다.

## 수용 기준과 DoD

- [ ] standalone fixture가 게시된 `2.2.0-SNAPSHOT` 좌표만으로 resolve된다.
- [ ] graph/provenance/verification metadata가 strict 모드에서 통과한다.
- [ ] guard/lazy registration 테스트가 통과한다.
- [ ] `MYSQL_VECTOR_RUN=true`의 MySQL 9 integration에서 DDL, round-trip,
      nullable, update, dimension mismatch가 통과한다.
- [ ] capability branch는 실행 조건과 미실행 사유를 README와 test report에
      명확히 남긴다.
- [ ] README EN/KO가 예제 동작과 일치한다.
- [ ] `git diff --check`, targeted compile/test 및 final checklist가 통과한다.

## 7-Tier 설계 자체 점검

| 관점 | 결과 |
| --- | --- |
| 정확성/계약 | PASS — #1007 공개 API와 Exposed 1.6.1 namespace를 직접 소비 |
| 실패/경계 | PASS — no transaction, non-MySQL/version, dimension mismatch를 분리 |
| 수명주기 | PASS — typed container 단일 소유자와 종료 정리, 순차 실행 |
| 보안/진단 | PASS — capability report에 credential 미기록 |
| 호환성/그래프 | PASS — MySQL-only published graph와 금지 좌표 fail-closed |
| 테스트/문서 | PASS — guard, integration, capability branch, EN/KO README |
| 운영/회귀 | PASS — strict provenance, graph evidence, 재현 명령과 명시적 N/A |

통합 결과: **PASS**, P0/P1 미해결 0건. 독립 human review는 단일 개발자
lane의 live PR subgate에서 `N/A`로 기록하되, 이 설계의 각 관점 점검과
exact-head/CI 검증은 생략하지 않는다.

## 참고

- `bluetape4k-exposed` issue #1007 및 PR #1020 (production Vector adapter)
- `exposed-workshop` issue #286
- Exposed 1.6.1 `FloatVectorColumnType`/`VectorDistance` public API
