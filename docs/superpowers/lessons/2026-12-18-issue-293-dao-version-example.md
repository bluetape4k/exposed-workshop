# #293 DAO 낙관적 잠금 consumer 예제 교훈

## 재발 방지 규칙

### 1. 개발선 API 예제는 published dependency 선택을 먼저 확인한다

- 잘못된 가정: 안정선 `libs.exposed.dao` alias만 추가하면 현재 checkout의
  `VersionedAuditableEntity`를 소비할 수 있다고 판단했다.
- 드러난 증거: RED 단계에서 `io.bluetape4k.exposed.dao.versioned`가 해석되지
  않았고, dependency graph는 `bluetape4k-exposed-dao:2.1.0`을 선택했다.
  해당 API는 현재 개발선의 `2.2.0-SNAPSHOT` artifact에 있었다.
- 결정: workshop 전체 catalog를 올리지 않고 해당 모듈 test configuration에
  `bluetape4k-exposed-bom`, core, DAO의 `2.2.0-SNAPSHOT` published 좌표를
  함께 명시한다.
- 다음 guard: published-coordinate consumer를 작성할 때 먼저
  `dependencies --configuration testCompileClasspath`와 jar API 존재 여부를
  확인하고, API가 추가된 개발선/안정 릴리스와 module dependency 선언이
  일치하는지 RED 전에 검증한다.

### 2. Exposed DAO 낙관적 잠금은 Entity lifecycle 경계를 테스트로 고정한다

- 잘못된 가정: `SELECT/COUNT` 후 version을 증가시키고 `super.flush()`하면
  JPA `@Version`과 같은 원자성이 생긴다고 설명할 수 있다고 판단했다.
- 드러난 증거: production 계약은 `id AND expectedVersion` 단일 UPDATE,
  pending write 보존, `refresh()`/retry caller ownership, persisted batch
  unsupported를 명시한다.
- 결정: 예제는 published `VersionedAuditableEntity`를 사용하고 두 Entity가
  같은 초기 version을 읽은 뒤 winner만 성공하는 흐름, 충돌 후 audit 보존,
  no-op flush, batch 경계를 함께 검증한다.
- 다음 guard: DAO version 예제를 만들 때 성공·충돌·재시도·no-op·batch를
  별도 acceptance 항목으로 계획하고, local `flush()` override를 예제에
  남기지 않는다.

## 검증 증거

- RED: `2.1.0` graph에서 `VersionedAuditableEntity`와 versioned package가
  해석되지 않는 `compileTestKotlin` 실패를 확인했다.
- GREEN: module-scoped `2.2.0-SNAPSHOT`으로 정렬한 뒤 H2 targeted test 4개가 통과했고,
  PostgreSQL/MySQL V8을 포함한 모듈 전체 matrix에서도 해당 예제가 통과했다.
