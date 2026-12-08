#!/usr/bin/env python3
"""easy-registry protocol plugin — CI as one Python Plan (gharunner Tasks).

This repo is ONE protocol plugin. It depends only on
github.com/easydev-org/easy-registry/core (a versioned module), so the gate is
small and self-contained. Every gate is a Task here; the only YAML is
.github/workflows/ci.yml, which hands this folder to gha-runner's
orchestrate.yml. No GitHub step-per-gate.

Tasks:

    build   go build ./...
    vet     go vet ./...
    test    go test ./...
    race    go test -race ./...   (CGO_ENABLED=1; catches data races)

Presets: all (build+vet+test+race), quick (build+vet), or a task name.
"""
from __future__ import annotations

import asyncio

from gharunner import AsyncOrchestrator, Workspace
from gharunner.plan import Job, Plan, Task

_EXCLUDE = ["**/.git/**", "**/__pycache__/**", "**/*.db", "**/*.tar", "**/.gha/**"]


def _ws() -> Workspace:
    return Workspace.from_dir(".", include=["**/*"], exclude=_EXCLUDE)


def tasks() -> list[Task]:
    ws = _ws()
    env = {"CGO_ENABLED": "0"}

    def sh(name: str, cmd: str, *, env2=None, timeout=1800) -> Task:
        return Task(name=name, os="ubuntu-latest", upload=ws,
                    jobs=(Job(name=name, kind="shell", env=env2 or env, timeout=timeout,
                              shell="set -euo pipefail\n" + cmd),))

    return [
        sh("build", "go build ./..."),
        sh("vet", "go vet ./..."),
        sh("test", "go test ./..."),
        sh("race", "go test -race ./...", env2={"CGO_ENABLED": "1"}, timeout=2400),
    ]


def build_plan() -> Plan:
    plan = Plan()
    for t in tasks():
        plan.add(t)
    plan.preset("all", ["build", "vet", "test", "race"])
    plan.preset("quick", ["build", "vet"])
    return plan


async def main() -> int:
    plan = build_plan()
    async with AsyncOrchestrator.from_env() as o:
        results = await plan.run(o)
    ok = True
    for name, tr in results.items():
        state = "SKIPPED" if tr.skipped else ("ok" if tr.ok else "FAILED")
        print("  %-8s %s %s" % (name, state, tr.error[:80]))
        ok = ok and tr.ok
        if not tr.ok and not tr.skipped:
            for jn, jr in tr.jobs.items():
                if not jr.ok:
                    print("    --- %s (error=%r) ---" % (jn, jr.error))
                    for ln in (jr.result.output if jr.result else [])[-40:]:
                        print("      " + ln)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
