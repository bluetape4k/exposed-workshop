# #293 DAO 낙관적 잠금 consumer 예제 설계

## 문제와 범위

`07-jpa/02-convert-jpa-advanced`의 `ex07_version/Ex01_Version.kt`는 현재
`SELECT/COUNT → version 증가 → super.flush()`를 직접 구현한다. 이 순서는 두
`Entity`가 같은 버전을 읽었을 때 원자적인 조건부 `UPDATE`를 보장하지 않으며,
JPA `@Version`과 Exposed DAO의 실제 계약을 혼동하게 만든다. Issue
[#293](https://github.com/bluetape4k/exposed-workshop/issues/293)는 production
DAO 계약 [#1013](https://github.com/bluetape4k/bluetape4k-exposed/issues/1013)과
Epic [#1003](https://github.com/bluetape4k/bluetape4k-exposed/issues/1003)의
후속 consumer 예제다.

이번 변경은 `exposed-workshop`의 예제·테스트·문서와 해당 모듈의 consumer
dependency 선언에 한정한다. production 모듈과 R2DBC workshop은 변경하지
않는다. workshop 전체 catalog의 안정선은 유지하고, 이 모듈의 test
configuration만 `VersionedAuditableEntity`가 포함된 `2.2.0-SNAPSHOT` BOM과
published core/DAO 좌표로 고정한다. 새로운 라이브러리나 별도 버전 catalog
alias는 추가하지 않는다.

## 선택한 API와 경계

1. `Products`는 `AuditableIntIdTable`을 사용하고 `version` 컬럼을 추가한다.
   `createdBy`, `createdAt`, `updatedBy`, `updatedAt` 컬럼을 실제 테이블에
   포함해 audit 동작을 함께 관찰한다.
2. `Product`는 `VersionedAuditableEntity<Int, Int>`를 상속하고
   `versionColumn`, `updatedAtColumn`, 네 가지 audit property와
   `nextVersion()`을 명시한다. 버전 값을 테스트가 직접 대입하지 않고
   production API가 계산하도록 한다.
3. 저장된 Entity의 `flush()`는 `id`와 기대 버전을 한 `UPDATE` 조건으로
   사용한다. 성공하면 business field, version, `updatedBy`, `updatedAt`이
   같은 SQL에서 반영된다. 영향받은 행이 없으면
   `OptimisticLockConflictException`을 발생시키며 pending write와 stale
   version은 보존한다.
4. 충돌 후 `refresh()`와 새 `UserContext`로 다시 읽고 수정하는 retry 흐름을
   예제에 포함한다. 트랜잭션, rollback, retry 정책은 애플리케이션 책임이다.
5. 변경이 없는 `flush()`는 `false`를 반환하고, 저장된 Entity의
   `flushCache()` batch 경로는 `UnsupportedOperationException`으로 명시한다.
   따라서 이 API를 JPA의 자동 flush/batch 낙관적 잠금과 동일시하지 않는다.

## 테스트 계약

- 두 Entity 인스턴스가 version 0을 읽은 뒤 한 인스턴스만 성공하고 다른
  인스턴스는 충돌한다.
- 성공한 행의 business field, version 1, `updatedBy`, `updatedAt`을 확인하고,
  stale 충돌 뒤에는 winner의 값과 audit가 보존되는지 확인한다.
- 충돌한 Entity의 pending write와 version이 보존되고, `refresh()` 후 retry가
  version 2와 새 audit 사용자로 성공하는지 확인한다.
- no-op `flush()`가 행을 변경하지 않고 `false`를 반환하는지 확인한다.
- 저장된 Entity를 `flushCache()`로 batch 처리할 수 없다는 경계를 확인한다.
- 기존 DSL 조건부 update와 PostgreSQL `upsert` 예제는 유지해 DAO API와
  수동 CAS의 차이를 나란히 보여 준다.

## 문서와 시각 자산

영문/국문 README는 같은 구조로 production coordinate, 원자적 single-row
flush, 충돌·retry, no-op/batch 경계, 실행 명령을 설명한다. 기존 JPA 변환
다이어그램이 개념 범위를 이미 설명하므로 새 SVG/PNG는 만들지 않는다.
다이어그램 변경은 N/A이며 기존 asset pair는 그대로 검증한다.

## 거부한 대안

- 예제 파일 안에서 `flush()`를 다시 override해 CAS를 구현: production API의
  실제 원자성·pending write 보존 계약을 검증하지 못하므로 거부한다.
- `Product`에 자체 `VersionedEntity` interface를 유지: published
  `VersionedAuditableEntity`와 다른 계약을 남겨 소비자 예제가 오해를
  유발하므로 거부한다.
- JPA처럼 batch flush에서 자동 충돌 복구를 추가: production API가 명시한
  unsupported 경계를 흐리고 트랜잭션 소유권을 침범하므로 거부한다.
- workshop 전체 catalog를 `2.2.0-SNAPSHOT`으로 올리기: 이 예제 하나 때문에
  다른 consumer의 안정선까지 바꾸므로 거부한다. 모듈 test configuration에
  snapshot BOM과 core/DAO 좌표를 명시해 graph 범위를 좁힌다.

## 수용 기준

- published `bluetape4k-exposed-dao` 좌표를 사용하는 예제 테스트가 실제
  `VersionedAuditableEntity` API를 호출한다.
- stale update가 행과 audit를 변경하지 않고, refresh/retry 경로가 성공한다.
- targeted test와 `:02-convert-jpa-advanced:test`가 fresh 결과로 통과한다.
- EN/KO README가 동일한 기술 사실과 실행 경로를 제공한다.
- 변경은 이 worktree의 예제·문서·계획·consumer dependency configuration
  범위에만 있으며
  production API는 변경하지 않는다.
