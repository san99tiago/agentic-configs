#!/usr/bin/env python3
"""Refresh the AWS credentials stored by the Obsidian "Remotely Save" plugin.

Reads AWS credentials from the environment (or from an AWS CLI profile) and writes
them into the S3 settings of the plugin, for one or many vaults. Secrets are never
printed: the access key ID is masked and the secret key is shown only as a length.

Standard library only. Run with --help for usage.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

APP = "obsidian-aws-refresh-credentials"
PLUGIN_ID = "remotely-save"
VAULTS_ENV = "OBSIDIAN_AWS_REFRESH_VAULTS"
README_TEXT = (
    "The file contains sensitive info, so DO NOT take screenshot of, copy, or share it "
    "to anyone! It's also generated automatically, so do not edit it manually."
)
KEEP_BACKUPS = 5


# ----------------------------------------------------------------------------- paths
def config_file() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / APP / "vaults.txt"


def backup_dir() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / APP / "backups"


def read_vault_file(path: Path) -> list[str]:
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def resolve_vaults(args) -> tuple[list[Path], str]:
    """Precedence: --vault flags, then the env var, then the vaults file."""
    if args.vault:
        raw, source = args.vault, "--vault"
    elif os.environ.get(VAULTS_ENV):
        raw = [p for p in os.environ[VAULTS_ENV].split(os.pathsep) if p.strip()]
        source = f"${VAULTS_ENV}"
    else:
        raw, source = read_vault_file(Path(args.vaults_file)), str(args.vaults_file)
    seen, vaults = set(), []
    for item in raw:
        p = Path(os.path.expandvars(item.strip())).expanduser().resolve()
        if p not in seen:
            seen.add(p)
            vaults.append(p)
    return vaults, source


def add_vaults(path: Path, new: list[str]) -> None:
    existing = read_vault_file(path)
    known = {str(Path(e).expanduser().resolve()) for e in existing}
    path.parent.mkdir(parents=True, exist_ok=True)
    header = "" if path.exists() else (
        "# Obsidian vaults whose Remotely Save S3 credentials get refreshed.\n"
        "# One vault root per line. Lines starting with # are ignored.\n"
    )
    with path.open("a", encoding="utf-8") as fh:
        fh.write(header)
        for item in new:
            p = Path(item).expanduser().resolve()
            if not (p / ".obsidian").is_dir():
                print(f"  WARN  {p} has no .obsidian folder (added anyway)")
            if str(p) in known:
                print(f"  SKIP  already listed: {p}")
                continue
            fh.write(f"{p}\n")
            known.add(str(p))
            print(f"  ADDED {p}")
    print(f"Vaults file: {path}")


# ----------------------------------------------------------------------------- masking
def mask_key_id(value: str) -> str:
    if not value:
        return "(empty)"
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:4]}{'*' * (len(value) - 8)}{value[-4:]}"


def mask_secret(value: str) -> str:
    return f"(hidden, {len(value)} chars)" if value else "(empty)"


# ----------------------------------------------------------------------------- credentials
def credentials_from_env() -> dict | None:
    key = os.environ.get("AWS_ACCESS_KEY_ID", "").strip()
    secret = os.environ.get("AWS_SECRET_ACCESS_KEY", "").strip()
    if not key or not secret:
        return None
    return {
        "key": key,
        "secret": secret,
        "token": os.environ.get("AWS_SESSION_TOKEN", "").strip(),
        "source": "environment variables",
    }


def credentials_from_profile(profile: str) -> dict:
    if not shutil.which("aws"):
        sys.exit("ERROR: --profile needs the AWS CLI v2 (aws) on PATH.")
    proc = subprocess.run(
        ["aws", "configure", "export-credentials", "--profile", profile, "--format", "process"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        # stderr of this command never contains secrets
        sys.exit(f"ERROR: could not export credentials for profile '{profile}': {proc.stderr.strip()}")
    data = json.loads(proc.stdout)
    return {
        "key": data["AccessKeyId"],
        "secret": data["SecretAccessKey"],
        "token": data.get("SessionToken") or "",
        "source": f"AWS CLI profile '{profile}'",
    }


# ----------------------------------------------------------------------------- plugin data
def decode_settings(raw: dict) -> tuple[dict, bool]:
    """Returns (settings, obfuscated). Obfuscated = reversed unpadded base64url JSON in 'd'."""
    if isinstance(raw.get("d"), str) and "s3" not in raw:
        blob = raw["d"][::-1]
        blob += "=" * (-len(blob) % 4)
        return json.loads(base64.urlsafe_b64decode(blob).decode("utf-8")), True
    return raw, False


def encode_settings(settings: dict, obfuscated: bool) -> str:
    if not obfuscated:
        return json.dumps(settings, indent=2, ensure_ascii=False)
    # the plugin uses JSON.stringify (compact) before encoding
    compact = json.dumps(settings, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    blob = base64.urlsafe_b64encode(compact).decode("ascii").rstrip("=")[::-1]
    return json.dumps({"readme": README_TEXT, "d": blob}, indent=2, ensure_ascii=False)


def plugin_supports_session_token(plugin_dir: Path) -> bool:
    main_js = plugin_dir / "main.js"
    try:
        return "s3SessionToken" in main_js.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False


def make_backup(data_file: Path, vault: Path) -> Path:
    dest = backup_dir()
    dest.mkdir(parents=True, exist_ok=True)
    os.chmod(dest, 0o700)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    target = dest / f"{vault.name}--{stamp}--data.json"
    shutil.copy2(data_file, target)
    os.chmod(target, 0o600)
    old = sorted(dest.glob(f"{vault.name}--*--data.json"))
    for stale in old[:-KEEP_BACKUPS]:
        stale.unlink()
    return target


def atomic_write(path: Path, text: str) -> None:
    mode = path.stat().st_mode & 0o777
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".data.json.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


# ----------------------------------------------------------------------------- Obsidian
def obsidian_running() -> bool:
    try:
        if platform.system() == "Windows":
            out = subprocess.run(["tasklist"], capture_output=True, text=True).stdout
            return "Obsidian.exe" in out
        name = "Obsidian" if platform.system() == "Darwin" else "obsidian"
        return subprocess.run(["pgrep", "-x", name], capture_output=True).returncode == 0
    except OSError:
        return False


def quit_obsidian() -> bool:
    if platform.system() != "Darwin":
        return False
    subprocess.run(["osascript", "-e", 'tell application "Obsidian" to quit'], capture_output=True)
    for _ in range(40):
        if not obsidian_running():
            return True
        time.sleep(0.25)
    return False


def open_obsidian() -> None:
    if platform.system() == "Darwin":
        subprocess.run(["open", "-a", "Obsidian"], capture_output=True)


# ----------------------------------------------------------------------------- verify
def verify_bucket(creds: dict, s3: dict) -> str:
    bucket = s3.get("s3BucketName") or ""
    if not shutil.which("aws"):
        return "skipped (AWS CLI not found)"
    if not bucket:
        return "skipped (no bucket configured in the plugin)"
    env = {k: v for k, v in os.environ.items() if not k.startswith("AWS_")}
    env.update({"AWS_ACCESS_KEY_ID": creds["key"], "AWS_SECRET_ACCESS_KEY": creds["secret"]})
    if creds["token"]:
        env["AWS_SESSION_TOKEN"] = creds["token"]
    region = s3.get("s3Region") or "us-east-1"
    cmd = ["aws", "s3api", "head-bucket", "--bucket", bucket, "--region", region]
    endpoint = (s3.get("s3Endpoint") or "").strip()
    if endpoint and "amazonaws.com" not in endpoint:
        cmd += ["--endpoint-url", endpoint if "://" in endpoint else f"https://{endpoint}"]
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if proc.returncode == 0:
        return f"OK (head-bucket on '{bucket}')"
    reason = (proc.stderr.strip().splitlines() or ["unknown error"])[-1]
    return f"FAILED on '{bucket}': {reason}"


# ----------------------------------------------------------------------------- main work
def process_vault(vault: Path, creds: dict, args) -> str:
    """Returns one of: updated, unchanged, would-update, error."""
    print(f"\nVault: {vault}")
    plugin_dir = vault / args.config_dir / "plugins" / PLUGIN_ID
    data_file = plugin_dir / "data.json"
    if not data_file.is_file():
        print(f"  ERROR  Remotely Save settings not found: {data_file}")
        print("         Install and configure the plugin once in Obsidian (S3 remote), then retry.")
        return "error"
    try:
        settings, obfuscated = decode_settings(json.loads(data_file.read_text(encoding="utf-8")))
    except (ValueError, UnicodeDecodeError) as exc:
        print(f"  ERROR  cannot parse {data_file.name}: {type(exc).__name__}")
        return "error"
    s3 = settings.get("s3")
    if not isinstance(s3, dict):
        print("  ERROR  the plugin settings have no 's3' section.")
        return "error"
    if settings.get("serviceType") != "s3":
        print(f"  WARN   active remote is '{settings.get('serviceType')}', not 's3'. Updating s3 fields anyway.")

    token_ok = plugin_supports_session_token(plugin_dir)
    if creds["token"] and not token_ok:
        print("  ERROR  the credentials are temporary (they include a session token) and this")
        print("         Remotely Save version has no session token field, so sync would fail with")
        print("         InvalidAccessKeyId or InvalidToken. Use long-term access keys of an IAM user")
        print("         scoped to the vault bucket, or a plugin build that supports session tokens.")
        return "error"

    old_key, old_secret = s3.get("s3AccessKeyID", ""), s3.get("s3SecretAccessKey", "")
    changed = old_key != creds["key"] or old_secret != creds["secret"]
    if token_ok and s3.get("s3SessionToken", "") != creds["token"]:
        changed = True

    print(f"  bucket          : {s3.get('s3BucketName') or '(not set)'}  region: {s3.get('s3Region') or '(not set)'}")
    print(f"  access key ID   : {mask_key_id(old_key)}  ->  {mask_key_id(creds['key'])}")
    print(f"  secret key      : {mask_secret(old_secret)}  ->  {mask_secret(creds['secret'])}")
    if token_ok:
        print(f"  session token   : {mask_secret(creds['token'])}")
    print(f"  settings format : {'obfuscated' if obfuscated else 'plain JSON'}")

    if args.verify:
        print(f"  verify          : {verify_bucket(creds, s3)}")

    if not changed:
        print("  RESULT unchanged (already up to date)")
        return "unchanged"
    if args.dry_run:
        print("  RESULT would update (dry run, nothing written)")
        return "would-update"

    backup = make_backup(data_file, vault)
    s3["s3AccessKeyID"] = creds["key"]
    s3["s3SecretAccessKey"] = creds["secret"]
    if token_ok:
        s3["s3SessionToken"] = creds["token"]
    atomic_write(data_file, encode_settings(settings, obfuscated))

    # read back and confirm
    check, _ = decode_settings(json.loads(data_file.read_text(encoding="utf-8")))
    if check["s3"]["s3AccessKeyID"] != creds["key"] or check["s3"]["s3SecretAccessKey"] != creds["secret"]:
        shutil.copy2(backup, data_file)
        print("  ERROR  read-back check failed, the previous file was restored.")
        return "error"
    print(f"  backup          : {backup}")
    print("  RESULT updated")
    return "updated"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Refresh the AWS credentials of the Obsidian Remotely Save plugin (S3 remote).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Vault selection precedence: --vault, then $" + VAULTS_ENV + " (paths joined with '"
            + os.pathsep + "'), then the vaults file.\nSecrets are never printed."
        ),
    )
    parser.add_argument("--vault", action="append", metavar="PATH",
                        help="vault root for this run only (repeatable)")
    parser.add_argument("--vaults-file", default=str(config_file()), metavar="FILE",
                        help="file with the default vaults, one per line (default: %(default)s)")
    parser.add_argument("--add-vault", action="append", metavar="PATH",
                        help="append a vault to the vaults file and exit (repeatable)")
    parser.add_argument("--list-vaults", action="store_true", help="show the vaults that would be used and exit")
    parser.add_argument("--profile", metavar="NAME",
                        help="read credentials from this AWS CLI profile instead of the environment")
    parser.add_argument("--config-dir", default=".obsidian", metavar="NAME",
                        help="vault config folder name (default: %(default)s)")
    parser.add_argument("--dry-run", action="store_true", help="show what would change, write nothing")
    parser.add_argument("--verify", action="store_true",
                        help="test the new credentials against the vault bucket (needs the AWS CLI)")
    parser.add_argument("--restart-obsidian", action="store_true",
                        help="macOS: quit Obsidian before writing and reopen it after")
    args = parser.parse_args()

    if args.add_vault:
        add_vaults(Path(args.vaults_file), args.add_vault)
        return 0

    vaults, source = resolve_vaults(args)
    if args.list_vaults:
        print(f"Vaults from {source}:")
        for v in vaults:
            state = "ok" if (v / args.config_dir / "plugins" / PLUGIN_ID / "data.json").is_file() else "plugin settings missing"
            print(f"  {v}  [{state}]")
        if not vaults:
            print("  (none)")
        return 0
    if not vaults:
        print("ERROR: no vault to update. Pass --vault PATH, or register defaults with:")
        print(f"       {Path(sys.argv[0]).name} --add-vault PATH")
        return 2

    creds = credentials_from_profile(args.profile) if args.profile else credentials_from_env()
    if not creds:
        print("ERROR: AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY are not set in this session.")
        print("       Export them in the shell that runs this script, or pass --profile NAME.")
        return 2

    kind = "temporary (session token present)" if creds["token"] else "long-term"
    print(f"Credentials source: {creds['source']}")
    print(f"Access key ID     : {mask_key_id(creds['key'])}  [{kind}]")
    print(f"Vaults ({source}): {len(vaults)}")

    was_running = obsidian_running()
    restarted = False
    if was_running and args.restart_obsidian and not args.dry_run:
        restarted = quit_obsidian()
        print(f"Obsidian          : {'closed for the update' if restarted else 'could not be closed automatically'}")

    results = [process_vault(v, creds, args) for v in vaults]

    if restarted:
        open_obsidian()
        print("\nObsidian reopened, the plugin now uses the new credentials.")
    elif was_running and "updated" in results:
        print("\nACTION NEEDED: Obsidian is running and still holds the old credentials in memory.")
        print("  Quit and reopen Obsidian (or disable and enable Remotely Save) before the next sync.")
        print("  Do not edit the plugin settings before that, or the old values get written back.")

    print("\nSummary: " + ", ".join(f"{results.count(k)} {k}" for k in dict.fromkeys(results)))
    return 1 if "error" in results else 0


if __name__ == "__main__":
    sys.exit(main())
