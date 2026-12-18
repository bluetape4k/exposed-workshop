# #293 DAO 낙관적 잠금 예제 inline review

- 검토 범위: `07-jpa/02-convert-jpa-advanced`의 Gradle·테스트·EN/KO README,
  설계·계획·lesson·checklist
- 검토 방식: single-developer lane의 main-session inline review
- 독립 reviewer: `N/A (single-developer lane)` — 이 저장소의 maintainer 범위는
  `debop` 단일 개발자다. 독립 reviewer 생략은 최종 코드 검토·CI·thread
  read-back을 생략한다는 뜻이 아니다.

## 7-tier 결과

1. **정확성** — `VersionedAuditableEntity`가 id와 기대 version을 함께 쓰는
   원자적 단건 flush를 소비한다. 두 Entity의 동일 version 충돌, winner의
   business/audit 보존, stale pending write, refresh/retry, no-op와 persisted
   batch 경계를 각각 테스트한다.
2. **API/ABI** — workshop 전체 catalog를 바꾸지 않고 이 모듈의 test
   configuration에 `2.2.0-SNAPSHOT` BOM과 published core/DAO 좌표를 명시한다.
   production API나 새 라이브러리는 추가하지 않았다.
3. **테스트** — H2 targeted test와 H2/PostgreSQL/MySQL V8 module matrix가
   통과했다. PostgreSQL 전용 upsert는 PostgreSQL에서만 실행되고 다른
   dialect는 명시적으로 가정 제외된다. JUnit assertion 대신
   `bluetape4k-assertions` 의도별 matcher를 사용한다.
4. **문서/예제** — EN/KO README가 같은 API 계약, 실행 명령, issue/production
   링크와 batch·retry 경계를 설명한다. 신규 다이어그램은 필요하지 않아
   기존 asset을 변경하지 않았다.
5. **안전성/성능** — stale update가 행을 다시 쓰지 않고, update 문장은
   업무 필드·version·audit를 한 번에 반영한다. raw SQL·무제한 재시도·새
   런타임 의존성은 없다.
6. **범위/운영** — workshop consumer와 `docs/superpowers`만 변경한다.
   production repository, R2DBC workshop, canonical `develop`은 변경하지
   않았다. README의 H2 빠른 검사와 전체 dialect 검사 명령이 분리되어 있다.
7. **회귀/유지보수** — RED에서 2.1.0 graph의 API 누락을 확인한 뒤 이
   모듈의 BOM·published 좌표를 개발선으로 정렬했다. dependency graph,
   targeted/module tests, detektTest,
   `git diff --check`, Korean terminology audit를 다시 실행했다.

## Findings

- P0: 0
- P1: 0
- P2/P3: 0
- 추가 수정: 없음

## 결론

현재 변경은 #293 수용 기준을 충족하는 pre-PR 상태다. exact-head CI와 live
PR review/thread read-back은 PR 생성 후 CG-14에서 별도로 확인해야 한다.
