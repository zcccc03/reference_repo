"""Mirror public default branches without checking out upstream files."""
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

HOST = "github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl"
OWNER = "zcccc03"
PROBE = os.getenv("PROBE") == "true"
KEYS = {k: os.environ.pop(k) for k in list(os.environ) if k.startswith("MIRROR_")}
os.environ["GIT_TERMINAL_PROMPT"] = "0"


def git(*args, cwd=None, ssh=None, timeout=600):
    env = os.environ.copy()
    if ssh:
        env["GIT_SSH_COMMAND"] = ssh
    return subprocess.check_output(["git", *args], cwd=cwd, env=env,
                                   text=True, timeout=timeout).strip()


def mirror(url, name):
    dest = f"git@github.com:{OWNER}/{name}.git"
    secret = KEYS["MIRROR_" + name.upper().replace("-", "_")]
    if not secret:
        raise RuntimeError("Missing deploy key")
    with tempfile.TemporaryDirectory() as tmp:
        key = Path(tmp, "key")
        key.touch(mode=0o600)
        key.write_text(secret.strip() + "\n")
        Path(tmp, "hosts").write_text(HOST + "\n")
        ssh = (f"ssh -F /dev/null -i {key} -o IdentitiesOnly=yes -o BatchMode=yes "
               f"-o StrictHostKeyChecking=yes -o UserKnownHostsFile={tmp}/hosts "
               "-o HostKeyAlgorithms=ssh-ed25519 -o ConnectTimeout=20")
        def remote():
            return git("ls-remote", "--exit-code", dest, ref,
                       cwd=tmp, ssh=ssh, timeout=60).split()[0]

        info = git("ls-remote", "--symref", url, "HEAD", cwd=tmp, timeout=60)
        match = re.fullmatch(r"ref: (refs/heads/\S+)\s+HEAD\s+([0-9a-f]{40})\s+HEAD", info)
        if not match:
            raise RuntimeError("Invalid upstream HEAD")
        ref, sha = match.groups()
        if remote() != sha:
            git("init", "-q", "--bare", "mirror.git", cwd=tmp)
            repo = Path(tmp, "mirror.git")
            git("fetch", "--no-tags", url, ref, cwd=repo)
            sha = git("rev-parse", "FETCH_HEAD", cwd=repo)
            git("push", dest, f"{sha}:{ref}", cwd=repo, ssh=ssh)
            if remote() != sha:
                raise RuntimeError("Mirror did not reach upstream commit")
        return sha


def sync():
    git("fetch", "--no-tags", "origin", "main")
    base = git("rev-parse", "FETCH_HEAD")
    if git("diff", "--name-only", "HEAD", base, "--", ".gitmodules", "sources.txt", ".github"):
        raise RuntimeError("Sync configuration changed. Start a new run on main")
    git("read-tree", base)
    failed = []
    urls = Path("sources.txt").read_text().splitlines()
    if len({Path(u).stem for u in urls}) != 10 or len(urls) != 10:
        raise RuntimeError("Expected ten upstreams")
    for url in urls:
        name = Path(url).stem
        try:
            if not re.fullmatch(r"https://(gitcode\.com/cann|github\.com/(sgl-project|vllm-project))/[a-z0-9-]+\.git", url):
                raise ValueError("Unexpected source")
            target = git("config", "-f", ".gitmodules", f"submodule.{name}.url")
            if target != f"https://github.com/{OWNER}/{name}.git":
                raise ValueError("Unexpected submodule URL")
            sha = mirror(url, name)
            git("update-index", "--cacheinfo", f"160000,{sha},{name}")
            print(name, sha)
        except Exception as exc:
            failed.append(name)
            print(f"::warning::{name}: {exc}")
    tree = git("write-tree")
    if tree != git("rev-parse", base + "^{tree}"):
        commit = git("-c", "user.name=github-actions[bot]", "-c",
            "user.email=41898282+github-actions[bot]@users.noreply.github.com",
            "commit-tree", tree, "-p", base, "-m", "Sync Harness mirrors")
        git("push", "origin", commit + ":refs/heads/main")
    elif PROBE:
        git("push", "--dry-run", "origin", base + ":refs/heads/main")
    if failed:
        raise RuntimeError("Failed mirrors: " + ", ".join(failed))


if __name__ == "__main__":
    for attempt in range(1, 5):
        print(f"Attempt {attempt}/4")
        try:
            if PROBE and attempt == 1:
                raise RuntimeError("Simulated transient failure")
            sync()
            print("Verified all ten mirrors and parent pointers")
            break
        except Exception as exc:
            if attempt == 4:
                raise
            delay = 5 if PROBE and attempt == 1 else 1800
            print(f"::warning::{exc}. Retrying in {delay} seconds")
            time.sleep(delay)
