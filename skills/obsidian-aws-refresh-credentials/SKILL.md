---
name: obsidian-aws-refresh-credentials
description: >-
  Refreshes the AWS credentials (Access Key ID, Secret Access Key and Session Token) that the Obsidian
  community plugin "Sync Engine" uses for its S3 module, taking them from the AWS environment variables
  of the current session (or from an AWS CLI profile) and applying them to one or many vaults. Supports
  temporary credentials: secrets go into the Obsidian Keychain through the official Obsidian CLI, the
  key ID goes into the plugin data.json, and the running plugin reloads them without a restart. Masks
  every secret in the output. Use when the user says "refresh or update the AWS credentials in
  Obsidian", "rotate the keys of Sync Engine", "my Obsidian S3 sync fails with ExpiredToken,
  InvalidAccessKeyId, SignatureDoesNotMatch or 403", "actualiza las credenciales de Obsidian", or wants
  to add another vault to the refresh list. Do not use for other sync plugins (Remotely Save, Obsidian
  Sync), for non-S3 remotes or to create IAM users, roles or keys.
license: Apache-2.0
metadata:
  author: san99tiago
  version: "2.0.0"
---

# obsidian-aws-refresh-credentials

Copy the AWS credentials of the current session into the S3 module of the Obsidian
[Sync Engine](https://sync.consensia.cc/deep-dive/modules/s3) plugin, for every registered vault,
without ever showing a secret. Temporary credentials with a session token are fully supported. One
script does all the work: `scripts/refresh_credentials.py` (Python 3.9+, standard library only).

```mermaid
flowchart LR
    E["AWS_ACCESS_KEY_ID<br/>AWS_SECRET_ACCESS_KEY<br/>AWS_SESSION_TOKEN<br/>(session env or --profile)"] --> S{{refresh_credentials.py}}
    V["vaults.txt<br/>--vault PATH<br/>env var list"] --> S
    S -->|"obsidian eval<br/>(0600 temp file)"| K["Obsidian Keychain<br/>secret key + session token"]
    S -->|"key ID + Keychain names"| D["VAULT/.obsidian/plugins/<br/>sync-engine/data.json"]
    S -->|"reload hook"| P["running Sync Engine plugin"]
    S -->|"masked report"| O["agent log"]
    K --> P
    D --> P
```

## Rules (never break these)

1. **Never reveal secrets.** Do not `cat`, `echo`, `printenv`, `env` or paste the AWS variables, and
   never read Keychain values back (no `getSecret` or `peekSecret` output, no `obsidian eval` that
   returns a secret). The only allowed view is the masked output of the script (first 4 and last 4
   characters of the key ID, and the length of each secret).
2. **Never pass a secret as a command argument**, it would show up in the process list. The script
   hands the values to Obsidian in a `0600` temporary file that is deleted right after it is read.
3. **Only the script edits the plugin `data.json` and the Keychain.**
4. **Dry run first, then apply**, unless the user asked to apply directly.
5. **Do not create, rotate or delete IAM users, roles or keys** as part of this skill. It only copies
   credentials that already exist in the session.
6. **Never commit** a vault path list, a `data.json` or a backup to any repository.

## Requirements

- Obsidian desktop 1.13 or newer, with the Sync Engine plugin enabled and its S3 remote configured once
  in the vault (bucket, Region, endpoint, and the two Keychain secrets linked).
- The vault is open in Obsidian while the script runs (the Keychain is only reachable through the app).
- The Obsidian command line interface is on: Settings, General, Advanced, "Command line interface".
  One-time setup, the script can do it: `--enable-cli` (add `--restart-obsidian` on macOS when the app
  is open, ask the user first because it closes and reopens Obsidian).

## Workflow

Run everything from the skill folder (paths below are relative to it).

1. **Check which vaults are targeted.**
   ```bash
   python3 scripts/refresh_credentials.py --list-vaults
   ```
   If the list is empty, ask the user for the vault root (the folder that contains `.obsidian/`) and
   register it once (see "Vaults").
2. **Dry run.** It reads the credentials, compares them with what the vault holds (only SHA-256 digests
   leave Obsidian) and writes nothing.
   ```bash
   python3 scripts/refresh_credentials.py --dry-run
   ```
   If it reports that the command line interface is turned off, do the one-time setup from
   "Requirements" and repeat the dry run.
3. **Apply.** No restart is needed. Add `--verify` to test the credentials with `head-bucket` on the
   bucket of the plugin (needs the AWS CLI), and `--sync` to start a sync right after the refresh.
   ```bash
   python3 scripts/refresh_credentials.py --verify --sync
   ```
4. **Report** the summary line and the masked values to the user, plus any `WARN`, `ERROR` or `NOTE`
   block. With temporary credentials, tell the user when they expire if the script shows it.

Exit codes: `0` success (updated, unchanged or dry run), `1` at least one vault failed, `2` nothing to do
(no vaults or no credentials).

## Vaults

The script resolves the vault list in this order, the first one that has values wins:

| Priority | Source | Use it for |
|---|---|---|
| 1 | `--vault PATH` (repeatable) | a one-off run on other vaults |
| 2 | `OBSIDIAN_AWS_REFRESH_VAULTS` (paths joined with `:`; `;` on Windows) | a shell or CI default |
| 3 | vaults file, `~/.config/obsidian-aws-refresh-credentials/vaults.txt` | the permanent default list |

The vaults file is plain text, one vault root per line, `#` for comments. It lives in the user's config
folder, never inside the skill, so the skill stays generic and updates do not erase it.

```bash
# register default vaults (once per vault)
python3 scripts/refresh_credentials.py --add-vault ~/Documents/my-vault
python3 scripts/refresh_credentials.py --add-vault ~/Documents/work-vault

# one-off run on a vault that is not registered
python3 scripts/refresh_credentials.py --vault ~/Documents/another-vault --dry-run
```

To remove a vault, delete its line from the vaults file. Vaults that use a custom config folder
(Settings, Files and links, "Override config folder") need `--config-dir NAME`.

## Credentials

- Default source: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` and, when present, `AWS_SESSION_TOKEN` of
  the shell that runs the script. If the first two are missing the script stops with exit code `2`: ask
  the user to export them in the session (never ask them to paste the values in the chat) or to name a
  profile.
- Alternative: `--profile <your-aws-profile>` reads them with `aws configure export-credentials`
  (AWS CLI v2), without printing them. It also reports the expiration time.
- **Temporary credentials** (a session token is present): the token is written to the Keychain and the
  "Session token" option of the plugin is switched on. They expire, usually after 1 to 12 hours, and the
  sync then fails with `ExpiredToken`: run the refresh again with a fresh session.
- **Long-term credentials** (IAM user keys, no token): the "Session token" option is switched off and
  the old token stays unused in the Keychain.
- Only the credential fields change. Endpoint, Region, bucket, prefix, URL style and every other setting
  stay as they are.
- Least privilege for the role or user: `s3:ListBucket` on the vault bucket and `s3:GetObject`,
  `s3:PutObject`, `s3:DeleteObject`, `s3:AbortMultipartUpload` on its objects, with the bucket kept
  private.

## How Sync Engine stores the credentials

| Value | Where it lives | Field |
|---|---|---|
| Access key ID | `VAULT/.obsidian/plugins/sync-engine/data.json`, plain text | `modules.s3.accessKeyId` |
| Secret access key | Obsidian Keychain | `modules.s3.secretAccessKey` holds only the secret **name** |
| Session token | Obsidian Keychain | `modules.s3.sessionToken.value` holds only the secret **name**, `.enabled` switches it on |

- The Obsidian Keychain (Settings, Keychain) is the app's secret storage: one store per vault and per
  device, encrypted with the operating system keychain. It is not a file that can be edited by hand.
- The script reaches it with the official Obsidian CLI, `obsidian eval`, which runs JavaScript inside the
  vault window: `app.secretStorage.setSecret(name, value)`. The script checks that the answering window
  belongs to the target vault before it writes.
- Secret names come from `data.json`. When a field is empty the script uses
  `sync-engine-s3-secret-access-key` and `sync-engine-s3-session-token` and links them.
- After writing `data.json` the script calls the plugin's own `onExternalSettingsChange()` hook, so the
  running plugin loads the new key ID at once, and it confirms what the plugin holds in memory.
- Backups: before every write, the previous `data.json` is copied to
  `~/.local/state/obsidian-aws-refresh-credentials/backups/` with mode `0600` (last 5 per vault). It
  holds no secret values, only the key ID and the Keychain names. Keychain values are not backed up.
- The CLI executable is found on `PATH` (`obsidian`), then in the standard install folders. Override it
  with `--obsidian-bin PATH` or `OBSIDIAN_BIN`.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| "command line interface is turned off" | One-time setup missing. Turn it on in Settings, General, Advanced, or run `--enable-cli` (`--restart-obsidian` on macOS). |
| `Sync Engine settings not found` | Wrong vault path, or the plugin was never configured there. Open the vault, set up the S3 remote once, retry. |
| "could not reach this vault through the Obsidian CLI" | The vault is not open, or Obsidian is still starting. Open the vault and retry. |
| "does not hold a Keychain secret name" | The field was typed by hand with invalid characters. Link it to a Keychain secret in Settings, Sync Engine. |
| Sync fails with `ExpiredToken` some hours later | Temporary credentials expired. Refresh again with a fresh session. |
| "live reload could not be confirmed" | Files are correct but the running plugin did not answer. Disable and enable Sync Engine, or restart Obsidian. |
| `--verify` says 403 | The credentials are valid but the IAM policy does not allow the bucket, or the bucket or Region in the plugin is wrong. |
| "installer is out of date" printed by Obsidian | Harmless notice of the CLI. Reinstall Obsidian from the official download to remove it. |
| Mobile devices still fail | Each device has its own Keychain and settings. Update them in the app on that device. |
