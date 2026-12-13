# 이슈 #284 JDBC 낙관적 동시성 제어 consumer lesson

## 배경

Exposed DML workshop에는 version 컬럼을 조건에 포함한 JDBC `UPDATE` 예제가
없었다. 같은 기준 데이터를 사용하는 두 writer가 어떤 결과를 받아야 하는지와
실패한 transaction을 언제 rollback해야 하는지가 README와 회귀 테스트에
드러나지 않았다.

## 결정

- `Ex24_OptimisticLock.kt`는 H2, PostgreSQL, MySQL V8에서 동일한 consumer
  흐름을 실행한다. writer A와 writer B의 기준 데이터는 각각
  `inTopLevelTransaction`으로 분리된 실제 JDBC transaction에서 읽고,
  stale writer 충돌과 최신 version 재시도도 별도 transaction에서 확인한다.
- `OptimisticLockingExample.kt`는 Exposed DSL로 `id AND entityVersion` 조건을
  바인딩하고, `affectedRows == 0`을 최신 row 조회 결과에 따라 충돌과 없는
  row로 나눈다.
- 충돌 이후의 rollback과 최신 기준 데이터 재시도는 helper가 대신하지 않고
  호출자 계약으로 남긴다. 실제 transaction 경계는 애플리케이션이 소유하기
  때문이다.
- EN/KO README와 양쪽 sequence diagram은 같은 단계와 지원 방언을 설명한다.

## 검증

- `:01-dml`의 `Ex24_OptimisticLock`에서 H2, PostgreSQL, MySQL V8 각각 성공
  update, stale conflict, missing row, rollback 복구 테스트가 모두 통과했다.
- PostgreSQL과 MySQL V8은 Testcontainers에서 순차 실행했고, 각 writer의
  최상위 transaction 경계와 version 충돌 결과를 실제 DB에 반영해 확인했다.
- sequence SVG 두 개는 XML, text hazard, marker 방향, connector/geometry,
  opaque PNG, full-size inspection을 통과했다.

## 다음 적용 원칙

새 consumer가 version 조건부 update를 추가할 때는 raw SQL 문자열을 만들지
말고 같은 DSL binding을 사용한다. `affectedRows == 0`만으로 충돌을 단정하지
말고 최신 조회로 없는 row를 먼저 구분하며, rollback과 retry의 소유자를
문서에 명시한다.
