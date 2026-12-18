# #287 JDBC ID 전략 consumer 구현 계획

## 순서

1. `CustomIdStrategyComparisonTest.kt`에 기존 `IdTable` 생성기와
   `KotlinUuidTable`/`TimebasedUUIDTable`을 선언하고 `insertAndGetId`, 조건
   조회, `orderBy`, DAO `new`/`findById` 계약을 `bluetape4k-assertions`로
   고정한다. 먼저 새 테스트만 컴파일해 누락 API를 확인한다.
2. `consumer-fixtures/exposed-161-jdbc` 테스트에 published 좌표의 UUID/정렬
   최소 계약을 추가한다. 기존 graph 스크립트와 verification metadata는
   dependency set이 바뀌지 않는 한 수정하지 않는다.
3. `README.md`와 `README.ko.md`의 전략 표, 코드 예제, UUID ABI 설명, 실행
   명령, R2DBC counterpart 링크를 같은 구조로 갱신한다.
4. `./gradlew :07-custom-entities:test`와 fixture의 compile/test/strict graph/
   provenance 검사를 순서대로 실행하고 `git diff --check`와 최종 diff를
   검토한다.

## 롤백과 증거

테스트 또는 published graph가 실패하면 해당 worktree의 변경만 되돌리고
실패한 명령과 원인을 이슈에 기록한다. version catalog, production repository,
다이어그램은 이번 작업의 write scope가 아니다.

## 완료 조건

타깃 테스트와 fixture 검증이 fresh 결과로 통과하고, 양언어 README parity 및
이슈 링크가 확인되며, branch가 한국어 Lore commit으로 PR 생성 가능한 상태가
된다. 병합은 별도 승인 이후에만 수행한다.
