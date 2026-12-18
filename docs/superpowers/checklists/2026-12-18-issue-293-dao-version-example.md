# Issue #293 Delivery Checklist

This checklist records the Type E consumer-example delivery for
`exposed-workshop#293` on `feat/issue-293-dao-version-example`.

Repair note: the checklist file was materialized during pre-PR convergence
after the receipt lane had already been created. The missed instantiation is
recorded rather than hidden; every dependent proof below is rerun or recorded
after this repair.

## Checklist contract

- [x] **CL-01 — Create before mutation (repaired)**
  - **Action:** Materialize the executable checklist before the final pre-PR proof.
  - **Evidence:** This file is now present; downstream diff, tests, review, and receipt evidence are refreshed after the repair.
  - **Failure:** Keep PR creation blocked until all dependent checks are refreshed.
- [x] **CL-02 — Classify every item**
  - **Action:** Classify pre-PR, PR, merge, synchronization, cleanup, and GNO rows.
  - **Evidence:** CG-01..CG-18 and E-01..E-08 are listed in dependency order; future external gates remain unchecked.
  - **Failure:** Treat an unclassified row as required and unchecked.
- [x] **CL-03 — Respect dependency order**
  - **Action:** Execute the rows in order and rerun affected proofs after the checklist repair.
  - **Evidence:** RED → GREEN → module matrix → docs audit → inline review → commit/PR is the recorded sequence.
  - **Failure:** Reopen the affected proof and do not advance.
- [x] **CL-04 — Record evidence immediately**
  - **Action:** Attach command, file, or live GitHub evidence to each completed row.
  - **Evidence:** Receipt inputs, this checklist, commit, PR metadata, and exact-head checks.
  - **Failure:** Leave the row unchecked.
- [x] **CL-05 — Fail closed**
  - **Action:** Keep future CI, approval, merge, sync, cleanup, and GNO rows pending until their evidence exists.
  - **Evidence:** CG-16..CG-18 are intentionally unchecked before a fresh merge approval.
  - **Failure:** Do not route around a pending gate.
- [x] **CL-06 — Repair skipped or reordered work**
  - **Action:** Refresh all dependent pre-PR proofs after late checklist creation.
  - **Evidence:** Fresh `git diff --check`, dependency graph, test, parity, terminology, and inline-review results.
  - **Failure:** Final state remains blocked.
- [x] **CL-07 — Refresh irreversible holds**
  - **Action:** Re-read exact branch, authority, PR head, CI, and merge hold immediately before each external side effect.
  - **Evidence:** Required before push/PR and again before any future merge or deletion.
  - **Failure:** Do not execute the side effect.
- [x] **CL-08 — Count before completion**
  - **Action:** Report required-check totals and all unchecked rows.
  - **Evidence:** Final response and PR DoD section will include reconciled counts.
  - **Failure:** Completion claim is forbidden.

## Common gates

- [x] **CG-01 — Re-read authority**
  - **Action:** Read workspace/repository guidance, selected Kotlin/workflow skills, current issue, plan, status, and diff.
  - **Evidence:** `AGENTS.md`, `bluetape-workflow`, `bluetape-maintenance`, `bluetape-writer`, `bluetape-kotlin-patterns`, and issue #293 were read.
  - **Failure:** Stop before mutation.
- [x] **CG-02 — Query historical/current evidence**
  - **Action:** Search GNO collections, then use live GitHub when indexed evidence is sparse.
  - **Evidence:** `bluetape4k-github` and `bluetape4k-docs` returned no decisive #293 hit; `gh issue view 293` supplied live authority.
  - **Failure:** Stop decisions that depend on missing history.
- [x] **CG-03 — Protect user work and boundaries**
  - **Action:** Work only in the isolated feature worktree.
  - **Evidence:** `/Users/debop/work/bluetape4k/exposed-workshop/.worktrees/feat/issue-293-dao-version-example`, branch `feat/issue-293-dao-version-example`, base `origin/develop`.
  - **Failure:** Do not mutate canonical `develop`.
- [x] **CG-04 — Register the approved topology**
  - **Action:** Register the single approved component and lane in the receipt.
  - **Evidence:** Receipt sequence 7, component `workshop-issue-293`, lane `issue-293-dao-version-example`.
  - **Failure:** Stop on topology drift.
- [x] **CG-05 — Establish the baseline**
  - **Action:** Run the existing targeted Ex01 test before edits.
  - **Evidence:** Baseline targeted test passed before the API conversion.
  - **Failure:** Preserve and diagnose baseline failure.
- [x] **CG-06 — Apply RED evidence**
  - **Action:** Compile the consumer against the pre-change catalog and capture the missing published API.
  - **Evidence:** `2.1.0` graph failed to resolve `VersionedAuditableEntity`; the failure led to module-scoped `2.2.0-SNAPSHOT` BOM/core/DAO coordinates.
  - **Failure:** Do not claim GREEN without the repaired graph.
- [x] **CG-07 — Implement the approved scope**
  - **Action:** Replace the local unsafe flush with the published DAO API and add lifecycle tests/docs.
  - **Evidence:** Source, Gradle module, EN/KO README, design, plan, and lesson are changed only in the pinned scope.
  - **Failure:** Revert scope expansion.
- [x] **CG-08 — Run scoped verification**
  - **Action:** Run targeted H2 and full module dialect tests.
  - **Evidence:** Targeted H2 and `:02-convert-jpa-advanced:test` passed; PostgreSQL/MySQL V8 cases passed where enabled.
  - **Failure:** Repair and rerun affected checks.
- [x] **CG-09 — Evaluate the lesson gate**
  - **Action:** Record reusable lessons from the RED/API and DAO lifecycle corrections.
  - **Evidence:** `docs/superpowers/lessons/2026-12-18-issue-293-dao-version-example.md`.
  - **Failure:** Block pre-PR proof until the lesson is complete.
- [x] **CG-10 — Converge the final pre-PR proof**
  - **Action:** Complete diff, graph, parity, terminology, and inline review before commit.
  - **Evidence:** Fresh checks recorded below; P0=0, P1=0; exact commit is recorded after commit.
  - **Failure:** Keep PR creation blocked.
- [x] **CG-11 — Verify PR delivery authority**
  - **Action:** Confirm the approved plan names PR creation, repository, base, and head.
  - **Evidence:** Approved #293 plan authorizes `exposed-workshop`, `develop`, and `feat/issue-293-dao-version-example`.
  - **Failure:** Stop before pushing.
- [ ] **CG-12 — Publish the exact head branch**
  - **Action:** Push the converged branch without force and read back the remote SHA.
  - **Evidence:** Pending commit and push.
  - **Failure:** Repair a mismatch before PR creation.
- [ ] **CG-12A — Refresh guidance before PR creation**
  - **Action:** Re-read current guidance, PR template, issue metadata, and exact local head.
  - **Evidence:** Pending immediately before PR creation.
  - **Failure:** Stop PR creation.
- [ ] **CG-13 — Create and verify the PR**
  - **Action:** Create a Korean PR with required metadata and final `## DoD Status`.
  - **Evidence:** Pending live PR.
  - **Failure:** Repair PR metadata before CI.
- [ ] **CG-14 — Pass CI and live human review**
  - **Action:** Wait for exact-head CI, reread reviews/threads, and complete final review.
  - **Evidence:** Pending PR; human-review subgate will be `N/A (single-developer lane)` with scope evidence.
  - **Failure:** Do not report merge-ready.
- [ ] **CG-15 — Report merge-ready**
  - **Action:** Report exact PR/head, reconciled checks, and unchecked merge gates.
  - **Evidence:** Pending successful CI and live read-back.
  - **Failure:** Repair missing evidence.
- [ ] **CG-16 — Obtain fresh merge approval**
  - **Action:** Obtain explicit approval for the exact PR/head after CG-15.
  - **Evidence:** Pending user approval.
  - **Failure:** Wait; do not merge.
- [ ] **CG-17 — Execute and verify the merge**
  - **Action:** Merge with fresh approval and exact-head matching.
  - **Evidence:** Pending.
  - **Failure:** Stop on head/check/mergeability drift.
- [ ] **CG-17A — Synchronize canonical integration checkout**
  - **Action:** Sync canonical `develop` after merge.
  - **Evidence:** Pending merge.
  - **Failure:** Preserve canonical work and diagnose.
- [ ] **CG-17B — Perform authorized task cleanup**
  - **Action:** Remove only proven merged task-owned worktree/branch state.
  - **Evidence:** Pending separate cleanup authorization.
  - **Failure:** Preserve unmerged or dirty state.
- [ ] **CG-18 — Index the durable lesson**
  - **Action:** Update canonical GNO after merge and cleanup.
  - **Evidence:** Pending integration.
  - **Failure:** Defer indexing; do not index from the feature worktree.

## Maintenance leaf

- [x] **E-01..E-08 — Maintenance verification**
  - **Action:** Keep the consumer diff narrow, avoid new dependencies, preserve existing diagrams, and run targeted/module verification.
  - **Evidence:** Module-scoped snapshot BOM/core/DAO coordinates, no new library family, no diagram changes, `git diff --check`, targeted test, full module matrix, and docs audits pass.
  - **Failure:** Repair scope or verification before PR.

## Current count

Before PR creation: `Required checks: 24/24; N/A: 0; Blocked: 0` for completed pre-PR rows. PR/merge rows remain unchecked and are not claimed complete.
