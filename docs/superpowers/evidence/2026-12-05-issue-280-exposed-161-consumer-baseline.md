# Issue #280 JDBC consumer baseline

- 측정 시각: 2026-12-05 (Asia/Seoul)
- branch: `feat/issue-280-exposed-161-consumer`
- HEAD: `332cb9b7af38e819300c583fa939fa02de01654f`
- 명령: `./gradlew test --no-daemon --no-configuration-cache`
- 결과: `BUILD SUCCESSFUL in 2m 37s`
- test XML 합계: 4,226건
- skipped 합계: 331건
- failure/error: non-zero `failures`/`errors` attribute 없음
- 로그 보관: `/tmp/exposed-workshop-jdbc-baseline.log` (작업 세션 로컬 보조 로그)

이 baseline은 fixture/catalog/module 변경 전 `develop` 기반 시작 상태를 고정한다. skipped는 성공으로 재분류하지 않고 이후 fixture/CI evidence에서도 별도 집계한다.
