# #293 DAO 낙관적 잠금 consumer 구현 계획

## 구현 순서

1. `02-convert-jpa-advanced`의 test source가 published
   `VersionedAuditableEntity`와 `AuditableIntIdTable`을 참조하도록 새 회귀
   테스트를 먼저 작성한다. published DAO가 모듈 test classpath에 없으면
   컴파일 실패를 RED 증거로 남긴다.
2. workshop 전체 catalog의 안정선은 유지하고,
   `build.gradle.kts`의 해당 test configuration에
   `bluetape4k-exposed-bom`, `bluetape4k-exposed-core`,
   `bluetape4k-exposed-dao` `2.2.0-SNAPSHOT` 좌표를 명시한다. 이어서
   `Products`/`Product`를 production `VersionedAuditableEntity` 계약으로
   전환하고 local `flush()` override와 local `VersionedEntity`는 제거한다.
3. H2 및 `ENABLE_DIALECTS_METHOD`가 제공하는 DB에서 성공·충돌·audit 보존,
   `refresh()` retry, no-op flush, batch unsupported 테스트를 실행한다.
   테스트는 `bluetape4k-assertions`의 의도별 matcher와
   `io.bluetape4k.assertions.assertFailsWith`를 사용한다.
4. `README.md`와 `README.ko.md`의 JPA 변환 표와 `ex07_version` 설명을
   published API, 원자적 single-row flush, retry 책임, batch 경계, 정확한
   Gradle 실행 명령으로 동기화한다. 새 다이어그램은 추가하지 않는다.
5. 다음 검증을 순서대로 수행한다.
   - targeted `Ex01_Version` test (빠른 DB 설정)
   - `:02-convert-jpa-advanced:test`
   - `git diff --check`, EN/KO parity 및 용어 감사
   - 최종 diff/ABI·dependency 경계 검토와 inline 7-tier review

## 파일별 변경 계획

- `07-jpa/02-convert-jpa-advanced/build.gradle.kts`: published DAO test
  coordinate와 snapshot BOM을 이 consumer 모듈에만 연결한다.
- `07-jpa/02-convert-jpa-advanced/src/test/kotlin/exposed/examples/jpa/ex07_version/Ex01_Version.kt`:
  auditable table/entity, atomic optimistic-lock 회귀 테스트, 기존 DSL/upsert
  예제를 함께 유지한다.
- `07-jpa/02-convert-jpa-advanced/README.md` 및 `.ko.md`: 동일한 API 계약과
  실행 경로를 두 언어로 문서화한다.
- `docs/superpowers/specs/2026-12-18-issue-293-dao-version-example-design.md`:
  선택한 설계와 거부한 대안을 기록한다.
- `docs/superpowers/plans/2026-12-18-issue-293-dao-version-example-plan.md`:
  실행 순서와 검증 명령을 기록한다.
- `docs/superpowers/lessons/2026-12-18-issue-293-dao-version-example.md`: dependency
  선택과 DAO lifecycle 경계에서 재발할 수 있는 TDD 교훈을 기록한다.

## 롤백과 완료 조건

컴파일·테스트가 실패하면 실패한 명령과 원인을 보존하고 해당 worktree의
변경만 되돌린다. production repository, R2DBC workshop과 다이어그램 asset은
이번 write scope가 아니다.

fresh targeted/module 결과, EN/KO parity, `git diff --check`, inline review가
모두 통과하고 Lore 형식의 한국어 커밋과 PR이 생성되면 구현 완료로 판정한다.
병합과 canonical sync/cleanup은 별도 exact-head 승인 이후에만 수행한다.
