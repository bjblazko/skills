---
name: huepattl-patch-management
description: Use when updates, patches or CVEs are the topic for anything that runs or ships — a project's dependencies, language runtime, vendored files, base images, containers, servers, NixOS/Linux/macOS hosts, firmware — e.g. "is everything up to date?", "patch round", "update all", "are we affected by CVE-…?", a security advisory, Dependabot/Renovate/scanner findings, an end-of-life version, or an update that broke something and must be rolled back. Any stack.
---

# Patch management

Know what runs, patch what matters first, prove that the patch arrived.
A patch is done when the **running or shipped** version is the new one, not
when a manifest or lock file says so.

Adding or replacing a library, license and suitability checks: `huepattl-code-quality`.
Release or image push afterwards: `huepattl-legal-check`.

## Core rules

1. **The project's own way wins.** Read its CLAUDE.md, README, justfile/Makefile, ADRs and past "patch round" entries in the changelog first. A documented update or deploy process replaces the steps below; pins with a recorded reason stay until the reason is gone.
2. **Look first, change later.** Inventory and assessment are read-only. Do not start with `update`.
3. **Version numbers prove nothing.** Semantic versioning is a promise, not evidence: a patch release can break, a major one can be harmless. Whether an update breaks something is decided by reading its documentation and comparing it with how *we* use the thing — for every update, `x.y.Z` included.
4. **Running systems need a yes.** Every change to a server, container host, device or database — pull, deploy, restart, reboot, firmware, prune — is proposed with its downtime and way back, and waits for the owner's approval. Approval covers the listed items on the named host, nothing else. Updating a working copy of a code project on a branch needs no extra approval when an update was asked for.
5. **No way back, no patch.** Name the rollback before the change (table below).
6. **Never install tools silently.** Name the missing scanner, ask, use the fallback in the reference meanwhile.
7. **Keep private things private.** Public advisory services get public package names and versions only; no internal package names, host names or whole manifests.
8. **Nobody there to ask** (background agent, scheduled run): what needs a decision, an approval or a tool installed is left undone and listed as open, with what is needed to decide it. No answer is not a yes. Work on a branch; no merge, push, release or deploy.

## Workflow

1. **Scope** — which projects and hosts, and whether the round is for one advisory or for everything. For one CVE: go straight to "are we affected?" (step 3) for that component.
2. **Inventory** — everything with a version, not only the manifest: direct and transitive packages, runtime and toolchain, vendored files, test tooling, CI actions, base images, container tags, OS and kernel, firmware, lock-file age. Commands per ecosystem: [references/inventory.md](references/inventory.md). Compare three versions: **declared**, **shipped/running**, **latest**.
3. **Assess** — for each item behind: known CVEs, whether the vulnerable part is used and who can reach it, whether it is exploited, end-of-life. Assign a class (below).
4. **Read the documentation** — for every item to be updated, before planning it (next section). The result is a verdict with a source.
5. **Plan** — a table, most urgent first: old → new, class, what the documentation says that affects us, work needed, way back. Ask once for what needs a decision.
6. **Patch in small steps** — baseline first: build and tests are green *before* the change. Then security fixes, separate from the rest. Items with the verdict "breaks" or "unclear" go one at a time, with their code or config changes; items read and found harmless may go together per ecosystem. One commit per step, so that a single one can be reverted.
7. **Prove it** — build, full tests, rescan, then check the running or shipped version. A test that breaks only on the new version is changed with the reason written down, never loosened blindly. A test that fails only now and then: see "Flaky tests".
8. **Record** — changelog with old → new and CVE ids; what was put off, why, and when to look again, in the project's backlog.

## Reading the documentation

1. **Collect the sources** for *every* version between old and new, not only the newest: release notes (`gh release view <tag> -R <owner/repo>`), `CHANGELOG.md` in the repository (the published package may not carry it), migration or upgrade guide, compatibility matrix, the project's current docs (Context7 when available). Skipped versions count: the breaking change is often in one of them.
2. **Look for**: removed or renamed functions, options, files, environment variables; changed defaults; stricter parsing or validation; new minimum versions (runtime, database, OS, browser); data or schema migrations; a required order or intermediate version; pinned companions; changed ports, paths, permissions, user ids; new network calls or telemetry; a changed license; known problems reported for the release.
3. **Compare with our use**: search the code and configuration for each hit. "Function X removed" matters only with a line that calls X; name that line, or say that the search found none.
4. **No notes, or only "bug fixes"?** Read the difference between the tags: `gh api repos/<owner>/<repo>/compare/<old>...<new> --jq '.commits[].commit.message'`, then the changed files we rely on. Nothing readable at all: the verdict is "unclear".
5. **Transitive packages** pulled along: read the notes of those we call directly, that changed their major version, or that touch security; list the others as "not read".

Verdict per item, with the link to what was read:

| Verdict | Meaning |
|---|---|
| **harmless** | all versions in between read, nothing touches our use |
| **needs work** | a change touches our use: file and line, and what to change |
| **breaks** | incompatible without a larger change or a data migration |
| **unclear** | notes missing or ambiguous: update alone, test the affected function by hand, tell the owner |

Green tests do not replace the reading: they show only what they cover, not
changed defaults, migrations or behaviour in production.

## Flaky tests

A test that fails once and passes on the second run proves nothing in either
direction. Run the same command, on the same machine, at least 10 times on the
old state (a separate checkout or worktree) and on the new one, and compare the
failure rate per test:

- **Same rate**: the flakiness is old. Report both numbers and put the test in the backlog.
- **Clearly higher after the update**: treat it as a regression. Go back through the steps one commit at a time to find the update that causes it.
- **Too close to tell**: say so, with the numbers. Do not call the tests green.

## Priority

Severity alone does not decide; exposure and exploitation do.

| Class | When | Do |
|---|---|---|
| **Now** | Exploited in the wild (CISA KEV) or a public exploit, *and* the vulnerable part is reachable by people who should not reach it | Patch today, on its own. No patch yet: mitigate (switch the feature off, close the port, stop the service) |
| **Soon** | Critical/high and reachable, no known exploit; or end-of-life and exposed | Within days |
| **Next round** | Medium/low, reachable only locally or after login; ordinary updates; end-of-life, not exposed | Collect, monthly |
| **Deliberately later** | Not affected (vulnerable code not used), or an update with the verdict "breaks" and no security need | Record the reason and a review date |

- "Not affected" needs evidence: a call-graph result, a config line, a closed port. Otherwise it counts as affected.
- **Let ordinary releases settle for about 7 days** before taking them; hijacked and broken releases are mostly found in that time. Security fixes do not wait.
- Still on a supported branch? Prefer the fixed release of that branch over a jump to a new one under pressure; read its notes all the same.

## Way back

| What | Way back | Trap |
|---|---|---|
| Code dependency | revert the commit, with the lock file | a data format the new version already wrote |
| Container | previous tag **and digest**, image still present | old image pruned; a moving tag such as `latest` |
| Service with a database | backup from just before, restore known to work | the new version migrated the schema: the old image will not start on it |
| Database major version | dump, new instance, import | the data directory is not readable across majors |
| NixOS | previous generation (`nixos-rebuild switch --rollback` or the boot menu) | does not roll back data under `/var` |
| Other Linux/macOS | snapshot, or the previous package version | the old kernel removed before the new one has booted |
| Firmware | often none | say so; mains power, nothing else at the same time |

## On a running system

Before: backup done and verified, free disk space, no failed units, no job running, a second way in (console) when SSH, network, firewall or kernel are touched. One host at a time, the least important first.

After: the version **as reported by the running process**, failed units compared with before, logs since the change, one real request through the public address. A reboot pending? Say so: a new kernel or library takes effect only after restart. Prune old images and generations only once the new version has proven itself.

## Traps

- **The scanner checked the wrong toolchain.** `govulncheck` uses the local Go; the flake, Dockerfile or CI may build with an older one. Scan the shipped binary or image, or scan with the shipped version: `GOTOOLCHAIN=go<version> govulncheck ./...`.
- **A clean result from a source that did not cover it.** Vendored files, `curl`-ed binaries and private packages are in no lock file, so audits skip them without a word. List what was *not* checked.
- **Libraries inside a vendored file.** A bundle carries its own dependencies (Mermaid contains DOMPurify); the bundle's name and version come back clean although a library inside has a CVE. Look up the bundled ones as well: [references/inventory.md](references/inventory.md), "Inside a vendored bundle".
- **A bump that did not arrive.** `go.mod` raised, vendor hash or image tag forgotten; image pulled, container not recreated; package updated, old library still in memory.
- **`npm audit fix --force`** installs incompatible versions unread. Raise the package that brings the vulnerable one in, or use an override with a note when it can go.
- **Distribution packages carry backported fixes**: an old-looking version may be patched. Check the distribution's security tracker, not the upstream number.
- **Scripts run at install.** An unexpected new install script, maintainer or transitive package in the lock-file diff: stop and look.

## Report

1. One sentence: is anything urgent?
2. Table: item · where · declared / running → new · class · why (CVE, exposure) · verdict with source link · way back · state (patched, proposed, put off).
3. What was proven, with the command and its result.
4. What was not checked, and what still needs a decision, restart or reboot.

## Updates

Same repository and same check as `huepattl-code-quality` (section "Updates" there); one check per session covers both. Source: https://github.com/bjblazko/skills (MIT).
