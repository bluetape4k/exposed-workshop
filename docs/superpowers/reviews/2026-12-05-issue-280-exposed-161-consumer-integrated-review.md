# Issue #280 Exposed 1.6.1 JDBC consumer 통합 리뷰

## 범위와 판정

- 대상: `docs/superpowers/specs/2026-12-05-issue-280-exposed-161-consumer-design.md`
  및 `docs/superpowers/plans/2026-12-05-issue-280-exposed-161-consumer-plan.md`
- 설계 SHA-256: `71e1b0a456aee42c668183e65302478050b464f769bb0026c81a4b145006f028`
- 계획 SHA-256: `4694f0b75a21d91ff5a70bf0f56b05407e87eab0518ba3034bdf08c60ecb3b00`
- 통합 결과: **PASS — P0 0, P1 0, P2 0, P3 0**
- 범위 한계: 아직 fixture/Gradle/CI 실행 전이므로 이 문서는 설계·계획 게이트이며 구현 완료 증거가 아니다.

## 여섯 관점 결과

| 관점 | 결과 | 핵심 근거와 후속 조치 |
|---|---|---|
| Performance | PASS | fixture preflight와 module/backend 순서, `--max-workers=1`, 5/20분 timeout, benchmark N/A가 명시됨. 추가 수정 없음. |
| Stability | PASS | JDBC rollback/재시도/timeout/skip 경계와 retry-green 분리가 명시됨. 추가 수정 없음. |
| Security | PASS | Exposed BOM 1.6.1 fail-closed, exact R2DBC driver exclusion, upstream checksum/signature, Pbkdf2Hasher 실제 pepper 검증, JSON bind/log scan이 명시됨. 추가 수정 없음. |
| Operator/Ops | PASS | `.github/workflows/ci.yml`의 `consumer-fixture-jdbc` exact-head job, graph/compile/test/checksum artifact, `${{ github.sha }}`·`${{ github.run_attempt }}`와 고정 stage가 명시됨. 추가 수정 없음. |
| Developer/API | PASS | 독립 fixture 선행 후 catalog/BOM, TDD, 전체 검증 순서가 실행 가능하며 published 좌표와 task 명령이 구체적임. 추가 수정 없음. |
| User/caller | PASS (통합 보완) | 독립 lane의 문서·migration 경계 지적을 plan에 반영하고 same-version 범위, 1.6.0→1.6.1 미검증, old verifier 후 migration을 README 계약으로 고정함. 재검토 결과를 main session에서 read-back함. |

초기 리뷰에서 발견된 P1/P2/P3는 모두 수정 후 해당 lane 또는 main-session read-back으로 재확인했다. 별도 architecture 보조 리뷰도 exact driver 좌표와 spec→plan 순서를 PASS로 확인했다.

## 요구사항 추적성

| 요구사항 | 설계 근거 | 계획 근거 | 검증 증거 |
|---|---|---|---|
| Exposed 1.6.1 전역 정렬 | catalog/BOM 및 selected-version fail-closed | Task 2 | dependency graph/insight와 full build |
| standalone published consumer | fixture root settings 제외, Central만 허용, verification metadata | Task 1 및 fixture CI | graph, checksum, compile/run, CI artifact |
| Hasher 회귀 | truth table, 실제 BCrypt/Pbkdf2Hasher, migration 경계 | Task 3 | RED/GREEN, appender scan |
| JSON 안전성 | injection payload, bind placeholder, `stringLiteral` 금지 | Task 3 | generated SQL assertion |
| 문서·운영 증거 | 한영 README/CHANGELOG, retry evidence | Task 4/5 | locale parity, exact-head artifact |

## Writer gate (SPW-01~05)

- **SPW-01 PASS:** 대상 독자, issue 범위, source/plan/evidence 경계를 고정했다.
- **SPW-02 PASS:** fixture 좌표, command, expected exit, failure stop point와 rollback 순서를 명시했다.
- **SPW-03 PASS:** Korean terminology audit 결과 `findings=0`.
- **SPW-04 PASS:** 각 acceptance criterion을 spec section과 plan task에 연결했다.
- **SPW-05 PASS:** `git diff --check`, placeholder scan, artifact naming read-back을 완료했다.

## 구현 전 남은 검증

- fixture의 실제 1.6.1 POM/JAR/DAO graph와 upstream checksum/signature 대조
- Hasher/JSON targeted RED→GREEN 및 전체 Gradle test/detekt
- exact-head CI fixture job과 artifact read-back

현재 단계 상태: **DONE — 설계·계획 리뷰 게이트 PASS; 구현은 승인 후 진행 대기**.
