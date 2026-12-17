# Issue #285 JDBC tenant consumer 구현 계획 리뷰

## 판정

`PASS — RED 단계 진행 가능`.

이 문서는 승인된 설계 명세와 구현 계획을 대조한 단일 개발자 lane의 inline
review 기록이다. 독립 reviewer lane은 현재 실행에서 결과를 반환하지 않아
완료로 주장하지 않았다.

## 확인 결과

| 관점 | 결과 |
|---|---|
| 범위 | 기존 `10-multi-tenant/05-database-per-tenant-spring-web` 확장만 포함하고 production API/중앙 catalog 변경을 금지한다 |
| RED 경계 | `TenantPolicyDocumentationTest`와 exact registry lookup 회귀를 README/production 변경 전에 실행하도록 순서를 고정했다 |
| assertion | 새 비교 단언은 `bluetape4k-assertions`를 사용하고 기존 fixture/URL은 보존한다 |
| 문서 | 영문·한국어 README의 counterpart 링크, exact lookup, no-fallback, ownership, transaction, 명령 parity를 executable test로 고정한다 |
| 검증 | H2 module test, diff check, 한국어 용어 감사, 신규 AssertJ 패턴 검색과 exact-head CI를 완료 조건으로 둔다 |
| 복구 | 문서/테스트 → fixture dependency → 코드 순서의 좁은 rollback과 기존 production 저장소 불변 조건을 명시한다 |

## 기준선과 RED 증거

- 기준선: `./gradlew :05-database-per-tenant-spring-web:test --no-daemon --console=plain`
  — 15개 통과.
- 신규 runtime 계약: `DatabasePerTenantApplicationTest` — 16개 통과.
- 의도된 RED: `TenantPolicyDocumentationTest` — R2DBC counterpart URL이 README에
  없어 실패. 로그는 ignored `docs/testlogs/2026-12-17-issue-285-jdbc-docs-red.log`에
  보존했다.

## 다음 게이트

README 두 locale를 계획의 같은 행 순서로 보완한 뒤 문서 계약을 GREEN으로
전환한다. 그 전에는 production API나 중앙 dependencies 저장소를 수정하지 않는다.
