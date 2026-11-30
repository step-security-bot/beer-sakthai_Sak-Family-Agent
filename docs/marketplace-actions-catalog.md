# GitHub Marketplace Actions Catalog & Security Standards

**Status:** Adopted  
**Standard:** OpenSSF Scorecard Immutable Commit SHA Pinning  
**Enforcement:** Automated tests (`tests/test_marketplace_actions.py`) & workflow permissions linter

---

## 1. Overview & Security Mandate

To prevent supply-chain attacks (such as tag mutation, compromised upstream accounts, or unexpected breaking changes), all third-party GitHub Actions utilized in the House of Sak repository must adhere to the following invariants:
1. **Commit SHA Pinning:** Every `uses:` reference must target a full 40-character commit SHA accompanied by a human-readable tag comment (e.g., `owner/repo@<sha> # <tag>`).
2. **Explicit Permissions Mapping:** Top-level and job-level permissions must be declared as explicit YAML mappings (e.g., `contents: read`). Broad scalar declarations (`read-all`, `write-all`) are rejected by repository linting.
3. **StepSecurity Harden-Runner:** Every runner instance executing third-party actions must initialize StepSecurity's `harden-runner` as its first step to enforce outbound network and file integrity.
4. **Deterministic Concurrency:** Every active workflow must declare a `concurrency:` group to avoid race conditions.

---

### 2. One Hundred and Ten Verified Marketplace Actions

| Action Name | Upstream Repository | Tag | Immutable Commit SHA | Required Permissions | Purpose |
|---|---|---|---|---|---|
| **Create Pull Request** | [`devops-infra/action-pull-request`](https://github.com/devops-infra/action-pull-request) | `v0.5.5` | `e66e2ba93519dc63b9884a26e620e2fd0cffab2c` | `contents: write`, `pull-requests: write`, `issues: write` | Automated PR creation with template replacement & diffs |
| **Commit & Push** | [`devops-infra/action-commit-push`](https://github.com/devops-infra/action-commit-push) | `v0.9.2` | `be5ba37125c79eb0016cbd8cc385f0aa160538c5` | `contents: write` | Staging, signing, committing & pushing file changes |
| **Wiki Sync** | [`Andrew-Chen-Wang/github-wiki-action`](https://github.com/Andrew-Chen-Wang/github-wiki-action) | `v5` | `1bbb4280446f9630e8e21a18012cbacf3b0f992e` | `contents: write` | Syncs in-repo Markdown (`docs/`) to GitHub Wiki (`.wiki.git`) |
| **Branch Sync** | [`connor-baer/action-sync-branch`](https://github.com/connor-baer/action-sync-branch) | `v2` | `f5d20b6a6944c70909c187b558313dfc1d8daa48` | `contents: write`, `pull-requests: write` | Auto-syncs branches / opens catch-up PRs on merge |
| **Markdown Autodocs** | [`dineshsonachalam/markdown-autodocs`](https://github.com/dineshsonachalam/markdown-autodocs) | `v1.0.7` | `6596b4a049f087c7abe84cc7457e2c53652df810` | `contents: read` / `write` | Injects code blocks, JSON tables, and workflow artifacts into Markdown |
| **PR Comment Trigger** | [`Khan/pull-request-comment-trigger`](https://github.com/Khan/pull-request-comment-trigger) | `v1.1.0` | `edab8d9ba7759221187ef7120592a6fbfada0d18` | `pull-requests: read`, `issues: write` | Detects slash commands or keyword triggers in PR comments |
| **Deployment Action** | [`chrnorm/deployment-action`](https://github.com/chrnorm/deployment-action) | `v2.0.7` | `55729fcebec3d284f60f5bcabbd8376437d696b1` | `deployments: write` | Creates GitHub Deployments and tracks environment URLs |
| **Git PR Release** | [`bakunyo/git-pr-release-action`](https://github.com/bakunyo/git-pr-release-action) | `v1.4` | `035b7151a53745c03b85c6274ab1ae4bc734eccd` | `contents: write`, `pull-requests: write`, `issues: write` | Automated release PR aggregating merged PR summaries |
| **PR Deploy** | [`hngprojects/pr-deploy`](https://github.com/hngprojects/pr-deploy) | `V2.0.1` | `2f8b3e0dce07f0c6f7e6e80018dc52081a61b63b` | `contents: read`, `pull-requests: write` | Ephemeral containerized deployments for pull requests |
| **Continuous Benchmark** | [`benchmark-action/github-action-benchmark`](https://github.com/benchmark-action/github-action-benchmark) | `v1.22.2` | `4322e5726e6334590d251fc4f92bec0efafc45dc` | `contents: write`, `pull-requests: write` | Continuous performance metric tracking and regression alerts |
| **GitHub Release from Tag** | [`ghalactic/github-release-from-tag`](https://github.com/ghalactic/github-release-from-tag) | `v6` | `30770b91acccc8e1e2f14562d813cb30af08f1c6` | `contents: write`, `issues: write` | Automatic GitHub release creation sourced from git tags |
| **GitHub Activity Readme (Retired)** | [`jamesgeorge007/github-activity-readme`](https://github.com/jamesgeorge007/github-activity-readme) | `v0.5.0` | `4aefbfa1c222d70537dc6a02f0519266aab2b1ea` | `contents: write` | *Decommissioned (PR #2085)* — README activity section is curated |
| **Renovate Bot Action** | [`renovatebot/github-action`](https://github.com/renovatebot/github-action) | `v46.3.14` | `acdd6bda8b035c99ce59d5675816af2aa65a1774` | `contents: read` | Automated self-hosted dependency upgrade automation |
| **Lint Action** | [`wearerequired/lint-action`](https://github.com/wearerequired/lint-action) | `v3.0.2` | `124229c6e2974984ba137c67a499ba28bfc33e33` | `contents: read`, `checks: write` | Automated multi-linter check and auto-fixing |
| **Create GitHub App Token** | [`actions/create-github-app-token`](https://github.com/actions/create-github-app-token) | `v3.3.0` | `64ab729a6294000f5aa4a4bc0b73d1f32bc45510` | `contents: read` | Generates short-lived installation tokens for bot automation |
| **Dependabot Auto-Merge** | [`fastify/github-action-merge-dependabot`](https://github.com/fastify/github-action-merge-dependabot) | `v3.15.0` | `73ec4cbb5e56df5591eae286972d5b2201ffe90f` | `contents: write`, `pull-requests: write` | Automated approval and merging for Dependabot PRs |
| **PR Lint Action** | [`seferov/pr-lint-action`](https://github.com/seferov/pr-lint-action) | `v2.0.0` | `cbef81c153f36262fbcd92fe97d6c6b8736d891d` | `contents: read`, `pull-requests: read` | Conventional Commits regex validation on pull request titles |
| **PR Label Checker** | [`Optimal-AI/PR-Label-Checker`](https://github.com/Optimal-AI/PR-Label-Checker) | `1.0.3` | `48d46fe6336aedcbb836ca580e86f195f9d14b01` | `contents: read`, `pull-requests: read` | Verifies required category labels on pull requests |
| **Manual Workflow Approval** | [`trstringer/manual-approval`](https://github.com/trstringer/manual-approval) | `v1.13.1` | `fa642940caf8412403569b28b2db4a1df08a83a3` | `issues: write` | Halts execution until approved by designated reviewers |
| **Step CI Action** | [`stepci/stepci`](https://github.com/stepci/stepci) | `2.8.2` | `570a42a52dcb9c7864031da79b047ffbaa268847` | `contents: read` | Automated API testing and performance verification |
| **Workflow Dispatch** | [`benc-uk/workflow-dispatch`](https://github.com/benc-uk/workflow-dispatch) | `v1.3.3` | `d004979be141727c7a17c28f603e2facc40d0855` | `actions: write`, `contents: read` | Dispatches secondary workflows programmatically |
| **Repo File Sync** | [`BetaHuhn/repo-file-sync-action`](https://github.com/BetaHuhn/repo-file-sync-action) | `v1.21.1` | `8b92be3375cf1d1b0cd579af488a9255572e4619` | `contents: write`, `pull-requests: write` | Synchronizes config/governance files across multiple repositories |
| **Trigger Workflow and Wait** | [`convictional/trigger-workflow-and-wait`](https://github.com/convictional/trigger-workflow-and-wait) | `v1.6.5` | `f69fa9eedd3c62a599220f4d5745230e237904be` | `actions: write`, `contents: read` | Triggers a workflow and blocks until completion status |
| **Workflow Conclusion** | [`technote-space/workflow-conclusion-action`](https://github.com/technote-space/workflow-conclusion-action) | `v3.0.3` | `45ce8e0eb155657ab8ccf346ade734257fd196a5` | `actions: read`, `contents: read` | Aggregates and determines conclusions of upstream jobs |
| **Actions Version Updater** | [`saadmk11/github-actions-version-updater`](https://github.com/saadmk11/github-actions-version-updater) | `v1.0.3` | `764bee6cd2905c6c91624f35332f1472fa736c23` | `contents: write`, `pull-requests: write` | Automated scanner updating action versions across workflows |
| **Runner Disk Cleaner** | [`rokibhasansagar/slimhub_actions`](https://github.com/rokibhasansagar/slimhub_actions) | `v25.42.5` | `5560c2d964bc240edfc5a0855b4b2c8261a29f29` | `contents: read` | Strips unnecessary runner software to maximize build disk headroom |
| **Workflow Dispatch & Wait** | [`the-actions-org/workflow-dispatch`](https://github.com/the-actions-org/workflow-dispatch) | `v4.0.0` | `3133c5d135c7dbe4be4f9793872b6ef331b53bc7` | `actions: write`, `contents: read` | Dispatches workflows with input payload and waits for conclusion |
| **Workflow Queue** | [`ahmadnassri/action-workflow-queue`](https://github.com/ahmadnassri/action-workflow-queue) | `v1.2.0` | `542658b3a8270cac81ae15d401b0d974732808ac` | `actions: read`, `contents: read` | Serializes and queues concurrent workflow executions |
| **Workflow Sync** | [`varunsridharan/action-github-workflow-sync`](https://github.com/varunsridharan/action-github-workflow-sync) | `3.5` | `3c60cce5ee8e615a7c68ac75fc14893dcac62d49` | `contents: write`, `pull-requests: write` | Synchronizes reusable workflows across ecosystem repositories |
| **Auto Cancel Redundant** | [`technote-space/auto-cancel-redundant-workflow`](https://github.com/technote-space/auto-cancel-redundant-workflow) | `v1.7.5` | `7d35aba30420fc2368f8aeed50371e99e7fa3239` | `actions: write`, `contents: read` | Automatically cancels redundant prior workflow runs |
| **Workflow Run Wait** | [`ahmadnassri/action-workflow-run-wait`](https://github.com/ahmadnassri/action-workflow-run-wait) | `v1.4.4` | `2aa3d9e1a12ecaaa9908e368eaf2123bb084323e` | `actions: read`, `contents: read` | Waits for concurrent or preceding workflow runs to complete |
| **GitFlow Lifecycle** | [`hoangvvo/gitflow-workflow-action`](https://github.com/hoangvvo/gitflow-workflow-action) | `0.3.8` | `a8dcd721fe5390b7f837873d5af2497980890a7e` | `contents: write`, `pull-requests: write` | Automates GitFlow branching, releases, and hotfix merges |
| **Setup GitHub Licensed** | [`github/setup-licensed`](https://github.com/github/setup-licensed) | `v1.3.1` | `be11bcbb82e3140b6cf260e647c3efeeca8fcefd` | `contents: read` | Installs and configures official licensed cache and tooling |
| **Workflow Immortality** | [`PhrozenByte/gh-workflow-immortality`](https://github.com/PhrozenByte/gh-workflow-immortality) | `v1` | `39378c27dcacbc17e6fbf83057d1fc40c574000d` | `contents: write` | Prevents automated scheduled workflow disabling from repository inactivity |
| **Actions Usage Audit** | [`fergusmacd/github-actions-usage`](https://github.com/fergusmacd/github-actions-usage) | `v0.9.2` | `86eef42173b5fe9778e33326468f51cc5a34348c` | `actions: read`, `contents: read` | Audits billable GitHub Actions runner minutes across the organization |
| **Workflow Status Indicator** | [`martialonline/workflow-status`](https://github.com/martialonline/workflow-status) | `v4.2` | `326830cacf79872efe767e15031f58d1ea0508c4` | `contents: read` | Generates dynamic status summaries and workflow badges |
| **Dispatch Workflow Method** | [`lasith-kg/dispatch-workflow`](https://github.com/lasith-kg/dispatch-workflow) | `v3.0.0` | `2597e9a3d222d7959052dea1c009560bbeb495e4` | `actions: write`, `contents: read` | Flexible repository_dispatch and workflow_dispatch cross-repo dispatcher |
| **Checkbox Workflow Action** | [`wadackel/checkbox-workflow-action`](https://github.com/wadackel/checkbox-workflow-action) | `v1.1.0` | `39a84e680429bb174302beed9f222e06972cecf9` | `issues: read`, `pull-requests: read` | Triggers CI steps upon checking checkboxes in PR bodies or comments |
| **Simple Comment PR** | [`NejcZdovc/comment-pr`](https://github.com/NejcZdovc/comment-pr) | `v2.1.0` | `a423635d183a8259308e80593c96fecf31539c26` | `pull-requests: write`, `contents: read` | Publishes formatted markdown updates directly to pull requests |
| **Wait for Workflow** | [`ArcticLampyrid/action-wait-for-workflow`](https://github.com/ArcticLampyrid/action-wait-for-workflow) | `v1.3.0` | `ff297b23789206858260877c4b83026d90c6db8c` | `actions: read`, `contents: read` | Polls and halts until target named workflow run reaches completion |
| **Git Flow Action** | [`kvendingoldo/git-flow-action`](https://github.com/kvendingoldo/git-flow-action) | `v2.16.0` | `ca756ba150c376eb9bf35e3ff3ed591913bb7f11` | `contents: write` | Automates GitFlow release branches, tags, and GitHub releases |
| **Gemini Actions** | [`dortort/gemini-actions`](https://github.com/dortort/gemini-actions) | `v0.1.0` | `c7ce09711c46a567055a16a762c0c99fdf181aeb` | `contents: read` | Meta-package and dispatcher for Google Gemini AI repository automation |
| **CI Dokumentor** | [`hoverkraft-tech/ci-dokumentor`](https://github.com/hoverkraft-tech/ci-dokumentor) | `0.6.1` | `93a10eb9c637d6b06ef394f12d60189b192b87c2` | `contents: read` | Automated generation of comprehensive CI/CD workflow documentation |
| **Code Review by Gemini AI** | [`rubensflinco/gemini-code-review-action`](https://github.com/rubensflinco/gemini-code-review-action) | `1.0.6` | `eff35325520e8afcd9ed86618920a4804925c05f` | `contents: read`, `pull-requests: write` | Automated pull request code reviews and diff chunk analysis via Gemini API |
| **Gemini Review Bot** | [`jgunnink/gemini-review-bot`](https://github.com/jgunnink/gemini-review-bot) | `v1.5.0` | `a1912666a1c394f0f7b51cb0910d02d54c1a93f7` | `contents: read`, `pull-requests: write` | Interactive PR code reviews, inline thread commentary, and diff analysis |
| **Git Auto Commit** | [`stefanzweifel/git-auto-commit-action`](https://github.com/stefanzweifel/git-auto-commit-action) | `v7.2.1` | `d0b01107b5db882071f96de5dd4b54961ea93f4c` | `contents: write` | Automatically commits and pushes changed files back to the repository |
| **Dependabot Auto Merge CLI** | [`ahmadnassri/action-dependabot-auto-merge`](https://github.com/ahmadnassri/action-dependabot-auto-merge) | `v2.6.6` | `45fc124d949b19b6b8bf6645b6c9d55f4f9ac61a` | `contents: write`, `pull-requests: write` | Automatically comments and approves Dependabot PRs based on target semver rules |
| **Autofix CI** | [`autofix-ci/action`](https://github.com/autofix-ci/action) | `v1.3.4` | `c5b2d67aa2274e7b5a18224e8171550871fc7e4a` | `contents: read` | Seamlessly fixes lint and formatting violations in pull requests |
| **Auto Request Review** | [`necojackarc/auto-request-review`](https://github.com/necojackarc/auto-request-review) | `v0.14.0` | `9a4b11888f2d60c79120c5413f13eb63febc2b68` | `pull-requests: write`, `contents: read` | Automatically requests reviews from designated owners or teams on PR creation |
| **Auto Assign Issues & PRs** | [`wow-actions/auto-assign`](https://github.com/wow-actions/auto-assign) | `v3.0.2` | `67fafa03df61d7e5f201734a2fa60d1ab111880d` | `issues: write`, `pull-requests: write`, `contents: read` | Automatically assigns reviewers and assignees to new issues and pull requests |
| **Auto Close Issues** | [`lucasbento/auto-close-issues`](https://github.com/lucasbento/auto-close-issues) | `v1.0.2` | `667e4f3cd71f2760a3869680944b8df55325b005` | `issues: write`, `contents: read` | Automatically closes inactive or answered issues according to timeline rules |
| **Auto Merge Pull Request** | [`reitermarkus/automerge`](https://github.com/reitermarkus/automerge) | `v2.8.0` | `634d0a4b51134c163eee182ac9aa79133eb33e8d` | `contents: write`, `pull-requests: write` | Automatically merges pull requests when labels, reviews, and status checks pass |
| **Auto Label Merge Conflicts** | [`mschilde/auto-label-merge-conflicts`](https://github.com/mschilde/auto-label-merge-conflicts) | `v2.0` | `3fdaf1c8b3f8e5b0f88753d9cb3c9c779370b3ef` | `pull-requests: write`, `contents: read` | Automatically identifies and labels pull requests containing merge conflicts |
| **Pipeline Healer** | [`JAI0705/DevOps_Pipeline_healer_agent`](https://github.com/JAI0705/DevOps_Pipeline_healer_agent) | `v1` | `a23105b6783cdd78c9a1417f1d20d66d5cb7598d` | `contents: read`, `pull-requests: write` | Automated AI agent diagnosing and healing broken CI pipelines |
| **The Auditor PR Reviewer** | [`Shawnchee/the-auditor`](https://github.com/Shawnchee/the-auditor) | `v1.0.0` | `fdc6bdd022bbe244c9134d14b8241f04e4537142` | `contents: read`, `pull-requests: write` | Comprehensive automated PR auditor powered by Google Gemini |
| **Auto Reviewer Assign** | [`johnmanjiro13/auto-reviewer-assign`](https://github.com/johnmanjiro13/auto-reviewer-assign) | `v0.2.0` | `cac72d552c3f3163adfb7bc4a3f676163911d0ef` | `pull-requests: write`, `contents: read` | Automatically assigns code reviewers to newly created pull requests |
| **GH Actions Docs** | [`3lvia/gh-actions-docs`](https://github.com/3lvia/gh-actions-docs) | `v1.2.5` | `2db29362f0d6d92052f6fa49b71743af5f0c11f8` | `contents: read` | Automatically documents GitHub Actions inputs, outputs, and usage |
| **Merge Dependency PRs** | [`desbo/merge-pr-action`](https://github.com/desbo/merge-pr-action) | `v0.3.2` | `1accf075c170137f89b939d6f5d7b2600d0dc344` | `contents: write`, `pull-requests: write` | Automated approval and merging of dependency update PRs |
| **Auto Merge Bot** | [`casassg/auto-merge-bot`](https://github.com/casassg/auto-merge-bot) | `v0.3.6` | `5d2a038b1b9ac48a0ac698519001d3e6cd299747` | `contents: write`, `pull-requests: write` | Automated merge bot for pull requests satisfying merge criteria |
| **Automatically Merge PRs** | [`BaharaJr/merge-pr`](https://github.com/BaharaJr/merge-pr) | `0.0.3` | `28444c475789780e15b5b4f5e67a5309a7f48d6a` | `contents: write`, `pull-requests: write` | Automatically merges pull requests upon passing CI tests |
| **PR Automation** | [`devjoes/pr-automation`](https://github.com/devjoes/pr-automation) | `v0.1.0` | `b9f61eef9e676ad2253aa4a08a2313468e7e57b7` | `contents: read`, `pull-requests: write` | Automated branch filtering, validation, and PR lifecycle handling |
| **Self Approve Action** | [`nicklegan/github-repo-self-approve-action`](https://github.com/nicklegan/github-repo-self-approve-action) | `v1.0.1` | `bea11671222460fbc41ad06797a0de470985f602` | `pull-requests: write`, `contents: read` | Automated self-approval gate for repository administrative workflows |
| **Autolabeler CODEOWNERS** | [`pratikmallya/autolabeler-codeowners`](https://github.com/pratikmallya/autolabeler-codeowners) | `0.1` | `cca9694441f25116fcb5d5f16757a6e43e5c4375` | `pull-requests: write`, `contents: read` | Automatically labels pull requests based on matching CODEOWNERS patterns |
| **Update PR Reminder** | [`Bhupesh-V/update-pr-reminder-action`](https://github.com/Bhupesh-V/update-pr-reminder-action) | `v1` | `9ccd3478ba932042624093b7153300ce63a68b66` | `pull-requests: write`, `contents: read` | Automated reminder notifications on stale or pending pull requests |
| **AI Code Guard** | [`salehhashemi1992/ai-code-guard`](https://github.com/salehhashemi1992/ai-code-guard) | `v1.1.0` | `769ff29bf912ecf13a432773cb8bbd076b850207` | `pull-requests: write`, `contents: read` | Automated AI security and code quality review guardrail |
| **Add Badges** | [`wow-actions/add-badges`](https://github.com/wow-actions/add-badges) | `v1.1.0` | `43f2c1eaecfb2596b89a8136a3fbda4f18d1d188` | `contents: write` | Automatically generates and inserts dynamic status badges into README |
| **Sync Branch Action** | [`LucasRuy/sync-branch-action`](https://github.com/LucasRuy/sync-branch-action) | `v1.2.0` | `2208081dfed383bf8e9c13ce862061a3e7a58239` | `contents: write` | Synchronizes and merges source branches into target destination branches |
| **Generate Documentation** | [`vargiuscuola/genshdoc`](https://github.com/vargiuscuola/genshdoc) | `v1.0` | `0f2a1895670c474de679631a33eae9369743af5f` | `contents: read` | Automated documentation generation for shell scripts using shdoc |
| **Safe Dependabot** | [`DiogoRibeiro7/safe-dependabot`](https://github.com/DiogoRibeiro7/safe-dependabot) | `v1.1.1` | `6108108e756497ce9c7b4e9e38d76fea453c1181` | `contents: read` | Validates Dependabot configuration against conservative dependency-update policies |
| **Dependabot Helper** | [`onebalaban/DependabotHelper`](https://github.com/onebalaban/DependabotHelper) | `v1` | `9455093e7f3d2338e9eeb42984865e29660e3ad8` | `contents: read` | Records execution time and greets automated dependency maintainers |
| **Dependabot Automerge** | [`invi5H/dependabot-automerge`](https://github.com/invi5H/dependabot-automerge) | `v1.0.0` | `aea0b2bd7e72af2f06118ce377821568046589f6` | `contents: write`, `pull-requests: write` | Automatically approves and merges Dependabot PRs based on update type |
| **Dependabot Workflow Action** | [`GavinMeierSonos/dependabot-action`](https://github.com/GavinMeierSonos/dependabot-action) | `v1.10-beta` | `a0789e7b36fd4cf0ba2906e77568ae5deae85f95` | `contents: write`, `pull-requests: write` | Runs containerized Dependabot version updates within custom runner workflows |
| **Dependabot Fetch Metadata** | [`dependabot/fetch-metadata`](https://github.com/dependabot/fetch-metadata) | `v3.1.0` | `25dd0e34f4fe68f24cc83900b1fe3fe149efef98` | `pull-requests: read` | Extracts structured metadata (semver, ecosystems, alerts) from Dependabot PRs |
| **Dependabot Issue for PRs** | [`goatandsheep/dependabot-issue-action`](https://github.com/goatandsheep/dependabot-issue-action) | `v1.0.1` | `085384c6fc7247bf455bcd86178c6fc8a5ffc1d5` | `issues: write`, `pull-requests: read` | Automatically creates triage and tracking issues for incoming Dependabot PRs |
| **Enable Automerge Dependabot** | [`halostatue/dependabot-automerge`](https://github.com/halostatue/dependabot-automerge) | `v1.0.1` | `61a7c53cf7dd144b2e874cb0bc163ed4d3a89f22` | `contents: write`, `pull-requests: write` | Enables GitHub Automerge for Dependabot PRs based on update type |
| **Automatic Contrib PRs** | [`github/automatic-contrib-prs`](https://github.com/github/automatic-contrib-prs) | `v2.1.8` | `fbb93799968fd54783c29339b95e9fcf888c8709` | `contents: read`, `pull-requests: write` | Opens automated pull request for repositories missing CONTRIBUTING.md guidelines |
| **Auto Update** | [`chinthakagodawita/autoupdate`](https://github.com/chinthakagodawita/autoupdate) | `v1.7.0` | `0707656cd062a3b0cf8fa9b2cda1d1404d74437e` | `contents: write`, `pull-requests: write` | Automatically updates pull request branches when changes land on base branch |
| **Generate Roadmap** | [`inat-get/action-is-roadmap`](https://github.com/inat-get/action-is-roadmap) | `v2` | `9fecd4863d39e5033e9c641a381e00d9c1a21265` | `contents: write`, `issues: read` | Generates Mermaid flowchart roadmap from GitHub Milestones and Issues |
| **Rational Test Server** | [`IBM/devopsauto-testserver-actions`](https://github.com/IBM/devopsauto-testserver-actions) | `v1` | `c704855bdbbae4f0df152919d00fb0bd40f67ee0` | `contents: read` | Executes enterprise automated test suites on Rational Test Server |
| **GitHub Actions Documenter** | [`gizumon/github-actions-documenter`](https://github.com/gizumon/github-actions-documenter) | `v1.3.1` | `843a0f92e66b5db20f76d3c707beb0329b48c628` | `contents: write`, `pull-requests: write` | Automatically generates documentation for composite and Docker actions |
| **GitHub Wiki Tools** | [`umonkey/github-wiki-tools`](https://github.com/umonkey/github-wiki-tools) | `v1.0.3` | `72074b2f45265374a7571550ff7576cbae15af60` | `contents: write` | Performs wiki page maintenance, sidebar generation, and markdown styling |
| **GitHub Actions Auto-Docs** | [`pndurette/gh-actions-auto-docs`](https://github.com/pndurette/gh-actions-auto-docs) | `v1.0.1` | `e6b4c8b27a1ddd45e1b3157d68ebacd83dd02cd5` | `contents: write` | Extracts action and workflow metadata to update markdown documentation |
| **Dependfix Security Auto Fix** | [`dependfix/dependfix`](https://github.com/dependfix/dependfix) | `v1.1.0` | `80883880c7016b093c4721cc5a8b2d51eef102a0` | `contents: read`, `pull-requests: read`, `security-events: read` | Automated remediation of Dependabot & Code Scanning security alerts with reporting |
| **DependaFix AI Remediation** | [`harishrsk/dependafix-action`](https://github.com/harishrsk/dependafix-action) | `v1.0.0` | `a5c537144e03f8c2d42734060736dacdc22e53d5` | `contents: read`, `pull-requests: read` | AI-powered autonomous remediation of breaking changes in dependency PRs |
| **Patchbot Vulnerability Scanner** | [`PrismorSec/patchbot`](https://github.com/PrismorSec/patchbot) | `v0.3.0` | `60906559fec33549e4ac97f5f3e707c517342486` | `contents: read`, `security-events: write` | Vulnerability scanning, SARIF generation, and coding-agent fix generation |
| **Python Lint Code Scanning** | [`advanced-security/python-lint-code-scanning-action`](https://github.com/advanced-security/python-lint-code-scanning-action) | `v1.1.3` | `7ebf81c5860ee4d41849872bc2f95b4243c8dc28` | `contents: read`, `security-events: write` | Multi-linter and type checker for Python with SARIF upload to Code Scanning |
| **Add Reviewers to GitHub PR** | [`crxqhuinvaiuoznzedkh/actions-add-reviewers`](https://github.com/crxqhuinvaiuoznzedkh/actions-add-reviewers) | `v1.1.0` | `31c8c487b1642f4b7cad9556bf9b759882b57914` | `contents: read`, `pull-requests: write` | Automatically assigns reviewers to pull requests with self-author omission and re-request controls |
| **Dependency Review** | [`actions/dependency-review-action`](https://github.com/actions/dependency-review-action) | `v5.0.1` | `bbc44d14a204704ccc493733616cd1e93a0321ec` | `contents: read`, `pull-requests: write` | Prevents introduction of dependencies with known vulnerabilities or non-compliant licenses |
| **npm Audit Action** | [`oke-py/npm-audit-action`](https://github.com/oke-py/npm-audit-action) | `v5.5.2` | `da53d502b06a0bc95f9ce3c0ebab0c4c713fae4a` | `contents: read`, `issues: write`, `pull-requests: write` | Runs `npm audit` against npm lockfiles with GHSA exclusion, PR comment reporting, and auto-resolution |
| **GitHub Code Review Assistant** | [`mlaplante/githubprreviewhelperextension`](https://github.com/mlaplante/githubprreviewhelperextension) | `v1.4.0` | `84c713e117ecfb6fa835075bf23f5dc48d6d657b` | `contents: read`, `pull-requests: write`, `issues: write` | Automated static analysis on pull requests with security rules, false-positive filtering, and inline review comments |
| **Playwright CI Debugger** | [`sentinelqa-dev/playwright-ci-debugger`](https://github.com/sentinelqa-dev/playwright-ci-debugger) | `v1.2.0` | `bab033ef5aa646071e0f6bae2a9ca927e14ddbf8` | `contents: read` | Debugs Playwright CI test failures with AI root-cause summaries, unified artifacts, and hosted reports |
| **Artifact Attestations** | [`actions/attest`](https://github.com/actions/attest) | `v4.2.2` | `1e69f48acb82d1966a394da916b4c1698aa569d6` | `id-token: write`, `attestations: write`, `contents: read` | Generates cryptographically verifiable Sigstore build provenance, SBOM, and custom attestations for workflow artifacts |
| **Reviewdog Code Suggestions** | [`reviewdog/action-suggester`](https://github.com/reviewdog/action-suggester) | `v1.27.1` | `fd22a83b1ebc13fd8aee5d57b06793fce6f20fb9` | `contents: read`, `pull-requests: write` | Suggests code formatting and linting changes directly via GitHub PR multi-line code suggestions |
| **Actionlint Workflow Review** | [`reviewdog/action-actionlint`](https://github.com/reviewdog/action-actionlint) | `v1.84.1` | `ae857e78c1b42b3d0a49637181b09d3d56d402b4` | `contents: read`, `pull-requests: write` | Automated static analysis and syntax code review of GitHub Actions workflows on PRs |
| **Misspell Code Review** | [`reviewdog/action-misspell`](https://github.com/reviewdog/action-misspell) | `v1.31.0` | `c846b6b0996029d2d39540c8ffebebbd957072db` | `contents: read`, `pull-requests: write` | Automated detection of spelling mistakes in code, docstrings, and markdown with inline PR review comments |
| **Anchore SBOM Action** | [`anchore/sbom-action`](https://github.com/anchore/sbom-action) | `v0.24.3` | `66cbf4bc1f1c0d2edc94016e65bc221b6bb0ad6c` | `contents: read` | Generates comprehensive Software Bill of Materials (SBOM) in SPDX/CycloneDX JSON using Syft |
| **Setup Agent Skills** | [`devantler-tech/setup-agent-skills-action`](https://github.com/devantler-tech/setup-agent-skills-action) | `v1.0.1` | `aaf3bf62f137e3157e38fa8c44bb0fe6427a74ff` | `contents: read` | Automated installation of agent skills using gh skill CLI for Copilot and Claude Code |
| **Setup GitHub Copilot CLI** | [`mvkaran/setup-copilot-cli`](https://github.com/mvkaran/setup-copilot-cli) | `v1` | `d05a47209e6b3185c9c55702bef49f28e6eebef7` | `contents: read` | Installs and configures GitHub Copilot CLI binary on GitHub Actions runners |
| **GitHub Copilot CLI** | [`austenstone/copilot-cli`](https://github.com/austenstone/copilot-cli) | `v4.0` | `5a9fbe56fd6cdb5e50d329fd87c751748cf5182f` | `contents: read` | Executes prompt instructions with GitHub Copilot CLI and uploads execution artifacts |
| **CI Doctor** | [`depmedicdev-byte/ci-doctor`](https://github.com/depmedicdev-byte/ci-doctor) | `v0.5.0` | `131c2c50a4487787b4f6ceb3eb3b409198be5b7c` | `contents: read` | Audits GitHub Actions workflows for waste, cost, and security gaps with step summary metrics |
| **Workflow Doctor** | [`iamarunbrahma/workflow-doctor`](https://github.com/iamarunbrahma/workflow-doctor) | `v1.0.0` | `c7d9497acff1acb398ed1da76add1cc92536afd2` | `contents: read` | Audits GitHub Actions workflows for security, reliability, cost, and maintainability with JSON reporting |
| **Agent Skills Doctor** | [`ravi-arnan/agent-skills-doctor`](https://github.com/ravi-arnan/agent-skills-doctor) | `v1.2.0` | `bfe08bdbe5ff00ded2a3d8f4afdab47282319826` | `contents: read` | Zero-dependency health check, linter, and token auditor for AI agent skills across agent harnesses |
| **Auto Close Fixed Issues** | [`wow-actions/auto-close-fixed-issues`](https://github.com/wow-actions/auto-close-fixed-issues) | `v1.1.0` | `d87a73261d3881451f5b35a80cfe0eaed3e95931` | `contents: read`, `issues: write`, `pull-requests: read` | Automatically closes issues fixed in pull requests targeting non-default branches |
| **npm Audit Fix** | [`peter-evans/create-pull-request`](https://github.com/peter-evans/create-pull-request) | `v8.1.3` | `3ffccacd46053766916f087ce41d627c0b8cf2d1` | `contents: write`, `pull-requests: write` | Runs `npm audit fix` and opens a pull request with the updated lockfile |
| **Clean Engine** | [`houselearning/Clean`](https://github.com/houselearning/Clean) | `1.0.0` | `837a968808c96d6c317449b7e9e2bc75af4e5832` | `contents: write`, `pull-requests: write`, `issues: write` | Creates draft PRs, applies issue fixes, and validates pull requests for typos |
| **Dependabot Risk Report** | [`DigiCatalyst-Systems/dependabot-risk`](https://github.com/DigiCatalyst-Systems/dependabot-risk) | `v1.2.1` | `b52f928fe6f146f7aa29d5c820d7cd1cc57ece41` | `contents: read`, `pull-requests: write`, `issues: write` | Ranks Dependabot and Renovate PRs by release notes risk rather than semver |
| **PR-Agent Pro AI Reviewer** | [`meanusarcanus/ai-pr-reviewer-action`](https://github.com/meanusarcanus/ai-pr-reviewer-action) | `v1.0.0` | `9a2e09833376f54db095b71ca638d2204485c31a` | `contents: read`, `pull-requests: write`, `issues: write` | Automated AI pull request code review, security leak detection, and diff suggestions |
| **Dependencies Autoupdate** | [`mtl1979/dependencies-autoupdate`](https://github.com/mtl1979/dependencies-autoupdate) | `v1.2.3` | `7230f7c4e5c186601a03e3e9f8d7ad16c6b4e122` | `contents: write`, `pull-requests: write` | Language-agnostic automated dependency updater with custom branch and PR generation |
| **Multi-Linter Engine** | [`ryanclark/lint-action`](https://github.com/ryanclark/lint-action) | `v1.15.0` | `316d8bd29e28a292657682f6c6e45ca1dab41496` | `contents: write`, `checks: write`, `pull-requests: write` | Multi-language linter runner and auto-fixer supporting Python, JavaScript, and more |
| **GitHub Multi Deployments** | [`maxgfr/github-multi-deployments`](https://github.com/maxgfr/github-multi-deployments) | `v1.8.11` | `ed720d528c8e44c33cca444d1b5375a866ec724c` | `deployments: write`, `contents: read` | Manages deployment states across multiple environments and PR preview lifecycles |
| **Dependabot Lockfile Fixer** | [`oleg-koval/dependabot-lockfile-fixer`](https://github.com/oleg-koval/dependabot-lockfile-fixer) | `v1.0.1` | `c7002b60b8621ba70c11ec3ab793cc845c1b236d` | `contents: write`, `pull-requests: write` | Resolves lockfile merge conflicts in Dependabot PRs by regenerating manager lockfiles |
| **Docker Login** | [`docker/login-action`](https://github.com/docker/login-action) | `v4.8.0` | `8aa5831fb8d48d8f76594c7ddde61ae58019f550` | `contents: read` | Authenticates GitHub Actions runner against Docker Hub or OCI container registries |
| **Docker Setup Buildx** | [`docker/setup-buildx-action`](https://github.com/docker/setup-buildx-action) | `v4.4.1` | `f87e5991a6d7451dcb8d9637bfbc97413f497069` | `contents: read` | Sets up Docker Buildx and connects to local BuildKit or Docker Build Cloud remote builders |
| **Docker Setup QEMU** | [`docker/setup-qemu-action`](https://github.com/docker/setup-qemu-action) | `v4.4.0` | `99012661954931238ded8c8b007157a8430204e1` | `contents: read` | Configures QEMU emulation for multi-architecture container builds (linux/amd64, linux/arm64) |
| **Docker Build & Push** | [`docker/build-push-action`](https://github.com/docker/build-push-action) | `v7.4.0` | `c3c9e263c25d99ce0380d002d59b67737d91b0dc` | `contents: read`, `packages: write` | Builds and pushes Docker images using Buildx and BuildKit |
| **Docker Metadata** | [`docker/metadata-action`](https://github.com/docker/metadata-action) | `v6.2.0` | `dc802804100637a589fabce1cb79ff13a1411302` | `contents: read` | Extracts Docker tags and labels from Git reference and GitHub events |
| **Docker Repo Sync** | [`cloudposse/github-action-sync-docker-repos`](https://github.com/cloudposse/github-action-sync-docker-repos) | `v0.0.1` | `a1a04d57b75e6d64c978f02f777307ad03f6f605` | `contents: read` | Synchronizes container images across Docker Hub and OCI container repositories |


---

## 3. Workflow Implementations & Usage

```mermaid
graph TD
    Trigger[PR / Issue / Push / Tag / Schedule / Dispatch] --> Runner[StepSecurity Harden-Runner]
    Runner --> Checkout[Actions Checkout @ SHA]
    Checkout --> ActionChoice{Trigger Type}
    ActionChoice -->|Push to main| WikiSync[Andrew-Chen-Wang/github-wiki-action]
    ActionChoice -->|PR Comment| CommentTrigger[Khan/pull-request-comment-trigger]
    ActionChoice -->|Doc Sync| Autodocs[dineshsonachalam/markdown-autodocs]
    ActionChoice -->|Branch Sync| BranchSync[connor-baer/action-sync-branch]
    ActionChoice -->|Deploy Event| DeployAction[chrnorm/deployment-action]
    ActionChoice -->|Scheduled Hygiene| MaintenancePR[devops-infra/action-commit-push + action-pull-request]
    ActionChoice -->|Release PR| GitPRRelease[bakunyo/git-pr-release-action]
    ActionChoice -->|Container Deploy| PRDeploy[hngprojects/pr-deploy]
    ActionChoice -->|Benchmark Run| Benchmark[benchmark-action/github-action-benchmark]
    ActionChoice -->|Tag Push v*| TagRelease[ghalactic/github-release-from-tag]
    ActionChoice -->|Daily Schedule| ActivityReadme[jamesgeorge007/github-activity-readme]
    ActionChoice -->|Nightly Dependency| RenovateBot[renovatebot/github-action]
    ActionChoice -->|Quality Lint| MultiLint[wearerequired/lint-action]
    ActionChoice -->|Bot Authentication| AppToken[actions/create-github-app-token]
    ActionChoice -->|Dependabot PR| DependabotMerge[fastify/github-action-merge-dependabot]
    ActionChoice -->|PR Title Lint| PRLint[seferov/pr-lint-action]
    ActionChoice -->|Label Verification| PRLabelChecker[Optimal-AI/PR-Label-Checker]
    ActionChoice -->|Manual Approval Gate| ApprovalGate[trstringer/manual-approval]
    ActionChoice -->|API Testing| StepCI[stepci/stepci]
    ActionChoice -->|Dispatch Workflow| DispatchAction[benc-uk/workflow-dispatch]
    ActionChoice -->|Repo File Sync| FileSync[BetaHuhn/repo-file-sync-action]
    ActionChoice -->|Trigger & Wait| TriggerWait[convictional/trigger-workflow-and-wait]
    ActionChoice -->|Job Conclusion| ConclusionAction[technote-space/workflow-conclusion-action]
    ActionChoice -->|Actions Updater| ActionsUpdater[saadmk11/github-actions-version-updater]
    ActionChoice -->|Disk Space Cleaning| SlimHub[rokibhasansagar/slimhub_actions]
    ActionChoice -->|Dispatch & Wait| DispatchWait[the-actions-org/workflow-dispatch]
    ActionChoice -->|Workflow Queue| QueueAction[ahmadnassri/action-workflow-queue]
    ActionChoice -->|Workflow Sync| WfSync[varunsridharan/action-github-workflow-sync]
    ActionChoice -->|Cancel Redundant| AutoCancel[technote-space/auto-cancel-redundant-workflow]
    ActionChoice -->|Wait for Run| RunWait[ahmadnassri/action-workflow-run-wait]
    ActionChoice -->|GitFlow Lifecycle| GitFlow[hoangvvo/gitflow-workflow-action]
    ActionChoice -->|License Audit| Licensed[github/setup-licensed]
    ActionChoice -->|Keepalive Immortality| Immortality[PhrozenByte/gh-workflow-immortality]
    ActionChoice -->|Usage Audit| UsageAudit[fergusmacd/github-actions-usage]
    ActionChoice -->|Status Indicator| StatusIndicator[martialonline/workflow-status]
    ActionChoice -->|Custom Dispatch| CustomDispatch[lasith-kg/dispatch-workflow]
    ActionChoice -->|Checkbox Gate| CheckboxGate[wadackel/checkbox-workflow-action]
    ActionChoice -->|Comment on PR| CommentPR[NejcZdovc/comment-pr]
    ActionChoice -->|Wait for Workflow| WaitForWf[ArcticLampyrid/action-wait-for-workflow]
    ActionChoice -->|Git Flow Runner| GitFlowRunner[kvendingoldo/git-flow-action]
    ActionChoice -->|Gemini Actions| GeminiActions[dortort/gemini-actions]
    ActionChoice -->|CI Dokumentor| CIDokumentor[hoverkraft-tech/ci-dokumentor]
    ActionChoice -->|Gemini AI Review| GeminiAICodeReview[rubensflinco/gemini-code-review-action]
    ActionChoice -->|Gemini Review Bot| GeminiReviewBot[jgunnink/gemini-review-bot]
    ActionChoice -->|Git Auto Commit| GitAutoCommit[stefanzweifel/git-auto-commit-action]
    ActionChoice -->|Dependabot Merge CLI| DepMergeCLI[ahmadnassri/action-dependabot-auto-merge]
    ActionChoice -->|Autofix CI| AutofixCI[autofix-ci/action]
    ActionChoice -->|Auto Request Review| AutoReqReview[necojackarc/auto-request-review]
    ActionChoice -->|Auto Assign| AutoAssign[wow-actions/auto-assign]
    ActionChoice -->|Auto Close Issues| AutoCloseIssues[lucasbento/auto-close-issues]
    ActionChoice -->|Automerge PR| AutomergePR[reitermarkus/automerge]
    ActionChoice -->|Label Conflicts| LabelConflicts[mschilde/auto-label-merge-conflicts]
    ActionChoice -->|Pipeline Healer| PipeHealer[JAI0705/DevOps_Pipeline_healer_agent]
    ActionChoice -->|PR Auditor| PRAuditor[Shawnchee/the-auditor]
    ActionChoice -->|Reviewer Assign| AutoRevAssign[johnmanjiro13/auto-reviewer-assign]
    ActionChoice -->|Actions Docs| GHActionsDocs[3lvia/gh-actions-docs]
    ActionChoice -->|Merge Dep PRs| MergeDepPRs[desbo/merge-pr-action]
    ActionChoice -->|Auto Merge Bot| AutoMergeBot[casassg/auto-merge-bot]
    ActionChoice -->|Merge PRs| MergePRs[BaharaJr/merge-pr]
    ActionChoice -->|PR Automation| PRAutomation[devjoes/pr-automation]
    ActionChoice -->|Self Approve| SelfApprove[nicklegan/github-repo-self-approve-action]
    ActionChoice -->|Codeowners Labels| CodeownersLabel[pratikmallya/autolabeler-codeowners]
    ActionChoice -->|PR Reminder| PRReminder[Bhupesh-V/update-pr-reminder-action]
    ActionChoice -->|AI Code Guard| AICodeGuard[salehhashemi1992/ai-code-guard]
    ActionChoice -->|Add Badges| AddBadges[wow-actions/add-badges]
    ActionChoice -->|Branch Sync Action| SyncBranchAct[LucasRuy/sync-branch-action]
    ActionChoice -->|Gen Shdoc| GenShdoc[vargiuscuola/genshdoc]
    ActionChoice -->|Safe Dependabot| SafeDep[DiogoRibeiro7/safe-dependabot]
    ActionChoice -->|Dependabot Helper| DepHelper[onebalaban/DependabotHelper]
    ActionChoice -->|Dep Automerge| DepAutomerge[invi5H/dependabot-automerge]
    ActionChoice -->|Dependabot Workflow| DepWorkflow[GavinMeierSonos/dependabot-action]
    ActionChoice -->|Fetch Metadata| FetchMetadata[dependabot/fetch-metadata]
    ActionChoice -->|Dependabot Issue| DepIssue[goatandsheep/dependabot-issue-action]
    ActionChoice -->|Verified Bot Commit| VerifiedBotCommit[IAreKyleW00t/verified-bot-commit]
    ActionChoice -->|Issue Bot| IssueBot[imjohnbo/issue-bot]
    ActionChoice -->|No Free Usage| NoFreeUsage[fluttercandies/no-free-usage-action]
    ActionChoice -->|Setup Bot Identity| SetupBotIdentity[cli-stuff/setup-github-actions-bot]
    ActionChoice -->|Auto Issue Bot| AutoIssueBot[autoissue/autoissuebot]
    ActionChoice -->|Set Git User| SetGitUser[gotmax23/set-bot-git-user-action]
    ActionChoice -->|GitHub CI Bot| GHciBot[wzshiming/gh-ci-bot]
    ActionChoice -->|Google Chat Dispatch| GoogleChat[dtherhtun/google-chat-action]
    ActionChoice -->|CODEOWNERS Bot| CodeownersBot[gmolau/codeowners]
    ActionChoice -->|Auto Answer Bot| AutoAnswerBot[jmaxdev/automatic-answer]
    ActionChoice -->|PR Triage Bot| PRTriageBot[dinakars777/pr-triage-action]
    ActionChoice -->|AI PR Opener| AIPrOpener[teohsinyee/ai-pr-opener-bot]
    ActionChoice -->|Fixed Issues Labeler| FixLabeler[gh-bot/fix-labeler]
    ActionChoice -->|Playwright Triage| PwTriage[AhmedHoussou/action-test-failure-triage]
    ActionChoice -->|Git as GHA Bot| GitAsGHA[Lucky3028/git-as-gha]
    ActionChoice -->|Bot Check| BotCheck[dohyeon5626/bot-check-action]
    ActionChoice -->|Setup App Bot| SetupAppBot[SimonMarquis/setup-github-app-as-bot]
    ActionChoice -->|AutoHeal CI| AutoHealCI[nolekek/AutoHeal-CI]
    ActionChoice -->|PR Review Bot| PRReviewBot[kakaotech-25/Hackathon-PR-Review]
    ActionChoice -->|Gitbot Config| GitbotConfig[drengskapur/gitbot-config]
    ActionChoice -->|Add Reviewers| AddReviewersPR[crxqhuinvaiuoznzedkh/actions-add-reviewers]
    ActionChoice -->|Dependency Review| DepReview[actions/dependency-review-action]
    ActionChoice -->|npm Audit| NpmAudit[oke-py/npm-audit-action]
    ActionChoice -->|Setup Agent Skills| SetupSkills[devantler-tech/setup-agent-skills-action]
    ActionChoice -->|Setup Copilot CLI| SetupCopilot[mvkaran/setup-copilot-cli]
    ActionChoice -->|Copilot CLI| CopilotCLI[austenstone/copilot-cli]
    ActionChoice -->|CI Doctor| CIDoctor[depmedicdev-byte/ci-doctor]
    ActionChoice -->|Workflow Doctor| WorkflowDoctor[iamarunbrahma/workflow-doctor]
    ActionChoice -->|Skills Doctor| SkillsDoctor[ravi-arnan/agent-skills-doctor]
```

### 3.1 Wiki Sync Workflow ([`.github/workflows/wiki-sync.yml`](../.github/workflows/wiki-sync.yml))
Synchronizes documentation from `docs/` to GitHub Wiki on push to `main`:

```yaml
- name: Deploy Documentation to Wiki
  uses: Andrew-Chen-Wang/github-wiki-action@1bbb4280446f9630e8e21a18012cbacf3b0f992e # v5
  with:
    path: docs
    strategy: clone
```

### 3.2 PR Comment Trigger Workflow ([`.github/workflows/pr-comment-trigger.yml`](../.github/workflows/pr-comment-trigger.yml))
Detects slash commands (e.g., `@deploy`, `/benchmark`, `/preview`, `/test`) on pull requests:

```yaml
- name: Check for deploy trigger
  uses: Khan/pull-request-comment-trigger@edab8d9ba7759221187ef7120592a6fbfada0d18 # v1.1.0
  id: check-deploy
  with:
    trigger: '@deploy'
    reaction: rocket
  env:
    GITHUB_TOKEN: ${{ github.token }}
```

### 3.3 Markdown Autodocs Workflow ([`.github/workflows/autodocs.yml`](../.github/workflows/autodocs.yml))
Updates documentation tables and code blocks automatically:

```yaml
- name: Markdown Autodocs
  uses: dineshsonachalam/markdown-autodocs@6596b4a049f087c7abe84cc7457e2c53652df810 # v1.0.7
  with:
    output_file_paths: '["README.md"]'
```

### 3.4 Reusable Deployment Workflow ([`.github/workflows/reusable-deployment.yml`](../.github/workflows/reusable-deployment.yml))
Creates GitHub environment deployments and connects status tracking:

```yaml
- name: Create Deployment Record
  uses: chrnorm/deployment-action@55729fcebec3d284f60f5bcabbd8376437d696b1 # v2.0.7
  id: deployment
  with:
    token: ${{ github.token }}
    environment: ${{ inputs.environment }}
    environment-url: ${{ inputs.environment_url }}
```

### 3.5 Branch Sync Workflow ([`.github/workflows/branch-sync.yml`](../.github/workflows/branch-sync.yml))
Synchronizes branches across staging or downstream environments:

```yaml
- name: Synchronize Branch
  uses: connor-baer/action-sync-branch@f5d20b6a6944c70909c187b558313dfc1d8daa48 # v2
  with:
    branch: ${{ inputs.target_branch }}
    token: ${{ github.token }}
    force: false
```

### 3.6 Automated Maintenance PR Workflow ([`.github/workflows/automated-pr-maintenance.yml`](../.github/workflows/automated-pr-maintenance.yml))
Performs automated hygiene commits and opens structured Pull Requests:

```yaml
- name: Commit and push changes
  uses: devops-infra/action-commit-push@be5ba37125c79eb0016cbd8cc385f0aa160538c5 # v0.9.2
  with:
    github_token: ${{ github.token }}
    commit_prefix: "[automation]"
    commit_message: ${{ inputs.commit_message }}
    target_branch: ${{ inputs.branch_name }}

- name: Open Pull Request
  uses: devops-infra/action-pull-request@e66e2ba93519dc63b9884a26e620e2fd0cffab2c # v0.5.5
  with:
    github_token: ${{ github.token }}
    source_branch: ${{ inputs.branch_name }}
    target_branch: main
    title: ${{ inputs.pr_title }}
    template: .github/PULL_REQUEST_TEMPLATE.md
    label: automation,maintenance
```

### 3.7 Git PR Release Workflow ([`.github/workflows/git-pr-release.yml`](../.github/workflows/git-pr-release.yml))
Aggregates merged pull requests into a release candidate pull request:

```yaml
- name: Generate Release Pull Request
  uses: bakunyo/git-pr-release-action@035b7151a53745c03b85c6274ab1ae4bc734eccd # v1.4
  env:
    GITHUB_TOKEN: ${{ github.token }}
    GIT_PR_RELEASE_BRANCH_PRODUCTION: ${{ inputs.base_branch }}
    GIT_PR_RELEASE_BRANCH_STAGING: ${{ inputs.head_branch }}
```

### 3.8 Reusable PR Deploy Workflow ([`.github/workflows/reusable-pr-deploy.yml`](../.github/workflows/reusable-pr-deploy.yml))
Spins up containerized PR preview environments on remote Docker hosts:

```yaml
- name: Deploy Pull Request Container
  uses: hngprojects/pr-deploy@2f8b3e0dce07f0c6f7e6e80018dc52081a61b63b # V2.0.1
  with:
    context: ${{ inputs.docker_context }}
    server_port: ${{ inputs.server_port }}
  env:
    SERVER_HOST: ${{ secrets.SERVER_HOST }}
    SERVER_USERNAME: ${{ secrets.SERVER_USERNAME }}
    SERVER_PASSWORD: ${{ secrets.SERVER_PASSWORD }}
```

### 3.9 Continuous Benchmark Workflow ([`.github/workflows/continuous-benchmark.yml`](../.github/workflows/continuous-benchmark.yml))
Monitors execution performance and tracks metrics across commits:

```yaml
- name: Store and track benchmark results
  uses: benchmark-action/github-action-benchmark@4322e5726e6334590d251fc4f92bec0efafc45dc # v1.22.2
  with:
    name: SakThai Core Benchmarks
    tool: 'pytest'
    output-file-path: output.json
    github-token: ${{ github.token }}
    auto-push: false
    comment-on-alert: true
    fail-on-alert: false
```

### 3.10 Release from Tag Workflow ([`.github/workflows/release-from-tag.yml`](../.github/workflows/release-from-tag.yml))
Creates GitHub Releases automatically upon pushing SemVer `v*` tags:

```yaml
- name: Create GitHub Release
  uses: ghalactic/github-release-from-tag@30770b91acccc8e1e2f14562d813cb30af08f1c6 # v6
  with:
    generateReleaseNotes: true
  env:
    GITHUB_TOKEN: ${{ github.token }}
```

### 3.11 Activity in Readme Workflow ([`.github/workflows/activity-readme.yml`](../.github/workflows/activity-readme.yml)) — *Decommissioned in PR #2085*
> [!NOTE]
> Decommissioned: The repository README's activity section is manually curated with governance documents (plans, ADRs, coverage). Furthermore, protected branch policies reject direct automated commits to `main`. Succeeded by automated status checks and weekly maintenance workflows.

### 3.12 Renovate Bot Workflow ([`.github/workflows/renovate.yml`](../.github/workflows/renovate.yml))
Self-hosted Renovate runner checking dependencies with dry-run support:

```yaml
- name: Run Renovate
  uses: renovatebot/github-action@acdd6bda8b035c99ce59d5675816af2aa65a1774 # v46.3.14
  with:
    configurationFile: .github/renovate.json5
    token: ${{ secrets.RENOVATE_TOKEN || github.token }}
  env:
    LOG_LEVEL: info
    RENOVATE_DRY_RUN: ${{ inputs.dry_run || 'full' }}
```

### 3.13 Multi-Linter Action Workflow ([`.github/workflows/lint-check.yml`](../.github/workflows/lint-check.yml))
Runs linters and formatters with automatic annotations and optional fixes:

```yaml
- name: Run Lint Action
  uses: wearerequired/lint-action@124229c6e2974984ba137c67a499ba28bfc33e33 # v3.0.2
  with:
    github_token: ${{ github.token }}
    ruff: true
    auto_fix: ${{ inputs.auto_fix || false }}
```

### 3.14 Reusable GitHub App Token Generator ([`.github/workflows/reusable-app-token.yml`](../.github/workflows/reusable-app-token.yml))
Exchanges app credentials for short-lived bot installation access tokens:

```yaml
- name: Generate GitHub App Token
  uses: actions/create-github-app-token@64ab729a6294000f5aa4a4bc0b73d1f32bc45510 # v3.3.0
  id: app-token
  with:
    app-id: ${{ secrets.APP_ID }}
    private-key: ${{ secrets.PRIVATE_KEY }}
    owner: ${{ inputs.owner || github.repository_owner }}
```

### 3.15 Dependabot Auto-Merge Workflow ([`.github/workflows/dependabot-auto-merge.yml`](../.github/workflows/dependabot-auto-merge.yml))
Automatically evaluates, approves, and merges eligible Dependabot pull requests based on SemVer policies and un-spoofable actor verification:

```yaml
- name: Auto-Merge Dependabot PR
  uses: fastify/github-action-merge-dependabot@73ec4cbb5e56df5591eae286972d5b2201ffe90f # v3.15.0
  with:
    github-token: ${{ secrets.GITHUB_TOKEN }}
    target: ${{ inputs.target || 'any' }}
    pr-number: ${{ inputs.pr_number || '' }}
    merge-method: squash
```

### 3.16 PR Lint Action Workflow ([`.github/workflows/pr-lint.yml`](../.github/workflows/pr-lint.yml))
Enforces Conventional Commits title structure on incoming pull requests:

```yaml
- name: Verify PR Title Conventional Commits
  uses: seferov/pr-lint-action@cbef81c153f36262fbcd92fe97d6c6b8736d891d # v2.0.0
  with:
    title-regex: '^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert|init)(\([a-zA-Z0-9_\-\/]+\))?: .+'
    error-message: 'PR title must follow Conventional Commits format (e.g., "feat: add feature", "fix(core): fix issue").'
```

### 3.17 PR Label Checker Workflow ([`.github/workflows/pr-label-checker.yml`](../.github/workflows/pr-label-checker.yml))
Automated workflow checking for mandatory classification labels on pull requests:

```yaml
- name: Check PR Labels
  uses: Optimal-AI/PR-Label-Checker@48d46fe6336aedcbb836ca580e86f195f9d14b01 # 1.0.3
```

### 3.18 Manual Workflow Approval Gate ([`.github/workflows/reusable-manual-approval-gate.yml`](../.github/workflows/reusable-manual-approval-gate.yml))
Enforces human-in-the-loop verification on critical pipelines:

```yaml
- name: Wait for manual approval
  uses: trstringer/manual-approval@fa642940caf8412403569b28b2db4a1df08a83a3 # v1.13.1
  with:
    secret: ${{ secrets.GITHUB_TOKEN }}
    approvers: ${{ inputs.approvers }}
    minimum-approvals: 1
```

### 3.19 Step CI API Testing ([`.github/workflows/step-ci.yml`](../.github/workflows/step-ci.yml))
Performs declarative HTTP/REST integration testing with Step CI:

```yaml
- name: Run Step CI
  uses: stepci/stepci@570a42a52dcb9c7864031da79b047ffbaa268847 # 2.8.2
  with:
    workflow: .stepci/smoke-test.yml
```

### 3.20 Reusable Workflow Dispatch ([`.github/workflows/reusable-workflow-dispatch.yml`](../.github/workflows/reusable-workflow-dispatch.yml))
Dispatches dependent downstream workflows programmatically:

```yaml
- name: Dispatch target workflow
  uses: benc-uk/workflow-dispatch@d004979be141727c7a17c28f603e2facc40d0855 # v1.3.3
  with:
    workflow: ${{ inputs.target_workflow }}
    token: ${{ github.token }}
```

### 3.21 Repo File Sync Workflow ([`.github/workflows/repo-file-sync.yml`](../.github/workflows/repo-file-sync.yml))
Synchronizes configuration and governance templates across repositories:

```yaml
- name: Run Repo File Sync
  uses: BetaHuhn/repo-file-sync-action@8b92be3375cf1d1b0cd579af488a9255572e4619 # v1.21.1
  with:
    GH_PAT: ${{ github.token }}
```

### 3.22 Reusable Trigger Workflow and Wait ([`.github/workflows/reusable-trigger-workflow-wait.yml`](../.github/workflows/reusable-trigger-workflow-wait.yml))
Triggers workflows and polls for final status conclusion:

```yaml
- name: Trigger remote workflow
  uses: convictional/trigger-workflow-and-wait@f69fa9eedd3c62a599220f4d5745230e237904be # v1.6.5
  with:
    owner: beer-sakthai
    repo: Sak-Family-Agent
    github_token: ${{ github.token }}
    workflow_file_name: ${{ inputs.workflow_file }}
```

### 3.23 Workflow Conclusion Evaluator ([`.github/workflows/workflow-conclusion.yml`](../.github/workflows/workflow-conclusion.yml))
Aggregates predecessor status outcomes across multiple asynchronous matrix jobs:

```yaml
- name: Evaluate conclusions
  uses: technote-space/workflow-conclusion-action@45ce8e0eb155657ab8ccf346ade734257fd196a5 # v3.0.3
```

### 3.24 Actions Version Updater ([`.github/workflows/actions-version-updater.yml`](../.github/workflows/actions-version-updater.yml))
Automated periodic scanner to discover and propose action updates:

```yaml
- name: Run GitHub Actions Version Updater
  uses: saadmk11/github-actions-version-updater@764bee6cd2905c6c91624f35332f1472fa736c23 # v1.0.3
  with:
    token: ${{ github.token }}
```

### 3.25 Runner Disk Space Cleaner ([`.github/workflows/runner-disk-cleaner.yml`](../.github/workflows/runner-disk-cleaner.yml))
Reclaims ephemeral disk space before executing large ML, model, or container builds:

```yaml
- name: Clean runner environment
  uses: rokibhasansagar/slimhub_actions@5560c2d964bc240edfc5a0855b4b2c8261a29f29 # v25.42.5
```

### 3.26 Reusable Workflow Dispatch & Wait ([`.github/workflows/reusable-workflow-dispatch-wait.yml`](../.github/workflows/reusable-workflow-dispatch-wait.yml))
Triggers a workflow dispatch event and waits for conclusion:

```yaml
- name: Trigger and wait
  uses: the-actions-org/workflow-dispatch@3133c5d135c7dbe4be4f9793872b6ef331b53bc7 # v4.0.0
  with:
    workflow: ${{ inputs.target_workflow }}
    token: ${{ github.token }}
```

### 3.27 Workflow Queue Serializer ([`.github/workflows/workflow-queue.yml`](../.github/workflows/workflow-queue.yml))
Guarantees strictly serialized execution across concurrent workflow dispatch events:

```yaml
- name: Queue Execution
  uses: ahmadnassri/action-workflow-queue@542658b3a8270cac81ae15d401b0d974732808ac # v1.2.0
  with:
    queue-name: global-deploy-queue
    timeout: 600
```

### 3.28 GitHub Workflow Sync ([`.github/workflows/github-workflow-sync.yml`](../.github/workflows/github-workflow-sync.yml))
Synchronizes GitHub Actions workflow files across repositories:

```yaml
- name: Sync workflows
  uses: varunsridharan/action-github-workflow-sync@3c60cce5ee8e615a7c68ac75fc14893dcac62d49 # 3.5
  with:
    GITHUB_TOKEN: ${{ github.token }}
    REPOSITORIES: beer-sakthai/Sak-Family-Agent
    WORKFLOW_FILES: lint-check.yml
```

### 3.29 Auto Cancel Redundant Workflows ([`.github/workflows/auto-cancel-redundant.yml`](../.github/workflows/auto-cancel-redundant.yml))
Automatically cancels outdated in-flight runs when newer commits arrive:

```yaml
- name: Cancel redundant workflow runs
  uses: technote-space/auto-cancel-redundant-workflow@7d35aba30420fc2368f8aeed50371e99e7fa3239 # v1.7.5
  with:
    GITHUB_TOKEN: ${{ github.token }}
```

### 3.30 Workflow Run Wait ([`.github/workflows/workflow-run-wait.yml`](../.github/workflows/workflow-run-wait.yml))
Waits for previous in-flight workflow runs to complete:

```yaml
- name: Wait for in-flight runs
  uses: ahmadnassri/action-workflow-run-wait@2aa3d9e1a12ecaaa9908e368eaf2123bb084323e # v1.4.4
  with:
    delay: 10
    timeout: 600
```

### 3.31 GitFlow Lifecycle Automation ([`.github/workflows/gitflow-lifecycle.yml`](../.github/workflows/gitflow-lifecycle.yml))
Automates GitFlow branching, release tags, and hotfix merges:

```yaml
- name: Run GitFlow Workflow Action
  uses: hoangvvo/gitflow-workflow-action@a8dcd721fe5390b7f837873d5af2497980890a7e # 0.3.8
  with:
    develop_branch: main
    main_branch: main
```

### 3.32 Setup GitHub Licensed ([`.github/workflows/licensed-audit.yml`](../.github/workflows/licensed-audit.yml))
Installs and configures official GitHub Licensed dependency audit tools:

```yaml
- name: Setup GitHub Licensed
  uses: github/setup-licensed@be11bcbb82e3140b6cf260e647c3efeeca8fcefd # v1.3.1
  with:
    version: '4.4.1'
```

### 3.33 Workflow Immortality Keepalive ([`.github/workflows/workflow-immortality.yml`](../.github/workflows/workflow-immortality.yml))
Prevents scheduled GitHub Actions from being disabled due to 60 days of inactivity:

```yaml
- name: Keep Workflows Active
  uses: PhrozenByte/gh-workflow-immortality@39378c27dcacbc17e6fbf83057d1fc40c574000d # v1
  with:
    secret: ${{ github.token }}
```

### 3.34 Actions Usage Audit ([`.github/workflows/actions-usage-audit.yml`](../.github/workflows/actions-usage-audit.yml))
Audits billable GitHub Actions runner minutes across the organization:

```yaml
- name: Audit Workflow Usage
  uses: fergusmacd/github-actions-usage@86eef42173b5fe9778e33326468f51cc5a34348c # v0.9.2
  with:
    organisation: beer-sakthai
    gitHubAPIKey: ${{ github.token }}
```

### 3.35 Workflow Status Indicator ([`.github/workflows/workflow-status-indicator.yml`](../.github/workflows/workflow-status-indicator.yml))
Generates dynamic status summaries and workflow conclusion indicators:

```yaml
- name: Output Status Indicator
  uses: martialonline/workflow-status@326830cacf79872efe767e15031f58d1ea0508c4 # v4.2
```

### 3.36 Reusable Dispatch Method ([`.github/workflows/reusable-dispatch-method.yml`](../.github/workflows/reusable-dispatch-method.yml))
Dispatches cross-repository workflows using configurable dispatch methods:

```yaml
- name: Trigger Dispatch
  uses: lasith-kg/dispatch-workflow@2597e9a3d222d7959052dea1c009560bbeb495e4 # v3.0.0
  with:
    dispatch-method: workflow_dispatch
    owner: beer-sakthai
    repo: ${{ inputs.target_repo }}
    token: ${{ github.token }}
    workflow: lint-check.yml
```

### 3.37 Checkbox Workflow Trigger ([`.github/workflows/checkbox-trigger.yml`](../.github/workflows/checkbox-trigger.yml))
Triggers steps based on checkbox states in issues or pull requests:

```yaml
- name: Checkbox Action
  uses: wadackel/checkbox-workflow-action@39a84e680429bb174302beed9f222e06972cecf9 # v1.1.0
  with:
    id: test-checkbox
    number: 1
```

### 3.38 Reusable Comment PR Helper ([`.github/workflows/reusable-comment-pr.yml`](../.github/workflows/reusable-comment-pr.yml))
Publishes formatted markdown updates directly to pull requests:

```yaml
- name: Comment on PR
  uses: actions/github-script@3a2844b7e9c422d3c10d287c895573f7108da1b3 # v9.0.0
  with:
    script: ...
  env:
    COMMENT_BODY: ${{ inputs.comment_body }}
    PR_NUMBER: ${{ inputs.pr_number }}
```

The reusable workflow requires `comment_body` and `pr_number`. It updates the
existing marked comment when present and otherwise creates a new comment on the
specified pull request.

### 3.39 Wait for Workflow ([`.github/workflows/wait-for-workflow.yml`](../.github/workflows/wait-for-workflow.yml))
Polls and halts until the target named workflow completes:

```yaml
- name: Wait for target workflow
  uses: ArcticLampyrid/action-wait-for-workflow@ff297b23789206858260877c4b83026d90c6db8c # v1.3.0
  with:
    workflow: lint-check.yml
    token: ${{ github.token }}
```

### 3.40 Git Flow Action ([`.github/workflows/git-flow-action.yml`](../.github/workflows/git-flow-action.yml))
Executes GitFlow release branching and tagging operations:

```yaml
- name: Run Git Flow Action
  uses: kvendingoldo/git-flow-action@ca756ba150c376eb9bf35e3ff3ed591913bb7f11 # v2.16.0
  with:
    enable_git_push: ${{ inputs.enable_git_push || 'false' }}
    log_level: ${{ inputs.log_level || 'INFO' }}
    github_token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.41 Gemini Actions Dispatcher ([`.github/workflows/gemini-actions.yml`](../.github/workflows/gemini-actions.yml))
Meta-package and dispatcher for repository tasks automated by Google Gemini AI:

```yaml
- name: Execute Gemini Actions Dispatcher
  uses: dortort/gemini-actions@c7ce09711c46a567055a16a762c0c99fdf181aeb # v0.1.0
  with:
    action: ${{ inputs.action_mode || 'info' }}
```

### 3.42 CI Dokumentor Workflow ([`.github/workflows/ci-dokumentor.yml`](../.github/workflows/ci-dokumentor.yml))
Generates comprehensive documentation for CI/CD workflow manifests:

```yaml
- name: Document CI Workflows
  uses: hoverkraft-tech/ci-dokumentor@93a10eb9c637d6b06ef394f12d60189b192b87c2 # 0.6.1
  with:
    source: ${{ inputs.source_workflow || '.github/workflows/ci.yml' }}
    dry-run: ${{ inputs.dry_run || 'true' }}
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.43 Code Review by Gemini AI ([`.github/workflows/gemini-code-review-action.yml`](../.github/workflows/gemini-code-review-action.yml))
Reviews pull requests and provides automated diff chunk analysis using the Gemini API:

```yaml
- name: Run Gemini AI Code Review
  if: steps.check_secret.outputs.has_key == 'true'
  uses: rubensflinco/gemini-code-review-action@eff35325520e8afcd9ed86618920a4804925c05f # 1.0.6
  with:
    gemini_api_key: ${{ secrets.GEMINI_API_KEY }}
    github_token: ${{ secrets.GITHUB_TOKEN }}
    github_repository: ${{ github.repository }}
    github_pull_request_number: ${{ inputs.pull_request_number || '1' }}
    git_commit_hash: ${{ github.sha }}
    model: "gemini-3.8-flash"
    pull_request_diff: "dry-run-diff"
```

### 3.44 Gemini Review Bot ([`.github/workflows/gemini-review-bot.yml`](../.github/workflows/gemini-review-bot.yml))
Provides interactive PR code reviews, inline thread commentary, and diff analysis:

```yaml
- name: Execute Gemini Review Bot
  if: steps.check_secret.outputs.has_key == 'true'
  uses: jgunnink/gemini-review-bot@a1912666a1c394f0f7b51cb0910d02d54c1a93f7 # v1.5.0
  with:
    gemini_api_key: ${{ secrets.GEMINI_API_KEY }}
    github_token: ${{ secrets.GITHUB_TOKEN }}
    instructions: ${{ inputs.instructions || '' }}
```

### 3.45 Git Auto Commit ([`.github/workflows/git-auto-commit.yml`](../.github/workflows/git-auto-commit.yml))
Automatically commits changed files during workflow execution back to the repository:

```yaml
- name: Auto-commit changed files
  uses: stefanzweifel/git-auto-commit-action@d0b01107b5db882071f96de5dd4b54961ea93f4c # v7.2.1
  with:
    commit_message: "${{ inputs.commit_message || 'chore: automated file update' }}"
    file_pattern: ${{ inputs.file_pattern || '.' }}
```

### 3.46 Dependabot Auto Merge CLI ([`.github/workflows/dependabot-auto-merge-cli.yml`](../.github/workflows/dependabot-auto-merge-cli.yml))
Automates approval and merge commands for Dependabot pull requests based on target semantic versioning:

```yaml
- name: Run Dependabot Auto Merge CLI
  uses: ahmadnassri/action-dependabot-auto-merge@45fc124d949b19b6b8bf6645b6c9d55f4f9ac61a # v2.6.6
  with:
    github-token: ${{ secrets.GITHUB_TOKEN }}
    command: ${{ inputs.command || 'squash and merge' }}
    target: ${{ inputs.target || 'patch' }}
```

### 3.47 Autofix CI ([`.github/workflows/autofix.yml`](../.github/workflows/autofix.yml))
Automatically applies fixes for lint and formatting violations in pull requests:

```yaml
- name: Run autofix.ci
  uses: autofix-ci/action@c5b2d67aa2274e7b5a18224e8171550871fc7e4a # v1.3.4
  with:
    fail-fast: false
```

### 3.48 Auto Request Review ([`.github/workflows/auto-request-review.yml`](../.github/workflows/auto-request-review.yml))
Automatically requests reviews from designated reviewers and teams upon pull request creation:

```yaml
- name: Auto-request review
  uses: necojackarc/auto-request-review@9a4b11888f2d60c79120c5413f13eb63febc2b68 # v0.14.0
  with:
    token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.49 Auto Assign Issues & PRs ([`.github/workflows/auto-assign.yml`](../.github/workflows/auto-assign.yml))
Automatically assigns reviewers and assignees to new issues and pull requests:

```yaml
- name: Auto Assign Reviewers and Assignees
  uses: wow-actions/auto-assign@67fafa03df61d7e5f201734a2fa60d1ab111880d # v3.0.2
  with:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
    addReviewers: true
    addAssignees: true
```

### 3.50 Auto Close Issues ([`.github/workflows/auto-close-issues.yml`](../.github/workflows/auto-close-issues.yml))
Automatically identifies and closes stale or inactive issues according to repository timeline criteria:

```yaml
- name: Auto-close inactive issues
  uses: lucasbento/auto-close-issues@667e4f3cd71f2760a3869680944b8df55325b005 # v1.0.2
  with:
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.51 Auto Merge Pull Request ([`.github/workflows/automerge-pr.yml`](../.github/workflows/automerge-pr.yml))
Automatically merges approved pull requests when required labels, reviews, and status checks pass:

```yaml
- name: Auto-merge pull request
  uses: reitermarkus/automerge@634d0a4b51134c163eee182ac9aa79133eb33e8d # v2.8.0
  with:
    token: ${{ secrets.GITHUB_TOKEN }}
    dry-run: true
```

### 3.52 Auto Label Merge Conflicts ([`.github/workflows/auto-label-merge-conflicts.yml`](../.github/workflows/auto-label-merge-conflicts.yml))
Scans pull requests and automatically applies conflict labels when head branches diverge:

```yaml
- name: Auto-label merge conflicts
  uses: mschilde/auto-label-merge-conflicts@3fdaf1c8b3f8e5b0f88753d9cb3c9c779370b3ef # master (node:22-alpine)
  with:
    CONFLICT_LABEL_NAME: "has-conflicts"
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

### 3.53 Pipeline Healer ([`.github/workflows/pipeline-healer.yml`](../.github/workflows/pipeline-healer.yml))
AI-powered agent to diagnose and suggest remediation steps for failed pipeline steps:

```yaml
- name: Run Pipeline Healer
  uses: JAI0705/DevOps_Pipeline_healer_agent@a23105b6783cdd78c9a1417f1d20d66d5cb7598d # v1
  with:
    groq-api-key: ${{ secrets.GROQ_API_KEY }}
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.54 The Auditor PR Reviewer ([`.github/workflows/the-auditor.yml`](../.github/workflows/the-auditor.yml))
Gemini-powered automated pull request reviewer and code quality auditor:

```yaml
- name: Run The Auditor
  uses: Shawnchee/the-auditor@fdc6bdd022bbe244c9134d14b8241f04e4537142 # v1.0.0
  with:
    gemini_api_key: ${{ secrets.GEMINI_API_KEY }}
    github_token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.55 Auto Reviewer Assign ([`.github/workflows/auto-reviewer-assign.yml`](../.github/workflows/auto-reviewer-assign.yml))
Automatically assigns reviewers to pull requests based on configurable rules:

```yaml
- name: Auto Assign Reviewers
  uses: johnmanjiro13/auto-reviewer-assign@cac72d552c3f3163adfb7bc4a3f676163911d0ef # v0.2.0
  with:
    token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.56 GH Actions Docs ([`.github/workflows/gh-actions-docs.yml`](../.github/workflows/gh-actions-docs.yml))
Generates documentation tables for composite actions and workflow interfaces:

```yaml
- name: Run gh-actions-docs
  uses: 3lvia/gh-actions-docs@2db29362f0d6d92052f6fa49b71743af5f0c11f8 # v1.2.5
```

### 3.57 Merge Dependency Update PRs ([`.github/workflows/merge-pr-action.yml`](../.github/workflows/merge-pr-action.yml))
Automatically reviews and merges automated dependency update pull requests:

```yaml
- name: Merge Dependency Update PRs
  uses: desbo/merge-pr-action@1accf075c170137f89b939d6f5d7b2600d0dc344 # v0.3.2
  with:
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.58 Auto Merge Bot ([`.github/workflows/auto-merge-bot.yml`](../.github/workflows/auto-merge-bot.yml))
Merges pull requests matching target prefixes or labels when checks succeed:

```yaml
- name: Run Auto Merge Bot
  uses: casassg/auto-merge-bot@5d2a038b1b9ac48a0ac698519001d3e6cd299747 # v0.3.6
  with:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
    TAG: "automerge"
```

### 3.59 Automatically Merge Pull Requests ([`.github/workflows/merge-pr.yml`](../.github/workflows/merge-pr.yml))
Merges pull requests on demand or schedule based on target branch and merge method:

```yaml
- name: Auto Merge PR
  uses: BaharaJr/merge-pr@28444c475789780e15b5b4f5e67a5309a7f48d6a # 0.0.3
  with:
    token: ${{ secrets.GITHUB_TOKEN }}
    method: "squash"
```

### 3.60 PR Automation ([`.github/workflows/pr-automation.yml`](../.github/workflows/pr-automation.yml))
Automates pull request management and validation with branch blacklisting:

```yaml
- name: Run PR Automation
  uses: devjoes/pr-automation@b9f61eef9e676ad2253aa4a08a2313468e7e57b7 # v0.1.0
  with:
    token: ${{ secrets.GITHUB_TOKEN }}
    branchBlackList: "main"
```

### 3.61 GitHub Repository Self Approve Action ([`.github/workflows/self-approve.yml`](../.github/workflows/self-approve.yml))
Self-approves internal automation pull requests via GitHub App installation authentication:

```yaml
- name: Self Approve PR
  uses: nicklegan/github-repo-self-approve-action@bea11671222460fbc41ad06797a0de470985f602 # v1.0.1
  with:
    appid: ${{ secrets.APP_ID }}
    privatekey: ${{ secrets.APP_PRIVATE_KEY }}
    installationid: ${{ secrets.APP_INSTALLATION_ID }}
```

### 3.62 Autolabeler CODEOWNERS ([`.github/workflows/autolabeler-codeowners.yml`](../.github/workflows/autolabeler-codeowners.yml))
Labels pull requests based on path ownership mappings defined in `CODEOWNERS`:

```yaml
- name: Run Autolabeler CODEOWNERS
  uses: pratikmallya/autolabeler-codeowners@cca9694441f25116fcb5d5f16757a6e43e5c4375 # 0.1
  with:
    githubToken: ${{ secrets.GITHUB_TOKEN }}
```

### 3.63 Update PR Reminder ([`.github/workflows/update-pr-reminder.yml`](../.github/workflows/update-pr-reminder.yml))
Reminds contributors to keep PR descriptions up to date when new commits are pushed:

```yaml
- name: Run Update PR Reminder
  uses: Bhupesh-V/update-pr-reminder-action@9ccd3478ba932042624093b7153300ce63a68b66 # v1
  with:
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.64 AI Code Guard ([`.github/workflows/ai-code-guard.yml`](../.github/workflows/ai-code-guard.yml))
Automated AI-assisted code review guardrail for pull requests:

```yaml
- name: Run AI Code Guard
  uses: salehhashemi1992/ai-code-guard@769ff29bf912ecf13a432773cb8bbd076b850207 # v1.1.0
  with:
    openai-api-key: ${{ secrets.OPENAI_API_KEY }}
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.65 Add Badges ([`.github/workflows/add-badges.yml`](../.github/workflows/add-badges.yml))
Appends CI status and coverage badges to markdown files or README documentation:

```yaml
- name: Add Badges
  uses: wow-actions/add-badges@43f2c1eaecfb2596b89a8136a3fbda4f18d1d188 # v1.1.0
  with:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

### 3.66 Sync Branch Action ([`.github/workflows/sync-branch-action.yml`](../.github/workflows/sync-branch-action.yml))
Keeps downstream staging or feature branches synchronized with base branches:

```yaml
- name: Sync Branch Action
  uses: LucasRuy/sync-branch-action@2208081dfed383bf8e9c13ce862061a3e7a58239 # v1.2.0
  env:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
    SOURCE_BRANCH: "main"
    DESTINATION_BRANCH: "staging"
```

### 3.67 Generate Documentation ([`.github/workflows/genshdoc.yml`](../.github/workflows/genshdoc.yml))
Generates documentation from annotated shell scripts using `genshdoc`:

```yaml
- name: Run genshdoc
  uses: vargiuscuola/genshdoc@0f2a1895670c474de679631a33eae9369743af5f # v1.0
  with:
    source: "scripts"
```

### 3.68 Safe Dependabot Policy ([`.github/workflows/safe-dependabot.yml`](../.github/workflows/safe-dependabot.yml))
Validates `.github/dependabot.yml` against conservative update policies and ecosystem directory coverage:

```yaml
- name: Run Safe Dependabot Policy Check
  uses: DiogoRibeiro7/safe-dependabot@6108108e756497ce9c7b4e9e38d76fea453c1181 # v1.1.1
  with:
    config-path: ".github/dependabot.yml"
    max-open-prs: "10"
    require-major-ignore: "false"
    detect-ecosystems: "false"
```

### 3.69 Dependabot Helper ([`.github/workflows/dependabot-helper.yml`](../.github/workflows/dependabot-helper.yml))
Records execution timestamps and greets automated dependency maintainers:

```yaml
- name: Run Dependabot Helper
  uses: onebalaban/DependabotHelper@9455093e7f3d2338e9eeb42984865e29660e3ad8 # v1
  with:
    who-to-greet: "Dependabot"
```

### 3.70 Dependabot Automerge ([`.github/workflows/dependabot-automerge.yml`](../.github/workflows/dependabot-automerge.yml))
Automatically reviews, approves, and merges eligible patch and minor Dependabot pull requests:

```yaml
- name: Automatically Merge Dependabot PRs
  uses: invi5H/dependabot-automerge@aea0b2bd7e72af2f06118ce377821568046589f6 # v1.0.0
```

### 3.71 Dependabot Workflow Action ([`.github/workflows/dependabot-workflow.yml`](../.github/workflows/dependabot-workflow.yml))
Runs containerized Dependabot version update passes directly inside custom GitHub Actions workflows:

```yaml
- name: Run Dependabot Action
  uses: GavinMeierSonos/dependabot-action@a0789e7b36fd4cf0ba2906e77568ae5deae85f95 # v1.10-beta
  with:
    repo-name: ${{ github.repository }}
    github-token: ${{ secrets.GITHUB_TOKEN }}
    registry-token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.72 Dependabot Fetch Metadata ([`.github/workflows/dependabot-fetch-metadata.yml`](../.github/workflows/dependabot-fetch-metadata.yml))
Extracts structured metadata (semver delta, ecosystems, alert CVSS, compatibility scores) from Dependabot pull requests:

```yaml
- name: Fetch Dependabot metadata
  uses: dependabot/fetch-metadata@25dd0e34f4fe68f24cc83900b1fe3fe149efef98 # v3.1.0
  with:
    github-token: ${{ github.token }}
    skip-verification: true
```

### 3.73 Dependabot Issue for PRs ([`.github/workflows/dependabot-issue.yml`](../.github/workflows/dependabot-issue.yml))
Automatically creates triage and tracking issues for incoming Dependabot pull requests:

```yaml
- name: Create Dependabot Issue
  uses: goatandsheep/dependabot-issue-action@085384c6fc7247bf455bcd86178c6fc8a5ffc1d5 # v1.0.1
  env:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

### 3.74 Enable Automerge for Dependabot ([`.github/workflows/enable-automerge-dependabot.yml`](../.github/workflows/enable-automerge-dependabot.yml))
Enables GitHub native auto-merge for incoming Dependabot PRs based on target SemVer update rules:

```yaml
- name: Enable automerge via Dependabot Automerge
  uses: halostatue/dependabot-automerge@61a7c53cf7dd144b2e874cb0bc163ed4d3a89f22 # v1.0.1
  with:
    repo-token: ${{ secrets.GITHUB_TOKEN }}
    update-type: patch
    merge-type: squash
```

### 3.75 Automatic Contrib PRs ([`.github/workflows/auto-contrib-pr.yml`](../.github/workflows/auto-contrib-pr.yml))
Automatically scans and opens pull requests adding standard CONTRIBUTING.md guidelines to repositories missing contribution documentation:

```yaml
- name: Open pull request for missing CONTRIBUTING.md
  uses: github/automatic-contrib-prs@fbb93799968fd54783c29339b95e9fcf888c8709 # v2.1.8
  env:
    GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
    ORGANIZATION: ${{ github.repository_owner }}
    PR_TITLE: 'docs: add CONTRIBUTING.md guidelines'
    PR_BODY: 'Standardized CONTRIBUTING.md guidelines for repository development and contribution workflows.'
    REPOS_JSON_LOCATION: 'repos.json'
```

### 3.76 Auto Update Branches ([`.github/workflows/autoupdate-branches.yml`](../.github/workflows/autoupdate-branches.yml) & [`.github/workflows/auto-update-branch.yml`](../.github/workflows/auto-update-branch.yml))
Automatically updates open pull request branches with latest changes landed on destination branches:

```yaml
- name: Auto-update branches from destination
  uses: chinthakagodawita/autoupdate@0707656cd062a3b0cf8fa9b2cda1d1404d74437e # v1.7.0
  env:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
    PR_FILTER: 'all'
    PR_READY_STATE: 'ready_for_review'
    MERGE_CONFLICT_ACTION: 'ignore'
    DRY_RUN: 'false'
```

Complementary native workflow [`.github/workflows/auto-update-branch.yml`](../.github/workflows/auto-update-branch.yml) uses [`scripts/auto_update_pr_branch.py`](../scripts/auto_update_pr_branch.py) to provide multi-event triggers (`push`, `pull_request`, `workflow_run`, `issue_comment`, `schedule`, `workflow_dispatch`), non-blocking conflict warnings, and rich Step Summary reporting.


### 3.77 Generate Roadmap ([`.github/workflows/generate-roadmap.yml`](../.github/workflows/generate-roadmap.yml))
Generates dynamic Mermaid flowchart roadmaps from repository milestones and issue dependencies:

```yaml
- name: Generate Mermaid Roadmap
  uses: inat-get/action-is-roadmap@9fecd4863d39e5033e9c641a381e00d9c1a21265 # v2
  with:
    github_token: ${{ secrets.GITHUB_TOKEN }}
    output_type: 'file'
    output_path: 'ROADMAP.md'
    config_file: '.github/roadmap-styles.yml'
```

### 3.78 Rational Test Automation Server ([`.github/workflows/rational-test-server.yml`](../.github/workflows/rational-test-server.yml))
Executes enterprise test automation suites hosted on Rational Test Automation Server:

```yaml
- name: Execute Rational Test Automation Server Action
  uses: IBM/devopsauto-testserver-actions@c704855bdbbae4f0df152919d00fb0bd40f67ee0 # v1
  with:
    serverUrl: ${{ secrets.RTAS_SERVER_URL }}
    offlineToken: ${{ secrets.RTAS_OFFLINE_TOKEN }}
```

### 3.79 GitHub Actions Documenter ([`.github/workflows/gh-actions-documenter.yml`](../.github/workflows/gh-actions-documenter.yml))
Generates automated agenda and table documentation for repository GitHub Actions workflows:

```yaml
- name: Document Workflows
  uses: gizumon/github-actions-documenter@843a0f92e66b5db20f76d3c707beb0329b48c628 # v0.2.2
  with:
    target-filepaths: ".github/workflows"
```

### 3.80 Wiki Page Maintenance ([`.github/workflows/wiki-page-maintenance.yml`](../.github/workflows/wiki-page-maintenance.yml))
Generates and maintains table of contents and backlinks across repository Markdown wiki documentation:

```yaml
- name: Maintain Wiki Markdown Structure
  uses: umonkey/github-wiki-tools@72074b2f45265374a7571550ff7576cbae15af60 # v2.4.2
  with:
    path: "docs"
    update_tocs: "true"
    update_backlinks: "true"
```

### 3.81 GitHub Actions Auto-Docs ([`.github/workflows/gh-actions-auto-docs.yml`](../.github/workflows/gh-actions-auto-docs.yml))
Extracts action and workflow metadata to update markdown documentation tables:

```yaml
- name: Generate Action Docs
  uses: pndurette/gh-actions-auto-docs@e6b4c8b27a1ddd45e1b3157d68ebacd83dd02cd5 # v1.0.1
  with:
    include_inputs: "true"
    include_outputs: "true"
    git_push: "false"
```

### 3.82 SLSA Provenance Generator ([`.github/workflows/generator-generic-ossf-slsa3-publish.yml`](../.github/workflows/generator-generic-ossf-slsa3-publish.yml))
Generates SLSA Level 3 cryptographically signed provenance for build artifacts using OpenSSF's official generic generator reusable workflow:

```yaml
- name: Generate SLSA Provenance
  uses: slsa-framework/slsa-github-generator/.github/workflows/generator_generic_slsa3.yml@f7dd8c54c2067bafc12ca7a55595d5ee9b75204a # v2.1.0
  with:
    base64-subjects: "${{ needs.build.outputs.digests }}"
    upload-assets: true
```

### 3.83 Dependfix Security Auto Fix ([`.github/workflows/dependfix-security-auto-fix.yml`](../.github/workflows/dependfix-security-auto-fix.yml))
Automates remediation and reporting for Dependabot & Code Scanning security alerts:

```yaml
- name: Run Dependfix
  uses: dependfix/dependfix@80883880c7016b093c4721cc5a8b2d51eef102a0 # v1.1.0
  with:
    mode: "report-only"
    severity-threshold: "high"
    github-token: ${{ secrets.GITHUB_TOKEN }}
    dry-run: "true"
```

### 3.84 DependaFix AI Remediation ([`.github/workflows/dependafix-ai-remediation.yml`](../.github/workflows/dependafix-ai-remediation.yml))
AI-powered agent to resolve breaking syntax and API changes introduced by dependency updates:

```yaml
- name: Run DependaFix AI Remediation
  uses: harishrsk/dependafix-action@a5c537144e03f8c2d42734060736dacdc22e53d5 # v1.0.0
  with:
    gemini_api_key: ${{ secrets.GEMINI_API_KEY }}
    github_token: ${{ secrets.GITHUB_TOKEN }}
    license_key: ${{ secrets.DEPENDAFIX_LICENSE_KEY }}
```

### 3.85 Patchbot Vulnerability Scanner ([`.github/workflows/patchbot-scanner.yml`](../.github/workflows/patchbot-scanner.yml))
Scans lockfiles and packages against vulnerability threat feeds and exports SARIF findings:

```yaml
- name: Scan Vulnerabilities with Patchbot
  uses: PrismorSec/patchbot@60906559fec33549e4ac97f5f3e707c517342486 # v0.3.0
  with:
    path: "."
    fail-on: "none"
    upload-sarif: "true"
    sarif-output: "patchbot.sarif"
```

### 3.86 Python Lint Code Scanning ([`.github/workflows/python-lint-sarif.yml`](../.github/workflows/python-lint-sarif.yml))
Executes Python linters/type checkers and publishes findings to GitHub Code Scanning:

```yaml
- name: Run Python Lint with SARIF Export
  uses: advanced-security/python-lint-code-scanning-action@7ebf81c5860ee4d41849872bc2f95b4243c8dc28 # v1.1.3
  with:
    linter: "ruff"
    python-version: "3.11"
    target: "personas/sakthai"
    output: "ruff.sarif"
```

### 3.87 Verified Bot Commit ([`.github/workflows/verified-bot-commit.yml`](../.github/workflows/verified-bot-commit.yml))
Generates cryptographically verified commits authored by bot accounts via GitHub GraphQL API without local GPG signing keys:

```yaml
- name: Create Verified Bot Commit
  uses: IAreKyleW00t/verified-bot-commit@3a1e72c2443cce5574f76a9b2bb36e355d667743 # v2.3.7
  with:
    files: ${{ inputs.files || 'docs/*.md' }}
    message: "${{ inputs.message || 'chore: automated verified bot commit' }}"
    token: ${{ secrets.GITHUB_TOKEN }}
    if-no-commit: ignore
```

### 3.88 Issue Bot Automation ([`.github/workflows/issue-bot.yml`](../.github/workflows/issue-bot.yml))
Generates scheduled issues, manages project backlogs, and automates assignee rotation and previous issue closure:

```yaml
- name: Run Issue Bot
  uses: imjohnbo/issue-bot@3188c6ce06249206709d3b1f274d0d4c5a521601 # v3.4.5
  with:
    token: ${{ secrets.GITHUB_TOKEN }}
    title: 'Weekly House of Sak Maintenance & Backlog Sync'
    body: 'Automated weekly maintenance tracker for House of Sak monorepo.'
    labels: 'maintenance,automation'
    close-previous: true
```

### 3.89 No Free Usage Guard ([`.github/workflows/no-free-usage.yml`](../.github/workflows/no-free-usage.yml))
Validates community contributor engagement (star/fork status) on new issue creation:

```yaml
- name: Verify Free Usage Policy
  uses: fluttercandies/no-free-usage-action@84718b1a36661a646d795bf4a7fd15a3f6f087e2 # v1.0.1
  with:
    token: ${{ secrets.GITHUB_TOKEN }}
    forked: false
    starred: false
    words: 'Thank you for opening an issue in House of Sak! Please consider starring the repository to support our open-source agent workspace.'
```

### 3.90 Setup GitHub Actions Bot Identity ([`.github/workflows/setup-github-actions-bot.yml`](../.github/workflows/setup-github-actions-bot.yml))
Configures canonical git author identity for automated bot commits (`github-actions[bot]`):

```yaml
- name: Setup GitHub Actions Bot
  uses: cli-stuff/setup-github-actions-bot@6f48e564efbb89283f4ec530312d3cfd23a95f58 # v0.1
```

### 3.91 Auto Issue Bot Triage ([`.github/workflows/auto-issue-bot.yml`](../.github/workflows/auto-issue-bot.yml))
Batch triage and management of repository issues across scheduled intervals:

```yaml
- name: Run Auto Issue Bot
  uses: autoissue/autoissuebot@5af0465ff89575e2b7d9650c9a2d3fb3b6faea36 # v1.1.1
  with:
    repo-token: ${{ secrets.GITHUB_TOKEN }}
    per-page: 20
    mode: 'read'
```

### 3.92 Set Bot Git User Identity ([`.github/workflows/set-bot-github-user.yml`](../.github/workflows/set-bot-github-user.yml))
Flexible bot author configuration supporting multiple service accounts (`github-actions`, `dependabot`):

```yaml
- name: Set Bot User Action
  uses: gotmax23/set-bot-git-user-action@f098db822a2e5baf8a268d7a0c7529734755b6ae # v1.2.0
  with:
    bot: ${{ inputs.bot || 'github-actions' }}
```

### 3.93 GitHub CI Bot Commands & Automation ([`.github/workflows/github-ci-bot.yml`](../.github/workflows/github-ci-bot.yml))
Prow-style chat command automation and pull request lifecycle management (`/lgtm`, `/hold`, `/rebase`, `/cherry-pick`):

```yaml
- name: Run GitHub CI Bot
  uses: wzshiming/gh-ci-bot@91068dab3f3130054b3569e2b0dd2db07cd53c2a # v1.8.0
  env:
    GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
    BLUNDERBUSS_REVIEWER_COUNT: '2'
```

### 3.94 Google Chat Dispatcher ([`.github/workflows/google-chat-notification.yml`](../.github/workflows/google-chat-notification.yml))
Sends build status cards and CI event notifications to Google Chat spaces via webhooks:

```yaml
- name: Send Google Chat Notification
  if: env.GOOGLE_CHAT_WEBHOOK != ''
  uses: dtherhtun/google-chat-action@dec309966ac02aa06cf79fb930096919ed8d7baf # v0.9
  with:
    webhook: ${{ secrets.GOOGLE_CHAT_WEBHOOK }}
    project: 'House of Sak'
    branch: ${{ github.ref_name }}
    commit: ${{ github.sha }}
    status: ${{ inputs.status || 'success' }}
  env:
    GOOGLE_CHAT_WEBHOOK: ${{ secrets.GOOGLE_CHAT_WEBHOOK }}
```

### 3.95 CODEOWNERS Bot Generator ([`.github/workflows/codeowners-bot.yml`](../.github/workflows/codeowners-bot.yml))
Compiles modular directory-level CODEOWNERS files into the canonical repository `.github/CODEOWNERS`:

```yaml
- name: Run CODEOWNERS Bot
  uses: gmolau/codeowners@efba36333e402884498dc49d216d2f9612bd69a8 # v0.1.5
```

### 3.96 GitHub Bot Auto-Answer ([`.github/workflows/github-bot-auto-answer.yml`](../.github/workflows/github-bot-auto-answer.yml))
Auto-responds with contributor onboarding guidance and acknowledgement on new issue creation:

```yaml
- name: Auto-Respond to Contributor
  uses: jmaxdev/automatic-answer@18cb23e840a04d7b2644a767f6246cc850475885 # v1.0.1
  with:
    token: ${{ secrets.GITHUB_TOKEN }}
    issue_comment: "Thank you for creating an issue in House of Sak! Our automated agents and maintainers will review your contribution shortly."
    pr_comment: "Thank you for opening a pull request in House of Sak! Our CI test suite and reviewer workflows are running."
    add_labels: false
```

### 3.97 PR Triage Bot ([`.github/workflows/pr-triage-bot.yml`](../.github/workflows/pr-triage-bot.yml))
Triages incoming pull requests at birth: classifies change types, calculates risk scores, detects duplicate submissions, and generates author profiles:

```yaml
- name: Run PR Triage
  uses: dinakars777/pr-triage-action@423e4bee6992248223e6bc4f5840c0ca2e9c0dcf # v1.0.0
  with:
    github-token: ${{ secrets.GITHUB_TOKEN }}
    duplicate-threshold: "0.8"
    enable-labels: "true"
    enable-duplicate-check: "true"
    enable-contributor-profile: "true"
```

### 3.98 AI PR Opener Bot ([`.github/workflows/ai-pr-opener-bot.yml`](../.github/workflows/ai-pr-opener-bot.yml))
Automates GitHub App-authenticated pull request creation, branching, drafting, and reviewer requests for autonomous agents:

```yaml
- name: Open Pull Request via App Bot
  uses: teohsinyee/ai-pr-opener-bot@4c36fd7b3830433b7c7f0cd5f8c16ed6cd524351 # v1.0.0
  with:
    app_id: ${{ secrets.BOT_APP_ID }}
    private_key: ${{ secrets.BOT_APP_PRIVATE_KEY }}
    branch: ${{ inputs.branch }}
    base: ${{ inputs.base }}
    title: ${{ inputs.title }}
    draft: ${{ inputs.draft }}
```

### 3.99 Fixed Issues Labeler ([`.github/workflows/fixed-issues-labeler.yml`](../.github/workflows/fixed-issues-labeler.yml))
Labels issues referenced by merged/closed pull requests with configurable resolution tags (`fixed`):

```yaml
- name: Label Fixed Issues
  uses: gh-bot/fix-labeler@82c1402f0c82ebadc301f508ab3f1f69184752d2 # v2.0.0
  with:
    token: ${{ secrets.GITHUB_TOKEN }}
    label: "fixed"
```

### 3.100 Playwright Test Failure Triage Bot ([`.github/workflows/playwright-test-failure-triage-bot.yml`](../.github/workflows/playwright-test-failure-triage-bot.yml))
Analyzes failed Playwright JSON test execution reports using Gemini Flash Lite and comments root-cause explanations on pull requests:

```yaml
- name: Run Test Failure Triage Bot
  uses: AhmedHoussou/action-test-failure-triage@e0d3f0498d8518bf8a7da1356005b09e7109ed55 # v1
  with:
    github-token: ${{ secrets.GITHUB_TOKEN }}
    gemini-api-key: ${{ secrets.GEMINI_API_KEY }}
    report-path: ${{ inputs.report_path }}
```

### 3.101 Git as GitHub Actions Bot ([`.github/workflows/git-as-github-actions-bot.yml`](../.github/workflows/git-as-github-actions-bot.yml))
Sets Git committer identity to `github-actions[bot]` at local, global, or system configuration levels:

```yaml
- name: Set Git Config
  uses: Lucky3028/git-as-gha@48a4d96a17acfb1f4f54604785693b1f03ba1524 # v1.0.1
  with:
    config-level: "local"
```

### 3.102 Bot Check Action ([`.github/workflows/bot-check-action.yml`](../.github/workflows/bot-check-action.yml))
Verifies contributor authenticity on newly opened issues and pull requests to filter automated bot spam and apply verification tags:

```yaml
- name: Run Bot Check
  uses: dohyeon5626/bot-check-action@4f0b434cd4999aa880bd4ed4855105a1c9cefba5 # v1.1
  with:
    comment-account-token: ${{ secrets.GITHUB_TOKEN }}
    personal-access-token: ${{ secrets.PAT_VERIFICATION_TOKEN }}
    auto-close: "false"
    verification-timeout: "5"
```

### 3.103 Setup GitHub App as Bot ([`.github/workflows/setup-github-app-as-bot.yml`](../.github/workflows/setup-github-app-as-bot.yml))
Generates short-lived scoped installation tokens and configures Git author credentials for custom GitHub Apps:

```yaml
- name: Configure GitHub App as Bot
  uses: SimonMarquis/setup-github-app-as-bot@a778f68e0790a7d0dbebc9fbc2187048026b1a15 # v1
  with:
    client-id: ${{ secrets.BOT_APP_CLIENT_ID }}
    private-key: ${{ secrets.BOT_APP_PRIVATE_KEY }}
    gh-auth-login: "false"
    gh-auth-setup-git: "false"
    set-git-user: "true"
```

### 3.104 AutoHeal-CI Multi-Agent Self-Healing ([`.github/workflows/autoheal-ci.yml`](../.github/workflows/autoheal-ci.yml))
Autonomous multi-agent CI/CD self-healing with AST-aware slicing, sandbox test reproduction, and patch generation:

```yaml
- name: Run AutoHeal Engine
  uses: nolekek/AutoHeal-CI@eafa410862f761d5a8f96ea946d07c9d0d7f33d7 # v1.3.0
  with:
    api_key: ${{ secrets.OPENAI_API_KEY }}
    model: "gpt-4o"
    provider: "openai"
    github_token: ${{ secrets.GITHUB_TOKEN }}
    test_command: ${{ inputs.test_command }}
    max_rounds: "1"
    create_pr: "false"
```

### 3.105 Pull Request Code Review Bot ([`.github/workflows/pull-request-code-review-bot.yml`](../.github/workflows/pull-request-code-review-bot.yml))
Automates comprehensive code reviews on PR diffs with LLM-backed analysis and constructive suggestions:

```yaml
- name: Run Review Bot
  uses: kakaotech-25/Hackathon-PR-Review@17f9b3fe3a8b5333c1828e902276897cdeae8e8b # v1
  with:
    github-token: ${{ secrets.GITHUB_TOKEN }}
    api-key: ${{ secrets.OPENAI_API_KEY }}
```

### 3.106 Config Git Actions Bot ([`.github/workflows/config-git-actions-bot.yml`](../.github/workflows/config-git-actions-bot.yml))
Quickly configures Git global committer identity for CI workflows using standard GitHub Actions bot credentials:

```yaml
- name: Configure Git Actions Bot Committer
  uses: drengskapur/gitbot-config@00aecab0a790b146951f9e0c48f564eaf26a9df6 # v1.1.2
```

### 3.107 Add Reviewers to GitHub PR ([`.github/workflows/add-reviewers.yml`](../.github/workflows/add-reviewers.yml))
Automatically assigns reviewers (`beer-sakthai`) to pull requests with self-author omission and configurable re-request rules:

```yaml
- name: Add Reviewers
  if: github.event_name == 'pull_request' && github.event.pull_request.head.repo.full_name == github.repository && github.event.pull_request.user.login != 'beer-sakthai'
  uses: crxqhuinvaiuoznzedkh/actions-add-reviewers@31c8c487b1642f4b7cad9556bf9b759882b57914 # v1.1.0
  with:
    token: ${{ secrets.GITHUB_TOKEN }}
    reviewers: "beer-sakthai"
    omit-reviewer: "true"
    re-request-when-changes-requested: "true"
    re-request-when-approved: "false"
```

### 3.108 Dependency Review ([`.github/workflows/dependency-review.yml`](../.github/workflows/dependency-review.yml))
Scans dependency manifest changes in pull requests and blocks newly introduced high/critical vulnerabilities:

```yaml
- name: Review dependencies
  uses: actions/dependency-review-action@bbc44d14a204704ccc493733616cd1e93a0321ec # v5.0.1
  with:
    fail-on-severity: high
    allow-ghsas: GHSA-fc5q-39xc-vjpf
    comment-summary-in-pr: on-failure
```

### 3.109 npm Audit Action ([`.github/workflows/npm-audit.yml`](../.github/workflows/npm-audit.yml))
Audits npm dependencies in `apps/sak_agent_dashboard` with GHSA exclusion (`GHSA-fc5q-39xc-vjpf`) and Markdown pull request comment reporting:

```yaml
- name: Run npm audit action
  uses: oke-py/npm-audit-action@da53d502b06a0bc95f9ce3c0ebab0c4c713fae4a # v5.5.2
  with:
    github_token: ${{ secrets.GITHUB_TOKEN }}
    working_directory: "apps/sak_agent_dashboard"
    audit_level: "high"
    production_flag: "true"
    ignore_ghsas: "GHSA-fc5q-39xc-vjpf"
    create_issues: "false"
    create_pr_comments: "true"
    resolve_pr_comments: "true"
    report_format: "markdown"
    fail_on_vulnerabilities: "true"
```

### 3.110 GitHub Code Review Assistant ([`.github/workflows/github-code-review-assistant.yml`](../.github/workflows/github-code-review-assistant.yml))
Static analysis on pull requests to detect security issues, debug code, and quality anti-patterns across JS/TS/HTML/CSS/C# with inline comments and PR summaries:

```yaml
- name: Run GitHub Code Review Assistant
  uses: mlaplante/githubprreviewhelperextension@84c713e117ecfb6fa835075bf23f5dc48d6d657b # v1.4.0
  with:
    github-token: ${{ secrets.GITHUB_TOKEN }}
    fail-on-critical: 'false'
    severity-threshold: 'info'
    label-on-critical: ''
```

### 3.111 Playwright CI Debugger ([`.github/workflows/playwright-ci-debugger.yml`](../.github/workflows/playwright-ci-debugger.yml))
Debugs Playwright CI test failures with automated AI root-cause summaries, unified test artifacts, and shareable reports:

```yaml
- name: Debug Playwright CI
  uses: sentinelqa-dev/playwright-ci-debugger@bab033ef5aa646071e0f6bae2a9ca927e14ddbf8 # v1.2.0
  if: always()
  with:
    fail-on-missing-json: "false"
    playwright-json-path: "test-results/report.json"
    playwright-report-dir: "playwright-report"
    test-results-dir: "test-results"
```

### 3.112 Artifact Attestations ([`.github/workflows/attest-build-provenance.yml`](../.github/workflows/attest-build-provenance.yml) & [`.github/workflows/reusable-artifact-attestation.yml`](../.github/workflows/reusable-artifact-attestation.yml))
Generates cryptographically signed Sigstore build provenance, SBOM, and custom predicate attestations for workflow artifacts (`.whl`, `.tar.gz`) using GitHub's native Sigstore OIDC integration, verifiable via `gh attestation verify`:

```yaml
- name: Generate build provenance attestation
  uses: actions/attest@1e69f48acb82d1966a394da916b4c1698aa569d6 # v4.2.2
  with:
    subject-path: 'dist/*'
```

### 3.113 Reviewdog Code Suggestions ([`.github/workflows/reviewdog-suggester.yml`](../.github/workflows/reviewdog-suggester.yml))
Generates multi-line GitHub code suggestions on pull requests based on automated code formatting and linter diffs:

```yaml
- name: Suggest code changes with reviewdog
  uses: reviewdog/action-suggester@fd22a83b1ebc13fd8aee5d57b06793fce6f20fb9 # v1.27.1
  with:
    github_token: ${{ secrets.GITHUB_TOKEN }}
    tool_name: ruff-format
    filter_mode: added
    fail_level: none
```

### 3.114 Actionlint Workflow Review ([`.github/workflows/actionlint-review.yml`](../.github/workflows/actionlint-review.yml))
Automated workflow static analysis with inline PR review comments and annotations on modified GitHub Actions workflow files:

```yaml
- name: Run actionlint with reviewdog
  uses: reviewdog/action-actionlint@ae857e78c1b42b3d0a49637181b09d3d56d402b4 # v1.84.1
  with:
    github_token: ${{ secrets.GITHUB_TOKEN }}
    reporter: github-pr-review
    level: warning
    filter_mode: added
    fail_level: none
```

### 3.115 Misspell Code Review ([`.github/workflows/misspell-review.yml`](../.github/workflows/misspell-review.yml))
Automated spell-checking across codebase files and documentation with inline PR review comments and suggestions:

```yaml
- name: Run misspell with reviewdog
  uses: reviewdog/action-misspell@c846b6b0996029d2d39540c8ffebebbd957072db # v1.31.0
  with:
    github_token: ${{ secrets.GITHUB_TOKEN }}
    reporter: github-pr-review
    level: warning
    locale: "US"
    filter_mode: added
    fail_level: none
    exclude: "./.git/*,./.venv/*,./uv.lock,./apps/sak_agent_dashboard/package-lock.json"
```

### 3.116 Anchore SBOM Action ([`.github/workflows/anchore-sbom.yml`](../.github/workflows/anchore-sbom.yml))
Generates comprehensive Software Bill of Materials (SBOM) in standard SPDX JSON format using Syft, with automated artifact upload:

```yaml
- name: Anchore SBOM Action
  uses: anchore/sbom-action@66cbf4bc1f1c0d2edc94016e65bc221b6bb0ad6c # v0.24.3
  with:
    path: "."
    format: "spdx-json"
    output-file: "sbom.spdx.json"
    upload-artifact: "true"
    artifact-name: "anchore-spdx-sbom"
```

### 3.117 Setup Agent Skills Action ([`.github/workflows/setup-agent-skills.yml`](../.github/workflows/setup-agent-skills.yml))
Installs and configures curated agent skills for GitHub Copilot and Claude Code using the `gh skill` CLI with integrity verification:

```yaml
- name: Setup Agent Skills
  uses: devantler-tech/setup-agent-skills-action@aaf3bf62f137e3157e38fa8c44bb0fe6427a74ff # v1.0.1
  with:
    skills: ${{ inputs.skills || 'github/awesome-copilot git-commit@8fbf6c4a798df51d1d1d8fd37a1aa7e94203109c' }}
    agents: ${{ inputs.agents || 'github-copilot' }}
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.118 Setup GitHub Copilot CLI Action ([`.github/workflows/copilot-cli.yml`](../.github/workflows/copilot-cli.yml))
Downloads and installs the official GitHub Copilot CLI executable on runner environments for automated agent workflows:

```yaml
- name: Setup GitHub Copilot CLI
  uses: mvkaran/setup-copilot-cli@d05a47209e6b3185c9c55702bef49f28e6eebef7 # v1
  with:
    version: ${{ inputs.version || 'latest' }}
```

### 3.119 GitHub Copilot CLI Action ([`.github/workflows/copilot-cli.yml`](../.github/workflows/copilot-cli.yml))
Executes natural-language prompt instructions against GitHub Copilot CLI, captures logs, and archives session transcripts:

```yaml
- name: Execute Copilot CLI
  uses: austenstone/copilot-cli@5a9fbe56fd6cdb5e50d329fd87c751748cf5182f # v4.0
  with:
    prompt: ${{ inputs.prompt || 'explain how GitHub Actions workflow concurrency works' }}
    copilot-token: ${{ secrets.GITHUB_TOKEN }}
    repo-token: ${{ secrets.GITHUB_TOKEN }}
    fail-on-error: "false"
    upload-artifact: "true"
```

### 3.120 CI Doctor Action ([`.github/workflows/ci-doctor.yml`](../.github/workflows/ci-doctor.yml))
Audits repository GitHub Actions workflows for waste, cost inefficiency, and security anti-patterns, generating job summary metrics:

```yaml
- name: Run CI Doctor
  uses: depmedicdev-byte/ci-doctor@131c2c50a4487787b4f6ceb3eb3b409198be5b7c # v0.5.0
  with:
    directory: ${{ inputs.directory || '.' }}
    fail-on: ${{ inputs.fail_on || 'never' }}
    comment: "false"
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.121 Workflow Doctor Action ([`.github/workflows/workflow-doctor.yml`](../.github/workflows/workflow-doctor.yml))
Audits repository GitHub Actions workflows for security, reliability, cost, and maintainability issues, generating JSON reports and job summaries:

```yaml
- name: Run Workflow Doctor
  uses: iamarunbrahma/workflow-doctor@c7d9497acff1acb398ed1da76add1cc92536afd2 # v1.0.0
  with:
    fail-on: ${{ inputs.fail_on || 'never' }}
    annotate: "true"
    summary: "true"
    output-json: ${{ inputs.output_json || 'true' }}
```

### 3.122 Agent Skills Doctor Action ([`.github/workflows/agent-skills-doctor.yml`](../.github/workflows/agent-skills-doctor.yml))
Runs zero-dependency health checks, linting, and token budgeting across AI agent skills directories:

```yaml
- name: Run agent-skills-doctor
  uses: ravi-arnan/agent-skills-doctor@bfe08bdbe5ff00ded2a3d8f4afdab47282319826 # v1.2.0
  continue-on-error: true
  with:
    project: ${{ inputs.project || '.' }}
    no-global: ${{ inputs.no_global || 'true' }}
```

### 3.123 Auto Close Fixed Issues Action ([`.github/workflows/auto-close-fixed-issues.yml`](../.github/workflows/auto-close-fixed-issues.yml))
Automatically closes issues fixed in pull requests targeting non-default branches with customized closing comments:

```yaml
- name: Auto Close Fixed Issues
  uses: wow-actions/auto-close-fixed-issues@d87a73261d3881451f5b35a80cfe0eaed3e95931 # v1.1.0
  with:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
    comment: ${{ inputs.comment || 'This issue was closed by #{{ pr }}.' }}
```

### 3.124 npm Audit Fix Action ([`.github/workflows/npm-audit-fix.yml`](../.github/workflows/npm-audit-fix.yml))
Runs automated vulnerability remediation via `npm audit fix` and opens a pull request with the updated lockfile:

```yaml
- name: Apply audit fixes
  working-directory: ${{ inputs.working_dir || 'apps/sak_agent_dashboard' }}
  run: npm audit fix

- name: Open pull request with fixes
  uses: peter-evans/create-pull-request@3ffccacd46053766916f087ce41d627c0b8cf2d1 # v8.1.3
  with:
    token: ${{ secrets.GITHUB_TOKEN }}
    branch: npm-audit-fix
    delete-branch: true
    title: "chore(deps): apply npm audit fixes"
    commit-message: "chore(deps): apply npm audit fixes"
    add-paths: |
      apps/sak_agent_dashboard/package.json
      apps/sak_agent_dashboard/package-lock.json
```

### 3.125 Clean Engine Action ([`.github/workflows/clean-engine.yml`](../.github/workflows/clean-engine.yml))
Executes automated issue fixes, draft PR generation, and PR typo checking:

```yaml
- name: Clean — Automated Draft PR & Fix Engine
  uses: houselearning/Clean@837a968808c96d6c317449b7e9e2bc75af4e5832 # 1.0.0
  with:
    mode: ${{ inputs.mode || 'typo-check' }}
    base-branch: ${{ inputs.base_branch || 'main' }}
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.126 Dependabot Risk Report Action ([`.github/workflows/dependabot-risk-report.yml`](../.github/workflows/dependabot-risk-report.yml))
Analyzes release notes and changelogs to evaluate real breaking and security risk for dependency updates:

```yaml
- name: Run Dependabot Risk Report
  uses: DigiCatalyst-Systems/dependabot-risk@b52f928fe6f146f7aa29d5c820d7cd1cc57ece41 # v1.2.1
  with:
    github-token: ${{ secrets.GITHUB_TOKEN }}
    ecosystem: ${{ inputs.ecosystem || 'auto' }}
    post-comment: "true"
    fail-on: ${{ inputs.fail_on || 'none' }}
```

### 3.127 PR-Agent Pro AI Reviewer Action ([`.github/workflows/ai-pr-reviewer.yml`](../.github/workflows/ai-pr-reviewer.yml))
Performs automated AI-driven pull request reviews, security leak auditing, and one-click diff suggestions:

```yaml
- name: PR-Agent Pro — Automated AI PR Reviewer & Security Auditor
  uses: meanusarcanus/ai-pr-reviewer-action@9a2e09833376f54db095b71ca638d2204485c31a # v1.0.0
  with:
    github_token: ${{ secrets.GITHUB_TOKEN }}
    openai_api_key: ${{ secrets.OPENAI_API_KEY }}
    model: ${{ inputs.model || 'gpt-4o-mini' }}
    fail_on_security_risk: ${{ inputs.fail_on_security_risk || 'false' }}
```

### 3.128 Dependencies Autoupdate Action ([`.github/workflows/dependencies-autoupdate.yml`](../.github/workflows/dependencies-autoupdate.yml))
Language-agnostic dependency updater that updates lockfiles, runs checks, and creates automated pull requests:

```yaml
- name: Dependencies Autoupdate with Custom branch and fixes
  uses: mtl1979/dependencies-autoupdate@7230f7c4e5c186601a03e3e9f8d7ad16c6b4e122 # v1.2.3
  env:
    UPDATE_COMMAND: ${{ inputs.update_command || 'uv lock --upgrade' }}
  with:
    token: ${{ secrets.GITHUB_TOKEN }}
    update-command: scripts/autoupdate-dependencies.sh
    pr-branch: main
```

### 3.129 Multi-Linter Action ([`.github/workflows/multi-lint-action.yml`](../.github/workflows/multi-lint-action.yml))
Runs multi-language linters across codebases with optional automated code style fixes:

```yaml
- name: Linting Action
  uses: ryanclark/lint-action@316d8bd29e28a292657682f6c6e45ca1dab41496 # v1.15.0
  with:
    github_token: ${{ secrets.GITHUB_TOKEN }}
    continue_on_error: "true"
    auto_fix: ${{ inputs.auto_fix || 'false' }}
    black: "false"
    flake8: "false"
    mypy: "true"
    mypy_command_prefix: "uv run"
    mypy_dir: "."
    mypy_args: "personas/sakthai"
```

### 3.130 GitHub Multi Deployments Action ([`.github/workflows/reusable-deployment.yml`](../.github/workflows/reusable-deployment.yml) & [`.github/workflows/reusable-pr-deploy.yml`](../.github/workflows/reusable-pr-deploy.yml))
Manages multi-environment deployment states, auto-inactivation of historical deployments, and transient PR preview lifecycles:

```yaml
- name: Manage Multi Deployments
  uses: maxgfr/github-multi-deployments@ed720d528c8e44c33cca444d1b5375a866ec724c # v1.8.11
  with:
    step: ${{ inputs.step || 'start' }}
    token: ${{ secrets.GITHUB_TOKEN }}
    env: ${{ inputs.environment || '["staging", "production"]' }}
    env_url: ${{ inputs.environment_url }}
    deployment_id: ${{ inputs.deployment_id }}
    status: ${{ inputs.status || 'success' }}
    desc: ${{ inputs.desc || 'Multi-target environment deployment' }}
```

### 3.131 Dependabot Lockfile Fixer ([`.github/workflows/dependabot-lockfile-fixer.yml`](../.github/workflows/dependabot-lockfile-fixer.yml))
Resolves lockfile merge conflicts on Dependabot PR branches by rebasing/merging the base branch, regenerating the package manager lockfile, committing, and pushing back to the PR branch:

```yaml
- name: Fix lockfiles
  uses: oleg-koval/dependabot-lockfile-fixer@c7002b60b8621ba70c11ec3ab793cc845c1b236d # v1.0.1
  with:
    github_token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.132 Docker Build Cloud & Toolchain ([`.github/workflows/build.yml`](../.github/workflows/build.yml))
Coordinates multi-platform container building, Docker Hub authentication, and offloads builds to Docker Build Cloud with remote BuildKit endpoints:

```yaml
- name: Set up QEMU
  uses: docker/setup-qemu-action@99012661954931238ded8c8b007157a8430204e1 # v4.4.0

- name: Log in to Docker Hub
  if: ${{ env.DOCKER_PAT != '' }}
  uses: docker/login-action@8aa5831fb8d48d8f76594c7ddde61ae58019f550 # v4.8.0
  with:
    username: ${{ vars.DOCKER_USER || 'sakthai001' }}
    password: ${{ secrets.DOCKER_PAT }}

- name: Set up Docker Buildx
  uses: docker/setup-buildx-action@f87e5991a6d7451dcb8d9637bfbc97413f497069 # v4.4.1
  with:
    driver: cloud
    endpoint: ${{ vars.DOCKER_BUILD_CLOUD_ENDPOINT || 'sakthai001/sak-family-agent' }}

- name: Extract metadata
  id: meta
  uses: docker/metadata-action@dc802804100637a589fabce1cb79ff13a1411302 # v6.2.0

- name: Build and push
  uses: docker/build-push-action@c3c9e263c25d99ce0380d002d59b67737d91b0dc # v7.4.0
```

### 3.133 Docker Repository Sync ([`.github/workflows/docker-sync-repos.yml`](../.github/workflows/docker-sync-repos.yml))
Synchronizes images and multi-architecture manifests across Docker Hub and container registries using Skopeo:

```yaml
- name: Sync Docker Repositories
  uses: cloudposse/github-action-sync-docker-repos@a1a04d57b75e6d64c978f02f777307ad03f6f605 # v0.0.1
  with:
    src: ${{ inputs.src || 'busybox:latest' }}
    dest: ${{ inputs.dest || 'docker.io/sakthai001/busybox-mirror' }}
    override-multi-arch: ${{ inputs.override_multi_arch || 'true' }}
```

### 3.134 PR Rules Checker ([`.github/workflows/pr-rules-checker.yml`](../.github/workflows/pr-rules-checker.yml))
Validates incoming pull requests against repository checklist rules written in markdown (`.github/pr-rules.md`):

```yaml
- name: Run PR Rules Checker
  uses: puntorigen/pr-rules@d76eb519333f3ff4983b52109cbef77030385c89 # v1.0.0
  with:
    github-token: ${{ secrets.GITHUB_TOKEN }}
    openai-api-key: ${{ secrets.OPENAI_API_KEY }}
    file-path: '.github/pr-rules.md'
```

### 3.135 Awesome Lint
Comprehensive multi-linter pipeline for repository quality assurance and formatting validation:

```yaml
- name: Run Awesome Lint
  uses: pipeline-components/awesome-lint@3a981738d96b661e6d4211cd149b534e88a63014 # v0.25.0
```

### 3.136 Actions AI
Enables AI model interaction and automated completions directly in GitHub Actions pipelines:

```yaml
- name: Run Actions AI
  uses: Pedro-Accarini/ActionsAI@d1c04accde6afc4af96818b956bd9772a0b71195 # v1.0.0
```

### 3.137 AI Issue and Comment Moderator ([`.github/workflows/ai-moderator.yml`](../.github/workflows/ai-moderator.yml))
Automatically inspects new issues and comments using GitHub Models, tagging spam and filtering noise:

```yaml
- name: Run AI Moderator
  uses: github/ai-moderator@637328ae48b46dcf7d38de34c2f7d6b21bb75755 # v1.0.0
  with:
    github-token: ${{ secrets.GITHUB_TOKEN }}
```

### 3.138 Contrast AI SmartFix
Generates automated remediation pull requests for identified security vulnerabilities:

```yaml
- name: Contrast AI SmartFix
  uses: Contrast-Security-OSS/contrast-ai-smartfix-action@7af6404d730fbc2d06c9882710497ac9321d5822 # v1.0.0
```

### 3.139 Microsoft Security DevOps ([`.github/workflows/microsoft-security-devops.yml`](../.github/workflows/microsoft-security-devops.yml))
Executes Microsoft Security DevOps static analysis tools and uploads findings to GitHub Advanced Security:

```yaml
- name: Run Microsoft Security DevOps
  uses: microsoft/security-devops-action@cf28f87c67770dbaa208cce3665fafc849f77507 # v1.12.1
  with:
    config: ''
```

---

## 4. Threat Modeling & Supply Chain Defense

1. **Tag Mutation Resistance:** Even if an upstream author re-tags or an attacker force-pushes a malicious payload to an existing release tag, the pinned 40-character SHA prevents execution of altered code.
2. **Least Privilege Enforcement:** Every workflow declares minimal permissions per job. No workflow uses repository-wide `write-all` permissions.
3. **Egress Network Policy:** StepSecurity Harden-Runner restricts runner DNS and IP outbound traffic, preventing token exfiltration.
4. **CI Invariant Guardrails:** The test suite in `tests/test_marketplace_actions.py` validates on every build that all action references match their approved commit SHAs and follow concurrency policies.
