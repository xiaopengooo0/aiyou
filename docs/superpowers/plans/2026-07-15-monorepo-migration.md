# Aiyou Monorepo Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the existing Git worktree from `server/` to the project root so backend, web, deployment, documentation, and Harmony sources share one repository.

**Architecture:** Preserve `origin/master` history without rewriting it. Relocate the existing `.git` directory to the project root, rebuild the index so the historical backend tree is staged under `server/`, then add the other product directories under the same root-level ignore policy.

**Tech Stack:** Git, PowerShell, Python/pytest, Vue 3/Vite/TypeScript, Docker Compose

## Global Constraints

- Keep `git@github.com:xiaopengooo0/aiyou.git` as `origin`.
- Do not force-push or rewrite published history.
- Preserve existing uncommitted files, including database migrations.
- Exclude secrets, dependency directories, caches, IDE metadata, and build artifacts.
- Do not push without separate user authorization.

---

### Task 1: Relocate repository metadata and prefix the backend tree

**Files:**
- Move: `server/.git` to `.git`
- Modify: Git index only

**Interfaces:**
- Consumes: existing `master` history and `origin` configuration
- Produces: a root worktree whose tracked backend paths begin with `server/`

- [ ] **Step 1: Back up the current Git metadata**

Copy `server/.git` to a timestamped sibling of the workspace before changing the index.

- [ ] **Step 2: Move Git metadata to the project root**

Move `server/.git` to `.git` and verify `git rev-parse --show-toplevel` returns the `travel` directory.

- [ ] **Step 3: Rebuild the index with a `server/` prefix**

Run `git read-tree --empty` followed by `git read-tree --prefix=server/ HEAD`. Verify tracked backend files are staged as renames or delete/add pairs under `server/`.

### Task 2: Add the complete product tree safely

**Files:**
- Modify: `.gitignore`
- Add: `deploy/**`, `docs/**`, `harmony/**`, `web/**`, root configuration files, and untracked backend migrations

**Interfaces:**
- Consumes: root worktree from Task 1
- Produces: one staged monorepo tree without local caches or secrets

- [ ] **Step 1: Extend root ignore rules**

Ignore CodeGraph runtime data, local agent state, Harmony dependency/build directories, TypeScript build metadata, and Python cache files while retaining source and lock files.

- [ ] **Step 2: Stage the repository**

Run `git add -A` from the project root and inspect the complete staged file list.

- [ ] **Step 3: Verify excluded files**

Confirm `.env`, `.idea`, `__pycache__`, `node_modules`, `dist`, `.venv`, `oh_modules`, and local tool state are not staged.

### Task 3: Verify and commit the monorepo baseline

**Files:**
- Test: `web/package.json`
- Test: `server/tests/**`
- Test: `docker-compose.yml`

**Interfaces:**
- Consumes: staged monorepo tree
- Produces: a local migration commit on `master`, ready for review and an explicitly authorized push

- [ ] **Step 1: Build the web application**

Run `npm run build` in `web/`; expect `vue-tsc` and Vite to exit with code 0.

- [ ] **Step 2: Run backend tests**

Run the configured pytest command from the root; record collection or dependency limitations exactly if the suite cannot execute.

- [ ] **Step 3: Validate Compose configuration**

Run `docker compose config --quiet`; expect exit code 0.

- [ ] **Step 4: Commit locally**

Create `chore: convert project to monorepo layout`, then verify `master` is ahead of `origin/master` and the worktree contains no unintended tracked changes.
