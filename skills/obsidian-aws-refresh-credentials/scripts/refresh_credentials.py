#!/usr/bin/env python3
"""Refresh the AWS credentials used by the Obsidian "Sync Engine" plugin (S3 module).

Sync Engine keeps the S3 credentials in two places:
  * VAULT/.obsidian/plugins/sync-engine/data.json  -> access key ID (plain) plus the
    NAMES of two Obsidian Keychain secrets (secret access key and session token).
  * Obsidian Keychain (secret storage, encrypted by the OS) -> the secret values.

This script reads AWS credentials from the environment (or from an AWS CLI profile),
including the session token of temporary credentials, writes the secret values into
the Obsidian Keychain through the official Obsidian CLI (`obsidian eval`), updates
data.json and asks the plugin to reload it. No restart of Obsidian is needed.

Secrets are never printed and never passed as command arguments: the access key ID is
masked, secrets are shown only as a length, and the values travel to Obsidian in a
0600 temporary file that is deleted right after it is read.

Standard library only. Run with --help for usage.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

APP = "obsidian-aws-refresh-credentials"
PLUGIN_ID = "sync-engine"
MODULE = "s3"
VAULTS_ENV = "OBSIDIAN_AWS_REFRESH_VAULTS"
BIN_ENV = "OBSIDIAN_BIN"
DEFAULT_SECRET_ID = "sync-engine-s3-secret-access-key"
DEFAULT_TOKEN_ID = "sync-engine-s3-session-token"
SECRET_ID_RE = re.compile(r"^[a-z0-9-]{1,64}$")   # same rule as the Obsidian Keychain
MARK = "SYNCREFRESH:"
KEEP_BACKUPS = 5
CLI_TIMEOUT = 90
CLI_DISABLED_HINT = "Command line interface is not enabled"
SYNC_COMMAND = "sync-engine:start-non-interactive-sync"


# ----------------------------------------------------------------------------- paths
def config_file() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / APP / "vaults.txt"


def backup_dir() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return Path(base) / APP / "backups"


def obsidian_config_file() -> Path:
    """Global Obsidian settings (vault list, CLI switch)."""
    system = platform.system()
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "obsidian" / "obsidian.json"
    if system == "Windows":
        return Path(os.environ.get("APPDATA", str(Path.home()))) / "obsidian" / "obsidian.json"
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "obsidian" / "obsidian.json"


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
        "# Obsidian vaults whose Sync Engine S3 credentials get refreshed.\n"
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
    return f"(hidden, {len(value)} chars)" if value else "(none)"


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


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
        "expiration": os.environ.get("AWS_CREDENTIAL_EXPIRATION", "").strip(),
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
        "expiration": data.get("Expiration") or "",
        "source": f"AWS CLI profile '{profile}'",
    }


def describe_expiration(value: str) -> str:
    if not value:
        return "unknown (not reported by the credential source)"
    try:
        when = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        if when.tzinfo is None:
            when = when.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return value
    left = when - dt.datetime.now(dt.timezone.utc)
    minutes = int(left.total_seconds() // 60)
    if minutes < 0:
        return f"{value}  (ALREADY EXPIRED)"
    return f"{value}  (in {minutes // 60}h {minutes % 60:02d}m)"


# ----------------------------------------------------------------------------- files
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
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def dump_settings(settings: dict, original_text: str) -> str:
    """Keep the indentation style that the plugin wrote (tab or spaces)."""
    indent: int | str = 2
    match = re.search(r"\n([ \t]+)\"", original_text)
    if match:
        indent = "\t" if match.group(1).startswith("\t") else len(match.group(1))
    return json.dumps(settings, indent=indent, ensure_ascii=False)


# ----------------------------------------------------------------------------- Obsidian app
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
    for _ in range(60):
        if not obsidian_running():
            return True
        time.sleep(0.25)
    return False


def open_obsidian() -> None:
    if platform.system() == "Darwin":
        subprocess.run(["open", "-a", "Obsidian"], capture_output=True)


def find_obsidian_bin(explicit: str | None) -> str | None:
    candidates = [explicit, os.environ.get(BIN_ENV), shutil.which("obsidian")]
    system = platform.system()
    if system == "Darwin":
        candidates += ["/Applications/Obsidian.app/Contents/MacOS/Obsidian",
                       str(Path.home() / "Applications/Obsidian.app/Contents/MacOS/Obsidian")]
    elif system == "Windows":
        local = os.environ.get("LOCALAPPDATA", "")
        candidates += [str(Path(local) / "Programs" / "Obsidian" / "Obsidian.com"),
                       str(Path(local) / "Programs" / "Obsidian" / "Obsidian.exe")]
    else:
        candidates += ["/usr/bin/obsidian", "/usr/local/bin/obsidian", "/opt/Obsidian/obsidian"]
    for item in candidates:
        if item and Path(item).is_file():
            return item
    return None


def enable_cli(restart: bool) -> int:
    """Turn on Settings > General > Advanced > Command line interface (obsidian.json: cli=true)."""
    cfg = obsidian_config_file()
    if not cfg.is_file():
        print(f"ERROR: Obsidian settings not found: {cfg}")
        return 1
    data = json.loads(cfg.read_text(encoding="utf-8"))
    if data.get("cli") is True:
        print("Obsidian CLI: already enabled.")
        return 0
    running = obsidian_running()
    if running:
        # Obsidian rewrites obsidian.json from memory, so the edit only sticks while it is closed.
        if not restart:
            print("ERROR: Obsidian is running. Either turn the option on by hand in")
            print("       Settings > General > Advanced > Command line interface,")
            print("       or run again with --enable-cli --restart-obsidian (macOS) to do it for you.")
            return 1
        if not quit_obsidian():
            print("ERROR: could not close Obsidian automatically. Close it and run --enable-cli again.")
            return 1
        data = json.loads(cfg.read_text(encoding="utf-8"))   # re-read what Obsidian saved on exit
    data["cli"] = True
    atomic_write(cfg, json.dumps(data, separators=(",", ":"), ensure_ascii=False))
    print(f"Obsidian CLI: enabled in {cfg}")
    if running:
        open_obsidian()
        print("Obsidian reopened. Wait until the vault windows are back, then run the refresh.")
    return 0


# ----------------------------------------------------------------------------- Obsidian CLI
class CliError(Exception):
    pass


def js_str(value: str) -> str:
    """JSON string literal without backslashes (the CLI unescapes \\n and \\t in values)."""
    return json.dumps(value.replace("\\", "/"), ensure_ascii=False)


def run_eval(binary: str, vault: Path, body: str, by_name: bool = False) -> dict:
    """Runs JavaScript inside the Obsidian window of the vault and returns its JSON reply.

    The body must end with `return reply({...})`. Nothing secret may appear in it:
    it is visible in the process list.
    """
    code = (
        "(async()=>{"
        "const reply=o=>'" + MARK + "'+Buffer.from(JSON.stringify(o),'utf8').toString('base64');"
        "try{" + body + "}catch(e){return reply({ok:false,error:String((e&&e.message)||e)})}"
        "})()"
    )
    cmd = [binary] + ([f"vault={vault.name}"] if by_name else []) + ["eval", f"code={code}"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=CLI_TIMEOUT, cwd=str(vault))
    except subprocess.TimeoutExpired:
        raise CliError(f"the Obsidian CLI did not answer in {CLI_TIMEOUT}s (is the vault open?)")
    except OSError as exc:
        raise CliError(f"cannot run the Obsidian CLI: {exc}")
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    match = re.search(re.escape(MARK) + r"([A-Za-z0-9+/=]+)", out)
    if not match:
        if CLI_DISABLED_HINT in out:
            raise CliError("cli-disabled")
        lines = [ln.strip() for ln in out.splitlines() if ln.strip() and "Loading updated app package" not in ln
                 and "installer is out of date" not in ln]
        raise CliError("unexpected CLI answer: " + (lines[-1][:200] if lines else "(empty)"))
    return json.loads(base64.b64decode(match.group(1)).decode("utf-8"))


JS_PROBE = (
    "const fs=require('fs'),crypto=require('crypto');"
    "const h=s=>s==null?null:crypto.createHash('sha256').update(String(s),'utf8').digest('hex');"
    "const ids=%(ids)s;const ss=app.secretStorage;const p=app.plugins.plugins[%(plugin)s];"
    "const cur={};for(const id of ids){cur[id]=h(ss.peekSecret(id))}"
    "return reply({ok:true,base:fs.realpathSync(app.vault.adapter.basePath),"
    "plugin:!!p,encrypted:ss.isEncryptionAvailable?ss.isEncryptionAvailable():null,hashes:cur})"
)

JS_APPLY = (
    "const fs=require('fs');const file=%(file)s;"
    "if(fs.realpathSync(app.vault.adapter.basePath)!==%(base)s){return reply({ok:false,error:'vault mismatch'})}"
    "const data=JSON.parse(fs.readFileSync(file,'utf8'));try{fs.unlinkSync(file)}catch(e){}"
    "const ss=app.secretStorage;let n=0;"
    "for(const id of Object.keys(data)){ss.setSecret(id,data[id]);if(ss.peekSecret(id)!==data[id]){"
    "return reply({ok:false,error:'keychain read-back failed for '+id})}n++}"
    "return reply({ok:true,written:n})"
)

JS_RELOAD = (
    "const p=app.plugins.plugins[%(plugin)s];"
    "if(!p){return reply({ok:false,error:'plugin not loaded'})}"
    "if(typeof p.onExternalSettingsChange==='function'){await p.onExternalSettingsChange()}"
    "const m=(((p.settings||{}).modules||{})[%(module)s])||{};"
    "return reply({ok:true,hook:typeof p.onExternalSettingsChange==='function',"
    "keyId:m.accessKeyId||null,token:m.sessionToken?!!m.sessionToken.enabled:null})"
)


def probe_vault(binary: str, vault: Path, ids: list[str]) -> tuple[dict, bool]:
    """Finds the Obsidian window of this vault (by working directory, then by name)."""
    body = JS_PROBE % {"ids": json.dumps(ids), "plugin": js_str(PLUGIN_ID)}
    last = "vault window not found"
    for by_name in (False, True):
        try:
            answer = run_eval(binary, vault, body, by_name)
        except CliError as exc:
            if str(exc) == "cli-disabled":
                raise
            last = str(exc)
            continue
        if not answer.get("ok"):
            last = answer.get("error", "unknown error")
            continue
        try:
            if os.path.samefile(answer["base"], vault):
                return answer, by_name
        except OSError:
            pass
        last = "the Obsidian CLI answered from another vault"
    raise CliError(last)


def write_secrets(binary: str, vault: Path, base: str, by_name: bool, secrets: dict) -> None:
    folder = tempfile.mkdtemp(prefix=f"{APP}-")          # 0700
    payload = os.path.join(folder, "payload.json")
    try:
        fd = os.open(payload, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(secrets, fh)
        body = JS_APPLY % {"file": js_str(payload), "base": js_str(base)}
        answer = run_eval(binary, vault, body, by_name)
        if not answer.get("ok"):
            raise CliError(answer.get("error", "unknown error"))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def start_sync(binary: str, vault: Path, by_name: bool) -> str:
    """Asks Sync Engine to run a sync now (same as its scheduled sync)."""
    cmd = [binary] + ([f"vault={vault.name}"] if by_name else []) + ["command", f"id={SYNC_COMMAND}"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=CLI_TIMEOUT, cwd=str(vault))
    except (subprocess.TimeoutExpired, OSError) as exc:
        return f"could not be started ({type(exc).__name__})"
    out = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode == 0 and "Error" not in out and "not found" not in out.lower():
        return "started, follow the progress in the Obsidian status bar"
    return "could not be started, run it from Obsidian"


# ----------------------------------------------------------------------------- verify
def verify_bucket(creds: dict, s3: dict) -> str:
    bucket = s3.get("bucket") or ""
    if not shutil.which("aws"):
        return "skipped (AWS CLI not found)"
    if not bucket:
        return "skipped (no bucket configured in the plugin)"
    env = {k: v for k, v in os.environ.items() if not k.startswith("AWS_")}
    env.update({"AWS_ACCESS_KEY_ID": creds["key"], "AWS_SECRET_ACCESS_KEY": creds["secret"]})
    if creds["token"]:
        env["AWS_SESSION_TOKEN"] = creds["token"]
    region = s3.get("region") or "us-east-1"
    cmd = ["aws", "s3api", "head-bucket", "--bucket", bucket, "--region", region]
    endpoint = (s3.get("endpoint") or "").strip()
    if endpoint and "amazonaws.com" not in endpoint:
        cmd += ["--endpoint-url", endpoint if "://" in endpoint else f"https://{endpoint}"]
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if proc.returncode == 0:
        return f"OK (head-bucket on '{bucket}')"
    reason = (proc.stderr.strip().splitlines() or ["unknown error"])[-1]
    return f"FAILED on '{bucket}': {reason}"


# ----------------------------------------------------------------------------- main work
def print_cli_disabled() -> None:
    print("  ERROR  the Obsidian command line interface is turned off, and it is the only safe way")
    print("         to write into the Obsidian Keychain. Turn it on once, in Obsidian:")
    print("           Settings > General > Advanced > Command line interface")
    print("         or let this script do it:  --enable-cli  (add --restart-obsidian on macOS")
    print("         when the app is open). Then run the refresh again.")


def process_vault(vault: Path, creds: dict, binary: str | None, args) -> str:
    """Returns one of: updated, unchanged, would-update, error."""
    print(f"\nVault: {vault}")
    data_file = vault / args.config_dir / "plugins" / PLUGIN_ID / "data.json"
    if not data_file.is_file():
        print(f"  ERROR  Sync Engine settings not found: {data_file}")
        print("         Install the plugin, pick the S3 remote and save its settings once, then retry.")
        return "error"
    try:
        original = data_file.read_text(encoding="utf-8")
        settings = json.loads(original)
    except (ValueError, UnicodeDecodeError) as exc:
        print(f"  ERROR  cannot parse {data_file.name}: {type(exc).__name__}")
        return "error"
    modules = settings.setdefault("modules", {}) if isinstance(settings, dict) else None
    s3 = modules.get(MODULE) if isinstance(modules, dict) else None
    if not isinstance(s3, dict):
        print("  ERROR  the plugin settings have no S3 module section. Configure the S3 remote once")
        print("         in Obsidian (Settings > Sync Engine), then retry.")
        return "error"
    if settings.get("remoteFs") != MODULE:
        print(f"  WARN   active remote is '{settings.get('remoteFs')}', not '{MODULE}'. Updating the S3 module anyway.")

    token_cfg = s3.get("sessionToken") if isinstance(s3.get("sessionToken"), dict) else {}
    secret_id = s3.get("secretAccessKey") or DEFAULT_SECRET_ID
    token_id = token_cfg.get("value") or DEFAULT_TOKEN_ID
    for label, ident in (("secret access key", secret_id), ("session token", token_id)):
        if not SECRET_ID_RE.match(ident):
            print(f"  ERROR  the {label} field of the plugin does not hold a Keychain secret name.")
            print("         Link it to a Keychain secret in Settings > Sync Engine, then retry.")
            return "error"

    want_token = bool(creds["token"])
    old_key = s3.get("accessKeyId", "")
    print(f"  bucket          : {s3.get('bucket') or '(not set)'}  region: {s3.get('region') or '(not set)'}")
    print(f"  access key ID   : {mask_key_id(old_key)}  ->  {mask_key_id(creds['key'])}")
    print(f"  secret key      : Keychain '{secret_id}'  <-  {mask_secret(creds['secret'])}")
    print(f"  session token   : Keychain '{token_id}'  <-  {mask_secret(creds['token'])}"
          f"  [{'enabled' if want_token else 'disabled, long-term keys'}]")

    if args.verify:
        print(f"  verify          : {verify_bucket(creds, s3)}")

    if not binary:
        print("  ERROR  Obsidian CLI not found. Install Obsidian desktop, or pass --obsidian-bin PATH")
        print(f"         (or set ${BIN_ENV}).")
        return "error"

    # 1) what does the Keychain hold now? Only SHA-256 digests leave the app.
    try:
        state, by_name = probe_vault(binary, vault, [secret_id, token_id])
    except CliError as exc:
        if str(exc) == "cli-disabled":
            print_cli_disabled()
        else:
            print(f"  ERROR  could not reach this vault through the Obsidian CLI: {exc}")
            print("         Open the vault in Obsidian desktop and retry.")
        return "error"
    if not state.get("plugin"):
        print("  ERROR  Sync Engine is installed but not enabled in this vault.")
        return "error"
    if state.get("encrypted") is False:
        print("  WARN   the Obsidian Keychain reports that OS encryption is not available on this device.")

    secrets = {}
    if state["hashes"].get(secret_id) != sha256(creds["secret"]):
        secrets[secret_id] = creds["secret"]
    if want_token and state["hashes"].get(token_id) != sha256(creds["token"]):
        secrets[token_id] = creds["token"]
    file_changed = (
        old_key != creds["key"]
        or s3.get("secretAccessKey") != secret_id
        or token_cfg.get("enabled") is not want_token
        or token_cfg.get("value") != token_id
    )
    print(f"  keychain        : {len(secrets)} secret(s) to write"
          f"  |  data.json: {'to update' if file_changed else 'up to date'}")

    if not secrets and not file_changed:
        if args.sync and not args.dry_run:
            print(f"  sync            : {start_sync(binary, vault, by_name)}")
        print("  RESULT unchanged (already up to date)")
        return "unchanged"
    if args.dry_run:
        print("  RESULT would update (dry run, nothing written)")
        return "would-update"

    # 2) secrets first: with the old key ID and new secrets a sync only fails, it never corrupts.
    if secrets:
        try:
            write_secrets(binary, vault, state["base"], by_name, secrets)
        except CliError as exc:
            print(f"  ERROR  could not write the Obsidian Keychain: {exc}")
            return "error"

    # 3) data.json: key ID and the Keychain references.
    if file_changed:
        backup = make_backup(data_file, vault)
        s3["accessKeyId"] = creds["key"]
        s3["secretAccessKey"] = secret_id
        s3["sessionToken"] = {**token_cfg, "enabled": want_token, "value": token_id}
        atomic_write(data_file, dump_settings(settings, original))
        check = json.loads(data_file.read_text(encoding="utf-8"))["modules"][MODULE]
        if check["accessKeyId"] != creds["key"] or check["sessionToken"]["enabled"] is not want_token:
            shutil.copy2(backup, data_file)
            print("  ERROR  read-back check failed, the previous data.json was restored.")
            return "error"
        print(f"  backup          : {backup}")

    # 4) make the running plugin load the file, then confirm what it holds in memory.
    try:
        live = run_eval(binary, vault, JS_RELOAD % {"plugin": js_str(PLUGIN_ID), "module": js_str(MODULE)}, by_name)
    except CliError as exc:
        live = {"ok": False, "error": str(exc)}
    if live.get("ok") and live.get("keyId") == creds["key"] and live.get("token") is want_token:
        print("  plugin          : reloaded, the running plugin holds the new credentials")
    else:
        why = live.get("error") or "the running plugin still shows the previous values"
        print(f"  WARN   files are updated but the live reload could not be confirmed ({why}).")
        print("         Disable and enable Sync Engine (or restart Obsidian) before the next sync.")
    if args.sync:
        print(f"  sync            : {start_sync(binary, vault, by_name)}")
    print("  RESULT updated")
    return "updated"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Refresh the AWS credentials of the Obsidian Sync Engine plugin (S3 module).",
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
    parser.add_argument("--obsidian-bin", metavar="PATH",
                        help=f"Obsidian executable used as CLI (default: ${BIN_ENV}, PATH, standard install folders)")
    parser.add_argument("--dry-run", action="store_true", help="show what would change, write nothing")
    parser.add_argument("--verify", action="store_true",
                        help="test the new credentials against the vault bucket (needs the AWS CLI)")
    parser.add_argument("--sync", action="store_true",
                        help="start a Sync Engine sync in each vault after the refresh")
    parser.add_argument("--enable-cli", action="store_true",
                        help="turn on the Obsidian command line interface (one-time setup) and exit")
    parser.add_argument("--restart-obsidian", action="store_true",
                        help="with --enable-cli on macOS: quit Obsidian before the change and reopen it after")
    args = parser.parse_args()

    if args.add_vault:
        add_vaults(Path(args.vaults_file), args.add_vault)
        return 0
    if args.enable_cli:
        return enable_cli(args.restart_obsidian)

    vaults, source = resolve_vaults(args)
    if args.list_vaults:
        print(f"Vaults from {source}:")
        for v in vaults:
            state = "ok" if (v / args.config_dir / "plugins" / PLUGIN_ID / "data.json").is_file() else "Sync Engine settings missing"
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
    if creds["token"]:
        print(f"Expiration        : {describe_expiration(creds['expiration'])}")
    print(f"Vaults ({source}): {len(vaults)}")

    binary = find_obsidian_bin(args.obsidian_bin)
    results = [process_vault(v, creds, binary, args) for v in vaults]

    if creds["token"] and ("updated" in results or "unchanged" in results):
        print("\nNOTE: these are temporary credentials. Sync fails with ExpiredToken once they expire,")
        print("      run this refresh again with a fresh session when that happens.")
    print("\nSummary: " + ", ".join(f"{results.count(k)} {k}" for k in dict.fromkeys(results)))
    return 1 if "error" in results else 0


if __name__ == "__main__":
    sys.exit(main())
