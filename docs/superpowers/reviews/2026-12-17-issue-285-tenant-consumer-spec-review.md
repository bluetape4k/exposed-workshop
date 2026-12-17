# Issue #285 설계 명세 통합 리뷰

## 대상과 판정

- 대상 명세: `docs/superpowers/specs/2026-12-17-issue-285-tenant-consumer-design.md`
- 연계 명세: `exposed-r2dbc-workshop`의 issue #249 설계 명세
- 설계 선택: 새 module이 아닌 기존 database-per-tenant/connection-factory module 확장
- 최종 판정: **PASS**
- 잔여 P0/P1/P2/P3: **0/0/0/0**

## 리뷰 provenance

- 독립 계약 리뷰: native `code-reviewer` lane `/root/tenant_spec_critic`
- 한국어·독자성 리뷰: native `writer` lane `/root/tenant_spec_writer`
- 통합 리뷰: leader가 SPW-01~05와 six perspectives를 재검토
- 단일 maintainer lane의 사람 리뷰: `N/A (single-developer lane)`

초기 리뷰에서 발견된 P1/P2는 다음과 같이 명세에 반영했다.

1. R2DBC routing의 기본 tenant fallback을 제거하고 context 없는 lookup 실패를
   회귀 테스트로 고정했다.
2. `2.2.0-SNAPSHOT` adapter와 Exposed 1.6.1 BOM의 정확한 TOML 좌표,
   `enforcedPlatform`, 허용 selected graph와 금지 edge를 명시했다.
3. Spring의 `destroyMethod = "close"`에 의존하지 않고
   `DisposableBean.destroy()`에서 `closeSuspending()`을 30초 timeout으로 await해
   `Mono<Void>` 완료와 pool disposal을 검증하도록 했다.
4. borrowed/owned 검증을 module test fixture로 명확히 하고, PostgreSQL 테스트의
   정확한 파일과 `-PuseDB=POSTGRESQL` 명령을 고정했다.

## SPW 체크

| 항목 | 결과 | 근거 |
|---|---|---|
| SPW-01 목적·대상·독자 | PASS | #285/#249/#1003/#1006 URL과 JDBC/R2DBC 독자 경계 |
| SPW-02 현재 근거 | PASS | 기존 JDBC module, registry, test와 counterpart 경로 |
| SPW-03 범위·비목표 | PASS | production API, 새 module, Oracle, 인증·인가 제외 |
| SPW-04 실패·복구 | PASS | fallback, unknown, ThreadLocal, close race와 원복 순서 |
| SPW-05 호환성·완료 기준 | PASS | 한영 README parity, exact task, CI/evidence 조건 |

## Six perspectives

| 관점 | 결과 | 확인 내용 |
|---|---|---|
| 행위/계약 | PASS | tenant A/B exact lookup, missing/unknown fail-closed |
| 데이터/상태 | PASS | tenant별 물리 H2 DB와 JDBC/R2DBC 분리 |
| 운영/수명주기 | PASS | registry ownership, reverse close, drain과 close 테스트 |
| 보안/경계 | PASS | 인증·인가를 구현하지 않되 default datasource 우회 금지 |
| 호환성/API | PASS | JDBC API 보존, production adapter ABI 변경 없음 |
| 개발자/caller | PASS | 두 locale README, counterpart 상호 링크, 실행 명령 |

## Fresh verification

- `git diff --check`: PASS
- `audit-korean-terms.mjs --json` 대상 명세: findings 0건
- 실제 README·test·production API 경로 및 issue URL 존재 확인: PASS
- 코드 변경 없음: compile/test/ABI 실행은 구현 계획 단계로 유보

## 결론

설계 명세는 구현 계획을 작성할 수 있는 상태다. 다음 단계는 사용자 명세
승인 후 exact 파일·테스트 순서·RED/GREEN 검증 명령을 포함한 구현 계획을
작성하는 것이다.
