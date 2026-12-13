# Issue #291: MySQL 8 테스트 격리

## 관찰된 증상

PR #290의 MySQL 8 matrix에서 변경 범위와 무관한 테스트가 실행마다 다른
모듈에서 실패했다.

- `01-cache-strategies`: 공유 `UserCredentialsTable`과 Redis 키를 사용하는
  테스트 클래스 사이에서 조회 건수가 달라졌다.
- `02-cache-strategies-coroutines`: 캐시 무효화 직후 재조회 결과가 `null`이
  되었다.
- `07-custom-entities`: 하나의 JDBC 트랜잭션에서 `flatMapMerge(16)`로
  `insertIgnore`를 동시에 호출하면서 Exposed statement 인자 목록이
  `ArrayIndexOutOfBoundsException`을 발생시켰다.

로컬 단일 테스트는 통과했으므로 단순 재시도보다 공유 fixture와 트랜잭션
경계를 고정하는 것이 필요했다.

## 적용한 규칙

1. 동일한 테이블·캐시·TestDB lifecycle을 공유하는 모듈은
   `junit.jupiter.execution.parallel.mode.classes.default=same_thread`를
   사용한다.
2. `withTablesSuspending` 내부의 JDBC statement는 하나의 트랜잭션에서
   순차 실행한다. Flow API를 유지하되 동시 child coroutine으로 같은
   `JdbcTransaction`을 호출하지 않는다.
3. 공통 `withTablesSuspending` fixture는 동일 `TestDB`에 대한 동시 호출을
   직렬화한다. 회귀 테스트는 두 coroutine이 동시에 진입해도 lifecycle
   블록의 최대 동시성이 1인지 확인한다.

## 검증 방법

```bash
./gradlew :exposed-shared-tests:test \
  --tests 'exposed.shared.tests.WithTablesTest*' \
  -PuseDB=H2 --rerun-tasks --no-daemon --no-configuration-cache --console=plain

./gradlew :07-custom-entities:test \
  -PuseDB=H2,POSTGRESQL,MARIADB --rerun-tasks --no-daemon \
  --no-configuration-cache --console=plain

./gradlew :07-custom-entities:test \
  -PuseDB=MYSQL_V8 --rerun-tasks --no-daemon --no-configuration-cache --console=plain

./gradlew :01-cache-strategies:test \
  -PuseDB=H2,POSTGRESQL,MARIADB --rerun-tasks --no-daemon \
  --no-configuration-cache --console=plain

./gradlew :01-cache-strategies:test \
  -PuseDB=MYSQL_V8 --rerun-tasks --no-daemon --no-configuration-cache --console=plain

./gradlew :02-cache-strategies-coroutines:test \
  -PuseDB=H2,POSTGRESQL,MARIADB --rerun-tasks --no-daemon \
  --no-configuration-cache --console=plain

./gradlew :02-cache-strategies-coroutines:test \
  -PuseDB=MYSQL_V8 --rerun-tasks --no-daemon --no-configuration-cache --console=plain
```

모든 대상 matrix가 통과해도 hosted CI의 exact-head 결과가 최종 증거이며,
PR #290은 이 격리 수정이 반영된 뒤 MySQL 8 필수 체크가 다시 green일 때만
merge-ready로 판정한다.
