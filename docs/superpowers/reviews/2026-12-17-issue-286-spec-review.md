# 이슈 #286 설계 리뷰

- 대상: `docs/superpowers/specs/2026-12-17-issue-286-mysql-vector-consumer-design.md`
- 기준: 현재 `origin/develop`, `bluetape4k-exposed` #1007 production API, Exposed 1.6.1
- 리뷰 방식: performance, stability, security, operator/ops, developer/API,
  user/caller 여섯 관점과 main-session integration을 같은 근거에 대해 수행
- writer gate: SPW-01~05 PASS (Korean technical register, source traceability,
  final read-back 포함)

| 관점 | 근거 확인 | 결과 | 필요한 조치 |
| --- | --- | --- | --- |
| performance | MySQL container는 `MYSQL_VECTOR_RUN` opt-in이며 fixture Gradle process에서 `maxParallelForks=1`로 순차 실행하도록 명세  테스트는 필요한 round-trip만 수행 | PASS | 없음 |
| stability | typed `MySQLContainer` 단일 소유자, schema create/drop, no-transaction guard, dimension mismatch, Docker 오류 분류가 명시됨 | PASS | 없음 |
| security | capability report에서 credential/URL query 제거, HeatWave branch는 explicit env 조건, graph에 local repository 금지 | PASS | 없음 |
| operator/ops | 기본/opt-in 실행 matrix, report 경로, strict provenance, retry-green 비승격과 재현 명령이 명시됨 | PASS | 없음 |
| developer/API | #1007 공개 함수와 Exposed `v1` namespace, published-only fixture 경계, 대안 비교가 실제 소스와 일치 | PASS | 없음 |
| user/caller | EN/KO README, MySQL-only/Oracle·pgvector 제외, lazy registration과 지원 조건을 소비자 관점으로 설명 | PASS | 없음 |

## 통합 판정

중복된 finding은 없었다. “table 선언은 transaction 밖에서 가능하지만
column SQL/binding/distance는 지원 transaction이 필요하다”는 경계를
모든 관점에서 동일하게 유지했다. Workshop root include를 제외하고
published graph를 별도 fixture로 고정한 결정은 #286의 목적과 일치한다.
새로운 사용자 결정이 필요한 scope 변경은 없다.

| Priority | 상태 |
| --- | --- |
| P0 | 0 |
| P1 | 0 |
| P2/P3 | 0 (추가 follow-up 없음) |

**Step 2-R: PASS**
