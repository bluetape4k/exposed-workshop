# #287 JDBC ID 전략 consumer 예제 설계

## 문제와 범위

`06-advanced/07-custom-entities`는 KSUID, Snowflake, 시간 기반 UUID 등의
테이블/엔티티 선언을 보여 주지만, 생성한 ID를 저장하고 다시 찾고 정렬하는
소비자 계약과 `kotlin.uuid.Uuid`/`java.util.UUID` ABI 경계를 한 흐름으로
검증하지 않는다. Issue [#287](https://github.com/bluetape4k/exposed-workshop/issues/287)의
JDBC 예제와 `consumer-fixtures/exposed-161-jdbc`의 published-coordinate 검증을
보강한다.

생산 API, 의존성, 모듈 구조는 변경하지 않는다. 기존 `bluetape4k-exposed-core`/
`bluetape4k-exposed-dao`, Exposed DAO, `bluetape4k-assertions`와 테스트 fixture를
재사용한다.

## 선택한 접근

1. 기존 custom-entities 모듈에 작은 비교 테스트를 추가해 client-generated ID의
   생성·저장·조회·`orderBy`를 실제 JDBC dialect에서 고정한다.
2. `KotlinUuidTable`과 `TimebasedUUIDTable`을 각각 `EntityID<Uuid>`와
   `EntityID<java.util.UUID>`로 소비하는 테스트를 추가한다. 테스트의 명시적
   타입과 클래스 이름 검증으로 두 JVM ABI owner를 혼동하지 않도록 한다.
3. published fixture에는 동일한 최소 경계 테스트만 추가한다. fixture의 strict
   dependency graph와 JDBC-only 금지 목록은 그대로 유지한다.
4. 기존 SVG/PNG 다이어그램은 전략 개요를 이미 제공하므로 새 시각 자산은 만들지
   않는다. README 두 언어에 선택 기준, 조회/정렬 코드, R2DBC counterpart와
   fixture 실행 경로를 같은 의미로 추가한다.

## 거부한 대안

- production 모듈에 JDBC helper API를 새로 추가: 이슈는 consumer 예제와 회귀
  계약이 목적이며 기존 공개 API로 충분하므로 범위를 넓히지 않는다.
- R2DBC DAO artifact를 JDBC fixture에 추가: JDBC/R2DBC 경계를 흐리고 fixture의
  금지 계약을 깨므로 거부한다.
- 기존 다섯 테스트를 모두 크게 재작성: 이미 생성·배치 경로를 검증하므로,
  중복 대신 비교/ABI/정렬 공백만 보충한다.

## 실패 모드와 대응

- dialect가 UUID 컬럼을 지원하지 않으면 해당 테스트 fixture의 기존 enabled
  dialect 정책을 따른다. 원인을 숨기기 위해 임의 skip을 추가하지 않는다.
- generated ID의 삽입 순서와 DB 정렬 순서를 동일하다고 가정하지 않는다. 조회된
  ID를 Kotlin의 `sorted()`와 비교해 DB `orderBy` 결과만 검증한다.
- published snapshot graph가 stale하면 코드 변경과 버전 변경을 섞지 않고,
  provenance/strict graph 실패를 별도 증거로 남긴다.

## 수용 기준

- JDBC 모듈에서 ID 생성·저장·조건 조회·`orderBy`와 UUID 두 타입 경계가 테스트된다.
- published JDBC consumer가 같은 public 좌표에서 컴파일·실행된다.
- English/Korean README가 같은 선택 기준과 R2DBC counterpart 링크를 제공한다.
- 기존 develop worktree와 production API에는 변경이 없다.
