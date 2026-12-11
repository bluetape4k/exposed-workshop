# Gradle composite identity와 artifact provenance 검증

## 맥락

`exposed-workshop#283`의 JDBC consumer 계획은 published dependency graph에서 R2DBC DAO와 모든 project/file/opaque dependency를 거부해야 한다. 계획 초안은 `ProjectComponentIdentifier`의 composite identity를 명시하지 않았고, Gradle이 계산한 저장소 URL을 실제 artifact 출처처럼 기록할 여지가 있었다. transitive dependency 전체 closure를 승인하지 않으면 snapshot BOM이 새 non-Bluetape dependency를 넣어도 artifact checksum이 처음 관측된 뒤 통과할 수 있다. PR workflow가 만든 aggregate status도 독립적인 CI attestation은 아니다.

## 판단과 결과

- 같은 build의 project 비교는 `component.buildTreePath == project.buildTreePath`와 `component.projectPath == project.path` 두 조건을 모두 확인한다. included-build root도 `projectPath == ":"`일 수 있으므로 둘 중 하나라도 빠지면 다른 build의 root를 현재 consumer로 오인할 수 있다. 계획은 같은-build subproject와 included-build root negative control을 둔다. 근거: [ProjectComponentIdentifier API](https://docs.gradle.org/9.9.3/javadoc/org/gradle/api/artifacts/component/ProjectComponentIdentifier.html), [Project API](https://docs.gradle.org/9.9.3/javadoc/org/gradle/api/Project.html).
- Graph component를 `mapNotNull`로 조용히 버리지 않는다. 지원하는 project/module identifier를 분류하고, file/flatDir/opaque/unknown identifier는 좌표 변환 전에 실패시킨다. Artifact digest는 streaming으로 계산하고 크기 제한을 적용한다.
- `ResolvedArtifactResult`는 artifact 파일을 제공하지만 repository나 HTTP URL chain을 제공하지 않는다. `configuredRepositoryUrl`과 `configuredArtifactUrl`은 Gradle 설정값으로 보존하고, 별도 fetcher는 요청마다 redirect의 모든 hop을 기록한다. 기본은 redirect 거부이며 필요한 redirect는 HTTPS, 승인 host, 동일 Maven path, hop 상한을 전부 만족해야 한다. 최종 URL만 확인하면 중간의 host 변경이나 HTTPS downgrade가 숨을 수 있다. 근거: [ResolvedArtifactResult API](https://docs.gradle.org/9.9.3/javadoc/org/gradle/api/artifacts/result/ResolvedArtifactResult.html).
- Snapshot dependency 안전성은 Bluetape artifact list만 고정해서 완성되지 않는다. 승인한 전체 G:A:V와 dependency edge closure와 비교하고, 정확한 artifact bytes에 대한 detached signature, 허용 signer/subkey와 key digest를 확인한다. Metadata/request/byte/time 한도와 streaming artifact hashing도 적용한다.
- PR workflow가 만든 `status.json`은 그 PR workflow 코드가 바꿀 수 있으므로 diagnostic evidence로만 취급한다. 정확한 run/head/job와 downloaded files를 독립적으로 검증하는 required check는 protected default-branch workflow가 배포된 뒤에만 authoritative가 된다. 현재 workshop에는 그런 verifier가 없어 별도 선행 issue로 기록한다.
- 1인 개발자 lane에서 독립 reviewer 실행이 실패하면 `$bluetape-workflow`의 bounded recovery 뒤 main-session inline review로 계속 진행한다. exact-head findings, P0/P1, 검증 증거와 reviewer/model provenance를 보고서에 남기고, 실패한 native lane은 `lane-resolve --inline-report`로 원래 상태를 보존해 기록한다. inline 결과는 별도 reviewer attestation이라고 표현하지 않는다. reviewer가 unavailable하다는 이유만으로 새 reviewer loop를 계속하거나 delivery를 막지 말고, 남은 CI·문서·artifact gate를 진행한다. 이 규칙은 본 작업 중 독립 리뷰 부재를 blocker로 취급한 뒤 사용자가 workflow fallback을 지적한 데서 확인했다.
- `GITHUB_SHA`는 run의 checkout/head SHA를 뜻하므로 receipt에서는 `runHeadSha`로 기록한다. workflow 파일 경로는 exact run attempt API에서 읽고, 그 응답의 연결된 PR에서 source head를 가져온다. `gh pr view`의 현재 head만 읽으면 run 당시 head와 달라질 수 있다. Attempt별 job/step 결과는 [run attempt API](https://docs.github.com/en/rest/actions/workflow-runs#get-a-workflow-run-attempt)와 [attempt별 jobs API](https://docs.github.com/en/rest/actions/workflow-jobs#list-jobs-for-a-workflow-run-attempt)에서 확인한다. Artifact API는 run 기준 목록이므로 이름에 run attempt를 넣고 정확히 하나인지 검사한다. 로컬 checksum 비교에는 macOS에서도 있는 `shasum -a 256`을 쓴다.
- CI artifact read-back은 implementation PR/CI의 별도 delivery 단계다. 계획 작성과 문서 검증 중에 완료한 것으로 표시하지 않는다. Read-back은 정확한 run attempt, workflow/job, source head, 각 graph check/log, JUnit count, receipt hash와 파일 내용을 읽는다. Bundle을 untrusted input으로 취급해 허용 경로, 일반 파일, 파일 수와 전체 크기를 검사한 뒤 파싱한다.

구체적 실행 순서와 검증 기준은 [#283 구현 계획](../plans/2026-12-11-issue-283-jdbc-r2dbc-boundary-plan.md)과 [이슈 #283](https://github.com/bluetape4k/exposed-workshop/issues/283)에 기록한다.

## 재발 방지

1. Gradle project component를 검사할 때 `component.buildTreePath == project.buildTreePath`와 `component.projectPath == project.path`를 각각 확인하고 project, included-build, file, flatDir의 negative control을 둔다.
2. 설정에서 계산한 repository/artifact URL을 실제 다운로드 출처라고 부르지 않는다. 설정 URL과 ordered HTTP redirect chain을 분리해 기록하고 각 hop을 검증한다.
3. BOM/DAO의 Bluetape 좌표뿐 아니라 선택된 전체 dependency G:A:V와 edge를 승인 baseline과 비교한다. New edge는 자동 승인하지 않는다.
4. CI result와 logs는 PR이 만들 수 있음을 고려한다. protected verifier가 설치되기 전에는 status artifact를 attestation이나 required check로 설명하지 않는다.
5. CI helper receipt를 수정할 때는 target worktree의 `pwd`와 receipt를 확인한다. Helper 호출이 실패하면 retry 전에 같은 worktree에서 receipt를 다시 검증하고, `--expected-head`에는 Git SHA가 아니라 직전 `mutation-check`가 반환한 receipt checksum을 쓴다.
6. 1인 개발자 lane의 reviewer unavailability는 bounded inline fallback으로 처리한다. 정확한 head와 verdict를 검증하고, fallback provenance를 명시하며, native receipt 상태를 성공으로 바꾸지 않는다. 남은 적용 가능 gate는 계속 진행하고, workflow receipt가 불완전하면 그 구체적인 증거 결손을 이유로 `PENDING`을 기록한다.

## 검증 및 범위

계획은 Gradle 9.9.3 공식 API 문서, GitHub Actions run/job/artifact REST API 문서와 현재 workshop source를 대조해 수정했다. 초기 receipt 완전성의 모순, workflow 파일 SHA와 run head 혼동, 현재 PR head를 run 당시 source head로 오인할 수 있는 read-back 예제를 고쳤다. 리뷰에서 발견한 계획 누락을 보강했고, 사용자-facing 계획/lesson은 한국어 naturalness checklist로 검토한다. `clinic-appointment` 용어 ruleset은 workshop README와 무관하므로 사용하지 않는다. 구현 코드, build, 테스트, README parity test 또는 CI는 실행하지 않았다. 이 교훈은 설계·계획 단계에서 발견한 누락만 다루며 구현의 동작을 증명하지 않는다.
