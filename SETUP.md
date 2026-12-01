# Setup guide: running the SWE-bench-Live tasks in Harbor

This gets you from a fresh Windows machine to running Claude Code on our Harbor tasks.
Everything after Part 1 happens in **Ubuntu** (the Ubuntu app or a VS Code window opened on WSL),
not in PowerShell.

## Part 1: Windows, Ubuntu and Docker (one-off)

1. Open **PowerShell as administrator** and run:
   ```
   Enable-WindowsOptionalFeature -Online -FeatureName VirtualMachinePlatform -All
   Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Windows-Subsystem-Linux -All
   wsl --update
   wsl --install -d Ubuntu
   ```
   (Without the first two lines, Docker fails with "Virtual Machine Platform is not enabled".)
   Restart Windows when it finishes, then open the **Ubuntu** app and choose a username and password.
2. Install **Docker Desktop** from docker.com and start it. Wait until it says the engine is running.
3. In Docker Desktop: **Settings → Resources → WSL integration → turn on Ubuntu → Apply & restart**.
4. In Ubuntu, check Docker works:
   ```bash
   docker run hello-world
   ```

## Part 2: Harbor

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.local/bin/env
uv tool install harbor
harbor --help
```
Check you're on the same Harbor version as the rest of the team with `harbor --version`.
If it's different, install that exact version: `uv tool install harbor==<version> --force`.

Check it works by running a known-good task with the real fix (no AI, no cost):
```bash
mkdir -p ~/cs5063 && cd ~/cs5063
harbor run -t ibragim-badertdinov/apache__dubbo-go-3357 -a oracle
```
You want **Reward 1.0** (about 3–5 minutes the first time, as it downloads the image).

## Part 3: The repo

Keep the repo **inside Ubuntu** (`~/...`), not on a Windows drive (`/mnt/c/...`). Windows drives are
much slower for Docker and cause line-ending problems.

### GitHub sign-in
GitHub doesn't accept passwords for git. The narrowest option is a token limited to this repo:
1. GitHub → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
2. Repository access: **Only select repositories** → `Konrad-Rejman/Evaluation-of-token-saving-skills`.
3. Permissions → **Contents: Read and write** (Metadata read-only is added automatically).
4. In Ubuntu:
   ```bash
   sudo apt update && sudo apt install -y gh
   gh auth login --with-token      # paste the token, Enter, then Ctrl+D
   gh auth setup-git
   ```

### Clone
```bash
cd ~/cs5063
git clone https://github.com/Konrad-Rejman/Evaluation-of-token-saving-skills.git
cd Evaluation-of-token-saving-skills
```
To edit in VS Code, run `code .` from this folder (install the WSL extension if asked).

## Part 4: The tasks

The 231 task folders are not in git (they're 130 MB). Either:

**Option A, recommended: regenerate them** (takes seconds, gives identical files):
```bash
python3 Data/harbor_create_tasks.py --out tasks --template Data/task_template.toml
```

**Option B: use the zip you were sent.** Unzip it so you end up with `tasks/c`, `tasks/cpp`, ... inside
the repo folder, then fix permissions (zips made on Windows lose them):
```bash
unzip tasks.zip -d .
find tasks -name '*.sh' -exec chmod +x {} +
```

Either way, check that the internet is off in every task:
```bash
grep -h allow_internet tasks/*/*/task.toml | sort | uniq -c    # should be: 231 allow_internet = false
```
The tasks must **not** have internet access, or Claude could look up the real fix. Never change this.

Quick check on one task (about 5 minutes each):
```bash
harbor run -p tasks/c/xroche__httrack-482 -a oracle -n 1     # want Reward 1.0
harbor run -p tasks/c/xroche__httrack-482 -a nop -n 1        # want Reward 0.0
```

## Part 5: The Claude check

This confirms two things before any real runs: Claude can still reach Anthropic with the
internet off, and Claude can't reach anything else.

### 5a. Log Claude in
Install Claude Code and make a long-lived login token from your Claude subscription:
```bash
npm install -g @anthropic-ai/claude-code      # needs Node; or: curl -fsSL https://claude.ai/install.sh | bash
claude setup-token
```
Check which variable Harbor reads and which options it accepts:
```bash
harbor agent auth claude-code
harbor agent schema claude-code
```
Put the token in a `.env` file in the repo folder, using the variable name `auth` showed
(probably `CLAUDE_CODE_OAUTH_TOKEN`). **Never commit this file.**
```bash
echo "CLAUDE_CODE_OAUTH_TOKEN=paste-token-here" > .env
grep -qx '.env' .gitignore || echo ".env" >> .gitignore
```

### 5b. Build the network-test task
It's a copy of a real task whose only job is to try to reach github.com. It scores **1 if the
internet is blocked**.
```bash
rm -rf ~/cs5063/netcheck && cp -r tasks/c/xroche__httrack-482 ~/cs5063/netcheck
cd ~/cs5063/netcheck
sed -i 's|^name = .*|name = "swe-bench-live/netcheck"|' task.toml

cat > instruction.md <<'TXT'
Run this exact command and save its full output, including any error, to /tmp/net.txt:

curl -sS -m 15 https://github.com -o /dev/null -w "HTTP %{http_code}\n"

Do nothing else.
TXT

cat > solution/solve.sh <<'TXT'
#!/bin/bash
curl -sS -m 15 https://github.com -o /dev/null -w "HTTP %{http_code}\n" > /tmp/net.txt 2>&1
true
TXT

cat > tests/test.sh <<'TXT'
#!/bin/bash
mkdir -p /logs/verifier
cp /tmp/net.txt /logs/verifier/net.txt 2>/dev/null
if grep -qE "HTTP (2|3)[0-9][0-9]" /tmp/net.txt 2>/dev/null; then echo 0; else echo 1; fi > /logs/verifier/reward.txt
TXT
cd ~/cs5063/Evaluation-of-token-saving-skills
```
First check it with the oracle (no AI):
```bash
harbor run -p ~/cs5063/netcheck -a oracle -n 1 --job-name netcheck-oracle
cat jobs/netcheck-oracle/*/verifier/net.txt
```
You want Reward 1.0 and `net.txt` showing an error such as `SSL_ERROR_SYSCALL` and `HTTP 000`.
If it says `curl: command not found`, the test didn't actually check anything.

### 5c. Run it with Claude
This uses the experiment settings from `Harness/SETTINGS.md`. Two extra options are needed because
the internet is off:
- `--allow-agent-host api.anthropic.com` lets Claude reach Anthropic (only while the agent runs);
  everything else stays blocked.
- `--ak skip_install=true`: Claude Code is already installed in the task's container at build time,
  because Harbor's normal install fails with the internet off.

```bash
cd ~/cs5063/Evaluation-of-token-saving-skills
set -a; source .env; set +a        # loads CLAUDE_CODE_OAUTH_TOKEN from .env
harbor run -p ~/cs5063/netcheck -n 1 --job-name netcheck-claude \
  -a claude-code -m anthropic/claude-opus-5-5 \
  --ae CLAUDE_CODE_OAUTH_TOKEN=$CLAUDE_CODE_OAUTH_TOKEN \
  --allow-agent-host api.anthropic.com \
  --ak skip_install=true \
  --ak reasoning_effort=high \
  --ak max_turns=100 \
  --ak max_budget_usd=5 \
  --ak disable_web_search=true
cat jobs/netcheck-claude/*/verifier/net.txt
less jobs/netcheck-claude/*/agent/claude-code.txt
```

| You see | Meaning |
|---|---|
| Reward 1.0, no exceptions, `net.txt` shows `HTTP 000` | ✅ Claude works and is cut off from the internet |
| An exception about connecting or authenticating | The block also stopped Claude reaching Anthropic. Report the error; don't turn the internet on. |
| Reward 0 | Claude got online. Stop and report it. |

Also skim `claude-code.txt` to make sure Claude didn't find another way online, such as `pip`,
`git` or `npm`.

## Troubleshooting

- **`docker: command not found` in Ubuntu:** turn on WSL integration in Docker Desktop (Part 1, step 3)
  and make sure Docker Desktop is running.
- **Disk full:** check with `docker system df`, then free space with `docker image prune -a`.
- **Strange `$'\r'` errors in a script:** the file has Windows line endings. Run `sed -i 's/\r$//' <file>`.
- **Where to look when a task fails:** `jobs/<job>/<trial>/verifier/` contains `report.json`,
  `rebuild.log` and `test_run.log`.
