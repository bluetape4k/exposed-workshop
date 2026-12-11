# Issue #283 구현 계획 최종 검토

## 검토 범위와 기준

- 대상 계획: [`2026-12-11-issue-283-jdbc-r2dbc-boundary-plan.md`](../plans/2026-12-11-issue-283-jdbc-r2dbc-boundary-plan.md)
- 대상 계획 SHA-256: `743839683c490e1ae0dc8fafe4bc7557724edb00199e3e7ccc507738d0bf6256`
- 동반 교훈: [`2026-12-11-gradle-composite-identity-and-artifact-provenance.md`](../lessons/2026-12-11-gradle-composite-identity-and-artifact-provenance.md)
- 검토 기준: Issue #283의 승인된 범위와 설계, 현재 workshop fixture/CI, Gradle 9.9.3 API 문서, GitHub Actions run/job/artifact API 문서
- 로컬 기준선: `feat/issue-283-jdbc-r2dbc-boundary` / `8b1682962f6da2b0d7f8f74f778aa56f72da6e64`
- 계획 검토 범위: 계획과 교훈 문서만. 구현, Gradle 빌드·테스트, README parity 실행, CI 실행은 하지 않았다.

이 보고서는 최종 계획 해시를 현재 세션에서 읽고 검토한 inline fallback review다. 기존 native review 결과는 아래에 원래 검토 해시와 함께 기록한다. 계획이 수정된 뒤 완료한 것으로 보거나 새 최종 해시의 독립 reviewer attestation으로 취급하지 않는다.

## Reviewer 경로와 모델 정보

최종 계획 hash에서 Developer/API는 `code-reviewer`, Build/CI는 `verifier`의 기존 reviewer handle을 재사용해 다시 읽기 전용 검토를 요청했다. Developer/API의 첫 재요청은 사용량 제한 오류를 반환했다. 60초 대기 후 같은 handle로 한 번 더 시도했으나 이 보고서를 작성할 때까지 verdict가 도착하지 않았다. Build/CI도 같은 기존 handle로 요청했으나 결과를 받지 못했다. 따라서 이 두 재검토는 완료된 독립 리뷰로 계산하지 않는다. 원래 exact-head 예약은 native agent를 시작하기 전에 취소됐고, receipt에는 그 취소 증거가 남아 있다.

재요청에는 같은 reviewer handle과 canonical role route를 사용했다. 현재 `AGENTS.md`의 역할 표는 두 역할을 `gpt-6-luna` / `max`로 설정하지만, receipt에는 개별 native 실행 모델이 기록되지 않는다. 따라서 특정 모델이 실제 subagent 실행에 사용됐다고 주장하지 않는다. 완료되지 않은 lane과 기존 실패 기록을 보존한다.

이 repository lane은 1인 개발자 범위다. workflow는 live human-review subgate를 `N/A (single-developer lane)`로 기록하게 하고, 독립 reviewer 실행이 unavailable이면 main-session inline fallback으로 계속 진행하게 한다. 따라서 이 plan review의 inline verdict는 유효한 fallback이며 독립 attestation을 주장하지 않는다. 사용자가 이 workflow 규칙을 지적했고, 교훈 문서에 같은 재발 방지 규칙을 추가했다.

## 이전 native review 결과와 조치

이전 완료 native review들은 계획 SHA-256 `d1e1287b56fa2add7611de5f6162fbc66a0e75fe2869e2d50d784508aa276709`을 검토했다. 이 finding들은 수정 방향을 정하는 근거이며 현재 계획의 최종 판정은 아래 exact-hash inline review에 따른다.

| 관점 | 기존 결과 | 주요 finding | 최종 계획의 disposition |
|---|---|---|---|
| Security | P0=0, P1=3, P2=3 | 알 수 없는 component identifier를 `mapNotNull`로 누락할 수 있음; Bluetape 좌표만 고정하면 새 외부 dependency edge가 빠짐; PR workflow가 만든 status는 위조 가능함 | component 종류를 좌표 변환 전에 fail-closed 분류하고 전체 선택 G:A:V/edge closure와 비교한다. PR artifact는 diagnostic-only로 한정하고 trusted verifier를 별도 선행 issue 범위로 둔다. 정확한 bytes 서명·signer/subkey·key digest, hop별 redirect 검사, upload action full SHA pin도 계획에 반영했다. |
| Performance | P0=0, P1=0, P2=5 | metadata/edge/request/byte/time 상한; artifact hash streaming; 전체 요청·bytes·실행시간 accounting; runtime/query N/A와 CI 비용 분리; 중복 로그·receipt 제한 | node/depth/edge/request/response/artifact/time 한도, streaming hash, 관측량과 CI 실행비용 기록, log와 evidence bundle 상한을 명시했다. |
| Stability/Ops | P0=0, P1=1, P2=4 | graph runner와 finalizer의 receipt 경로 불일치; cache-dependent 검사의 실행 순서; timeout/cancellation; candidate 교체·rollback; required evidence upload/read-back | 동일한 명시적 receipt 경로를 전달하고, online resolution/postflight 뒤에만 dependent 검사를 실행한다. timeout/cancellation을 구분하며 candidate를 atomic replace/restore한다. 필수 bundle과 exact run attempt read-back을 계획했다. |
| User/Caller | P0=0, P1=0, P2=3, P3=1 | bilingual README 명령 parity 누락; 부적합한 `clinic-appointment` 용어 audit; composite identity의 두 비교가 불명확; CI read-back은 후속 delivery 단계 | ordered command parity와 argument 변경 self-test를 추가했다. clinic 규칙은 적용하지 않는다. 두 identity 비교를 모두 적었다. exact-head CI read-back은 후속 구현 PR/CI 단계라고 분리했다. |

## 최종 계획 exact-hash inline 검토

최종 SHA-256 `743839683c490e1ae0dc8fafe4bc7557724edb00199e3e7ccc507738d0bf6256`에서 다음 관점을 다시 읽었다.

- **Security:** component·dependency edge 누락, 전이 dependency 승인, snapshot hash/signature와 signer 신뢰, redirect, PR 자체 보고를 확인했다. 알 수 없는 component/edge는 실패하고, payload와 독립된 signer trust가 필요하며, PR status는 attestation으로 설명되지 않는다.
- **Performance:** traversal·network·artifact·log budget, streaming digest, online/오프라인 Gradle 단계와 실제 CI 비용 측정을 확인했다. runtime/query benchmark만 N/A이며 CI 비용은 측정 대상으로 남아 있다.
- **Stability/Ops:** retry outcome 정규화, `not_run`, timeout/cancellation, atomic write/rollback, receipt 경로 일치, artifact 미생성의 한계를 확인했다. 강제 runner 종료 때 artifact 부재를 성공으로 추정하지 않는다.
- **Developer/API:** Gradle component 분류, root project의 `buildTreePath`와 `projectPath` 비교, `ResolvedDependencyResult` edge와 unresolved result 처리, `ResolvedArtifactResult` URL 한계를 확인했다. configured URL을 실제 네트워크 응답 URL로 오인하지 않는다.
- **Build/CI:** 초기 receipt 완전성 예시, run identity 명칭, exact attempt/job/source-head 조회, artifact 선택과 크기/파일 경계, dependent check 선행 조건을 검토했다. 초기 `evidenceCompleteness`를 `null`로 고치고 `runHeadSha`와 PR source head를 분리했다. run attempt, attempt jobs/steps, run artifact API를 조회하며 artifact는 경로 allowlist·파일 종류·총 크기 상한으로 검사한다.
- **User/Caller와 lesson:** `newSuspendedTransaction`의 `JdbcTransaction` 근거, JDBC/R2DBC API 구분, README ordered command parity, lesson의 재발 방지 규칙과 현재 구현을 혼동하지 않는 표현을 확인했다.

### 최종 발견 및 disposition

| 심각도 | 위치/항목 | 발견 | 조치 |
|---|---|---|---|
| P2 | Task 3 초기 status schema | 결과 파일이 아직 없는 초기 receipt가 `evidenceCompleteness.complete=true`로 표시되어 finalizer의 완전성 정의와 충돌했다. | 초기값을 `null`로 바꾸고 finalizer에서만 결과·prerequisite를 기준으로 계산한다. |
| P2 | Task 3 run identity/read-back | `GITHUB_SHA`를 `workflowSha`라고 부르고 현재 PR head를 조회하면 당시 실행 head와 혼동할 수 있었다. `gh run view` 예시는 필요한 API job/step identity를 직접 확인하지 않았다. | 필드를 `runHeadSha`로 고치고 exact run attempt API의 workflow path/run head/연결 PR source head, attempt별 jobs API의 job/step 결과, run artifact 목록을 서로 대조한다. |
| P2 | Task 3 artifact read-back | download된 bundle의 경로·파일 종류·압축 전후 크기를 제한하는 검사기가 파일 지도에 없었다. macOS shell에서 `sha256sum`도 기본 제공되지 않는다. | bundle verifier와 failure-path test를 계획에 추가하고 32 MiB artifact/16 MiB unpacked bundle cap을 명시했다. receipt digest 비교는 `shasum -a 256`으로 바꿨다. |
| P2 | Task 1 approved closure schema | `approved-dependency-closure.json`의 필드와 edge encoding이 Kotlin assertion 예시와 기계적으로 맞는지 명시되지 않았다. | `schemaVersion`, configuration, sorted coordinates, sorted JSON tuple edge strings, metadata provenance 필드를 고정하고 예시도 같은 JSON tuple encoding을 사용하게 했다. |

모든 발견을 계획에 반영했다. 최종 계획에서 남은 P0/P1은 없다. 단, protected default-branch trusted verifier와 required check는 구현·배포되지 않았으며 별도 issue/PR로 먼저 다뤄야 한다. 따라서 계획은 현재 CI artifact를 diagnostic evidence로만 분류하고 security attestation이나 merge gate라고 주장하지 않는다.

## Inline verdict

Inline verdict: PASS; P0=0, P1=0.

이 verdict는 이 세션에서 수행한 inline review에 대한 판정이다. Developer/API 및 Build/CI의 중단된 native review를 독립 완료로 바꾸지 않는다. 원래 취소된 미파견 예약 중 세 건에는 workflow가 요구하는 `reservation-expired` evidence가 없다. workflow receipt의 terminal-lane closeout은 이 문서 판정과 별도로 검증해야 한다.

## 문서 품질 DoD

- **SPW-01 — 목적·독자·근거:** Issue #283 구현 계획과 companion lesson, 현재 source, Gradle/GitHub API 문서, 확인되지 않은 snapshot/signing 값과 trusted-verifier 선행 조건을 기록했다.
- **SPW-02 — artifact contract:** plan은 dependency order, 파일, 실행 명령, 예상 결과, 실패 경로, rollback, scope/approval boundary를 포함한다. lesson은 맥락·판단·결과·재발 방지를 담는다. review는 범위·해시·심각도·disposition·한계를 담는다.
- **SPW-03 — 한국어 기술 문체:** 사실과 불확실성을 보존하고 API명·명령·식별자를 그대로 둔다. prose에서 상태와 책임 경계를 구분한다.
- **SPW-04 — 기술 의미와 추적성:** 승인된 설계 기준을 plan task와 연결하고, review finding마다 수정 위치 또는 범위 밖 선행 조건을 연결했다.
- **SPW-05 — 최종 재독:** 계획·lesson·이 보고서를 커밋 직전에 다시 읽고 Markdown 구조, 링크, code fence와 findings disposition을 확인한다.
- **KO-01–KO-06:** 의미·근거·자연스러운 문장·기술 register·voice·모든 reader-facing surface를 검토한다.
- **KO-07:** 현재 용어 감사기의 기본 series는 `clinic-appointment`이며 이 문서에 적용할 ruleset은 없다. 세 문서에 기본 감사를 실행했을 때 기술 문맥의 `snapshot`에 대해 3건이 검출됐고, clinic 전용 대체 문구 제안은 이 문맥에 맞지 않았다. 이 결과는 통과로 세지 않고 수동 용어 검토를 기록한다.

## 남은 경계

- **Trusted CI:** 별도 trusted verifier 이슈/PR은 아직 등록되지 않았다. 등록·배포되기 전까지 #283 artifact는 diagnostic-only다.
- **실행 범위:** 이 단계에서는 코드, README, workflow, build, project test, CI, PR, push, merge를 실행하지 않았다.
- **Review provenance:** 이전 계획의 여섯 관점 inline review를 최신 계획 hash에 맞춰 재확인하고, closure schema/encoding 변경을 delta 검토했다. 과거 완료 native review는 이전 계획 hash에서만 유효한 독립 evidence다. 현재 Developer/API 재요청은 사용량 제한 뒤 재시도했으나 verdict 미도착이고, Build/CI 재요청도 verdict를 받지 못했다. 1인 개발자 workflow에서는 inline fallback을 적용하므로 이 unavailable 결과만으로 delivery를 막지 않는다. workflow receipt의 현재 `PENDING`은 최초 미파견 취소 증거와 component/check/main-verification 등록이 빠진 데서 발생한다.
