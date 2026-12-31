# pstack customizations

This file lists the personal changes made on top of the Hermes port of upstream pstack. It exists only on the `main` branch.

- `upstream` holds the exact build output from agent-plugin-factory. Never edit it by hand.
- `main` is `upstream` plus the changes listed here. Hermes installs this branch.
- `git diff upstream main --` shows the full set of changes. The `--` is needed because macOS sees the `UPSTREAM` file and the `upstream` branch as the same name.
- Upstream is brought in by `python3 -m factory sync pstack` (scotu/agent-plugin-factory) with a merge. Never rebase or rewrite `main`, because `hermes plugins update` only fast-forwards.

Each change has one entry. The commits that implement or fix it start with its ID, for example `C-001: …`. When resolving a merge conflict, re-apply the **Intent**. Don't try to preserve the old wording.

## Principles

A clean merge only means no customization collided with upstream. New or reworded upstream text can still break these rules. Every file on `main` must follow them, including files no entry touches and files upstream adds later.

- **P-1 Lean by default (C-001 to C-005).** Duplicated agent work runs at pstack-economy's lean width unless the operator approves going wide. Duplicated work means races, best-of, same-prompt panels, repeated verification lanes, and periodic re-checks. Divided work runs as upstream wrote it. A recurring audit tick is the split tick. `/loop 1h` and ten lanes appear only as the going-wide form. A new duplicated-work pattern gets a row in pstack-economy's Lean widths. A new panel role also gets a lean default in setup-pstack.
- **P-2 Runs on Hermes.** Every tool, feature, skill, plugin, subagent type, model slug and path that a skill names either exists in this build or has a mapping in pstack-on-hermes. Nothing points at files the port drops. Fix this in agent-plugin-factory's port hook or overlay, so the fix reaches every later build.
- **P-3 Intents apply to the whole tree.** An entry's `Touches:` lists the files it edited. Its Intent is a rule for every file.

`tests/test_principles.py` checks what can be checked mechanically across the whole tree. Everything else is caught by the audit. `python3 -m factory audit pstack` writes `audits/<upstream sha12>.md`, with one row for every path the new upstream build changed. Read each diff, and each new file in full, against these principles. Then give every row a verdict:
- `complies`;
- `n/a`, for metadata with no behavior;
- `port`, when it was fixed in the factory's port hook or overlay;
- the `C-NNN` it was fixed under, adding the file to that entry's `Touches:`.

`python3 -m factory push pstack` refuses a new upstream build until that file is committed and complete.

Status is `active` or `retired`. Retire an entry when upstream covers it or it is no longer wanted, and keep it in the file as history.

Entry format:

```
## C-NNN — <skill>: <short title>  [active]
Intent: what must be true afterwards, written so it survives upstream rewording.
Why: the reason for the change.
Touches: skills/<name>/SKILL.md, ...
Check: how to confirm it still holds.
```

<!-- entries below, newest last -->

## C-001 — pstack-economy: lean-by-default spending policy  [active]
Intent: a pstack-economy skill defines lean widths for duplicated agent work (divided work untouched), per-task go-wide approval with a cost statement, tier routing over the setup-pstack inventory with the per-token rule, and the split audit tick procedure.
Why: upstream assumes cheap LLM calls; this profile pays through subscription quotas, self-hosted and per-token models.
Spec: https://github.com/scotu/agent-plugin-factory/blob/main/docs/specs/2026-10-04-pstack-economy-design.md
Touches: skills/pstack-economy/SKILL.md, skills/no-prose/SKILL.md, skills/poteto-mode/playbooks/eval.md, tests/test_skills.py
Check: python3 -m unittest tests.test_skills passes

## C-002 — pstack-on-hermes: route every fan-out through pstack-economy  [active]
Intent: pstack-on-hermes, which every pstack skill loads first, tells the agent to load and apply pstack-economy before any fan-out, loop, or role-model choice.
Why: one hook makes the economy policy reach all 47 skills without editing each.
Spec: https://github.com/scotu/agent-plugin-factory/blob/main/docs/specs/2026-10-04-pstack-economy-design.md
Touches: skills/pstack-on-hermes/SKILL.md
Check: python3 -m unittest tests.test_skills.OnHermesHookTest passes

## C-003 — setup-pstack: model inventory and lean panel defaults  [active]
Intent: setup-pstack proposes and confirms an inventory of every reachable model (cost class, tier, tools, executor), recommends parent/delegate/cron slots by cost, and writes lean defaults for duplicated-work panels (arena runners: parent, delegate; arena cross-judge pool: parent; interrogate reviewers: delegate).
Why: routing by cost needs to know each model's cost class and capability, and old 3-entry panel defaults made duplicated work the norm.
Spec: https://github.com/scotu/agent-plugin-factory/blob/main/docs/specs/2026-10-04-pstack-economy-design.md
Touches: skills/setup-pstack/SKILL.md, tests/test_skills.py
Check: python3 -m unittest tests.test_skills.SetupInventoryTest passes

## C-004 — poteto-mode: one live lane per distinct check  [retired]
Intent: multi-phase plans run one live-verification lane per distinct check (no repeats) and state "(N lanes)"; ten lanes only when going wide. check-plan.mjs accepts both phrasings and requires lanes numbered exactly 1..N.
Why: ten lanes repeat about five distinct checks; the repeats spend quota without adding coverage.
Spec: https://github.com/scotu/agent-plugin-factory/blob/main/docs/specs/2026-10-04-pstack-economy-design.md
Touches: skills/poteto-mode/scripts/check-plan.mjs, skills/poteto-mode/playbooks/multi-phase-plan.md
Check: python3 -m unittest tests.test_check_plan tests.test_principles.EconomyPrincipleTest passes; grep -c "Ten lanes" skills/poteto-mode/playbooks/multi-phase-plan.md prints 1
Retired: 2026-11-29. Upstream 0.15.48 rewrote multi-phase-plan.md without live lanes and deleted check-plan.mjs, so there are no lanes left to trim. The ten-lanes-only-when-going-wide rule still holds tree-wide through P-1 and EconomyPrincipleTest.

## C-005 — poteto-mode: split audit tick instead of an hourly root loop  [active]
Intent: programs arm a split audit tick (free self-hosted cron watcher pstack-audit-<program> running pstack-audit-watch.py, escalating to the root, which does the judgment) when pstack-models.md has a cron model; otherwise no tick (audit on report-back); the hourly /loop 1h root tick only when going wide.
Why: an hourly tick on a paid model re-audits unchanged state; mechanical liveness checks are free on a self-hosted model, and judgment is needed only when something changed.
Spec: https://github.com/scotu/agent-plugin-factory/blob/main/docs/specs/2026-10-04-pstack-economy-design.md
Touches: skills/poteto-mode/playbooks/autopilot-full.md, skills/poteto-mode/playbooks/autopilot-stack.md, skills/pstack-economy/audit-watch/, tests/test_skills.py
Check: python3 -m unittest tests.test_audit_watch tests.test_skills.SplitTickPlaybooksTest passes
