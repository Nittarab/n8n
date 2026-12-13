# n8n CLI Unit Vitest pool benchmark (forks vs vmThreads)

Benchmark harness for the n8n **CLI Unit Tests** lane (`unit-test-cli` in
`.github/workflows/test-unit-reusable.yml`) at the immutable upstream SHA.

## Pinned source

- Upstream: `n8n-io/n8n`
- SHA: `62f9362faa80d5e1bc160641f6c78eebc75050ef`
- Node `26.14.0`, pnpm `12.4.2`, Vitest `5.0.1`

## Arms (single intentional change)

| Arm | Effective pool | maxWorkers | Patch |
|-----|----------------|------------|-------|
| baseline | `forks` | `50%` (shared `@n8n/vitest-config/node.ts`) | none |
| treatment | `vmThreads` | `50%` (same) | `vmthreads.patch` |

The patch changes exactly one line in `packages/cli/vitest.config.base.ts`:

```diff
-		pool: 'forks',
+		pool: 'vmThreads',
```

`vmThreads` keeps per-test-file isolation (worker threads + vm isolate), so the
load-bearing isolation comment in that file (mock state in the `@n8n/di`
Container must not leak across files) still holds; this benchmark measures
whether the pool swap is a safe, worthwhile change.

## Deviations from the upstream `unit-test-cli` job (documented)

- Runner: `ubuntu-latest` (standard hosted 4-vCPU) replaces
  `blacksmith-4vcpu-bmi-n8n`, per task directive.
- The upstream job overrides the shared 50% cap with
  `VITEST_MAX_WORKERS="$(nproc)"` and shards into 2 (`VITEST_SHARD=1..2/2`).
  Per the task directive to keep the shared `node.ts` 50% `maxWorkers` and the
  full lane, this harness omits both, so each arm runs the full cli unit suite
  with `maxWorkers: '50%'` (2 workers on a 4-vCPU runner).
- Optional stats/telemetry, Codecov, and remote services are excluded.
- Coverage is disabled in both arms (`COVERAGE_ENABLED=false`).

## Measurement

- Wall time: `date +%s%3N` around the janitor test-run command only.
- Job time: the Actions API `started_at`/`completed_at` of each job (excludes queue).
- Memory: 1 s sampler for the whole measured step, two comparable series:
  cgroup v2 `memory.current` when the runner exposes a cgroup (with
  `memory.max` limit and `memory.peak` if present), and aggregate RSS of every
  process on the runner (whole process tree) via `ps -eo rss=`.
- Test counts/parity: the JUnit report written by the shared vitest config
  (`packages/cli/junit.xml`) plus the vitest summary in the raw log.
- Each job records runner image/version, CPU model/count, RAM, nproc, node/pnpm
  versions and the effective pool/`maxWorkers` in `results/runner-info.txt`.

## Safety

- Orphan branch `benchmark/vitest-vmthreads`; no inherited workflows.
- Triggered only by push to this exact branch or manual `workflow_dispatch`.
- `permissions: {}` (read-only token, no id-token/contents/packages).
- `persist-credentials: false` on every checkout.
- Standard free GitHub-hosted `ubuntu-latest` runners only; no self-hosted/paid
  runners, no secrets, no external reporting, no deployments, no schedules.

## Files

- `.github/workflows/benchmark-cli-unit.yml` — the benchmark workflow.
- `vmthreads.patch` — the single treatment patch (reviewable).
