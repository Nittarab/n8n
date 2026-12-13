# n8n CLI Unit Vitest pool benchmark (forks vs vmThreads)

Benchmark harness for the n8n **CLI Unit Tests** lane (`unit-test-cli` in
`.github/workflows/test-unit-reusable.yml`) at the immutable upstream SHA,
using the exact upstream invocation.

## Pinned source

- Upstream: `n8n-io/n8n`
- SHA: `62f9362faa80d5e1bc160641f6c78eebc75050ef`
- Node `26.14.0`, pnpm `12.4.2`, Vitest `5.0.1`

## Arms (single intentional change)

| Arm | Effective pool | Workers | Shards | Patch |
|-----|----------------|---------|--------|-------|
| baseline | `forks` | `$(nproc)` (upstream override) | 1/2, 2/2 | none |
| treatment | `vmThreads` | `$(nproc)` | 1/2, 2/2 | `vmthreads.patch` |

The patch changes exactly one line in `packages/cli/vitest.config.base.ts`:

```diff
-		pool: 'forks',
+		pool: 'vmThreads',
```

## Upstream invocation reproduced

- `VITEST_MAX_WORKERS="$(nproc)" node packages/quality/testing/janitor/dist/cli.js test-run --full-task=test:unit --scoped-task=test:unit:changed --filter=n8n --only --summarize`
- `VITEST_SHARD=1/2` and `VITEST_SHARD=2/2` (one job each, in parallel)
- `COVERAGE_ENABLED=true` (the real mode for PR/master `unit-test-cli`; merge-queue
  runs set it false), `COVERAGE_SCOPE=all`, `VITEST_RETRY=0`,
  `NODE_OPTIONS=--max-old-space-size=7168`
- Fresh caches in every job (no turbo/pnpm cache is shared between jobs or arms)

## Pair design

One workflow run per pair. The first arm's two shard jobs run in parallel; the
opposite arm's jobs have `needs: [first-arm]` and `if: always()`, so they start
only after **both** first-arm shards settle, even on failure. `first_arm` is a
dispatch input, so pairs alternate AB, BA, AB, BA, AB. Every job has a bounded
timeout (job 30 min, test step 25 min, matching upstream's 30 min job timeout)
and streams 1 s memory samples (`MEMSAMPLE ...`) to the job log so the memory
trajectory survives a runner shutdown.

## Deviations (documented)

- Runner: `ubuntu-latest` (standard hosted 4-vCPU) replaces
  `blacksmith-4vcpu-bmi-n8n`, per task directive. Both arms use it.
- Optional stats/telemetry, Codecov upload and remote services are excluded.
- No github cache actions are used (fresh state in both arms).

## Safety

- Orphan branch `benchmark/vitest-vmthreads`; no inherited workflows.
- Triggered only by push to this exact branch or manual `workflow_dispatch`.
- `permissions: {}` (read-only token, no id-token/contents/packages).
- `persist-credentials: false` on every checkout.
- Standard free GitHub-hosted `ubuntu-latest` runners only; no self-hosted/paid
  runners, no secrets, no external reporting, no deployments, no schedules.

## Files

- `.github/workflows/benchmark-cli-unit.yml` - the benchmark workflow.
- `vmthreads.patch` - the single treatment patch (reviewable).
- `collect-results.py` - assembles `results.json` (JUnit counts + suite list,
  lcov totals/hash, timing, memory, runner info).
