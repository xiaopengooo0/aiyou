# API Key History Purge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove every committed `.env` blob from the published Git history and update remote `master` without overwriting concurrent remote changes.

**Architecture:** Create an offline Git metadata backup, rewrite the local `master` and `chore/monorepo-migration` histories with an index filter that removes root and nested `.env` paths, then delete rewrite backup refs and verify every reachable commit. Publish the sanitized monorepo tip to `master` using an exact-hash `--force-with-lease` and verify the remote object graph from a fresh clone.

**Tech Stack:** Git filter-branch, PowerShell, GitHub SSH remote

## Global Constraints

- Never print API key values to terminal output or documentation.
- Remove `.env` at any repository depth from every rewritten commit.
- Preserve `.env` ignore rules in the sanitized tip.
- Abort if remote `master` differs from `3c0fece98696bd460f02fd45b8369f1a4670b482` before publication.
- Use `--force-with-lease`, never an unconditional `--force`.
- Verify from a fresh clone after publication.
- Treat the exposed keys as compromised even after Git history is cleaned.

---

### Task 1: Establish rollback and remote safety gates

**Files:**
- Copy: `.git` to `E:/develop/workplace/project/travel-git-backup-pre-purge-20260715`
- Inspect: `refs/heads/master`, `refs/heads/chore/monorepo-migration`, `refs/remotes/origin/master`

**Interfaces:**
- Consumes: clean local migration branch and unchanged remote `master`
- Produces: verified rollback backup and immutable expected remote hash

- [ ] **Step 1: Verify the worktree is clean**

Run `git status --porcelain` and require no output before rewriting history.

- [ ] **Step 2: Copy Git metadata outside the workspace**

Copy `.git` recursively to `E:/develop/workplace/project/travel-git-backup-pre-purge-20260715` and verify its `HEAD` file exists.

- [ ] **Step 3: Verify the remote lease target**

Run `git ls-remote origin refs/heads/master` and require exactly `3c0fece98696bd460f02fd45b8369f1a4670b482`.

### Task 2: Rewrite all publishable local history

**Files:**
- Rewrite: `refs/heads/master`
- Rewrite: `refs/heads/chore/monorepo-migration`

**Interfaces:**
- Consumes: backed-up repository from Task 1
- Produces: new commit graph with `.env` removed from every reachable tree

- [ ] **Step 1: Record pre-rewrite commit IDs**

Record the two branch tips and the commits that contain `.env` paths without reading or printing blob contents.

- [ ] **Step 2: Run the index filter**

Run `git filter-branch --force --index-filter "git rm --cached --ignore-unmatch .env server/.env" --prune-empty --tag-name-filter cat -- master chore/monorepo-migration`.

- [ ] **Step 3: Remove rewrite backup refs and reflogs**

Delete `refs/original/*`, expire reflogs, and run `git gc --prune=now` only after both rewritten branches pass the path audit.

### Task 3: Verify and publish sanitized history

**Files:**
- Update remote: `refs/heads/master`

**Interfaces:**
- Consumes: sanitized local monorepo history
- Produces: sanitized remote `master` verified independently

- [ ] **Step 1: Audit all reachable commits**

Require zero `.env` paths from `git rev-list --all --objects` after original refs are removed. Scan reachable text blobs for known provider key formats while outputting only file paths and line numbers.

- [ ] **Step 2: Re-run product verification**

Run `npm run build` in `web/` and `docker compose config --quiet` at the root. Record the existing absence of collectible pytest tests separately.

- [ ] **Step 3: Push with an exact lease**

Push `chore/monorepo-migration:master` using `--force-with-lease=refs/heads/master:3c0fece98696bd460f02fd45b8369f1a4670b482`.

- [ ] **Step 4: Verify from a fresh clone**

Clone remote `master` into a temporary directory, require zero `.env` paths and zero hardcoded provider key patterns across all reachable commits, then remove the temporary clone and offline backups after verification.
