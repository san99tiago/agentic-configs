---
name: obsidian-aws-refresh-credentials
description: >-
  Refreshes the AWS credentials (Access Key ID and Secret Access Key) that the Obsidian community plugin
  "Remotely Save" stores for its S3 remote, taking the new values from the AWS environment variables of
  the current session (or from an AWS CLI profile) and writing them into the plugin settings of one or
  many vaults. Handles the obfuscated data.json format of the plugin, keeps a private backup, masks every
  secret in the output and warns when Obsidian must be restarted. Use when the user says "refresh or
  update the AWS credentials in Obsidian", "rotate the keys of Remotely Save", "my Obsidian S3 sync fails
  with InvalidAccessKeyId, SignatureDoesNotMatch, ExpiredToken or 403", "actualiza las credenciales de
  Obsidian", or wants to add another vault to the refresh list. Do not use for other sync plugins,
  for non-S3 remotes (Dropbox, OneDrive, WebDAV) or to create IAM users or keys.
license: Apache-2.0
metadata:
  author: san99tiago
  version: "1.0.0"
---

# obsidian-aws-refresh-credentials

Copy the AWS credentials of the current session into the S3 settings of the Obsidian
[Remotely Save](https://github.com/remotely-save/remotely-save) plugin, for every registered vault,
without ever showing a secret. One script does all the work: `scripts/refresh_credentials.py`
(Python 3.9+, standard library only).

```mermaid
flowchart LR
    E["AWS_ACCESS_KEY_ID<br/>AWS_SECRET_ACCESS_KEY<br/>(session env or --profile)"] --> S{{refresh_credentials.py}}
    V["vaults.txt<br/>--vault PATH<br/>env var list"] --> S
    S -->|"decode, patch s3 keys, encode"| D["VAULT/.obsidian/plugins/<br/>remotely-save/data.json"]
    S -->|"0600 copy, last 5"| B["private backups<br/>outside the vault"]
    S -->|"masked report"| O["agent log"]
    D --> R["restart Obsidian<br/>or reload the plugin"]
```

## Rules (never break these)

1. **Never reveal secrets.** Do not `cat`, `echo`, `printenv`, `env`, decode or paste the plugin
   `data.json`, its backups, or the AWS variables. Do not pass secrets as command arguments. The only
   allowed view is the masked output of the script (first 4 and last 4 characters of the key ID, and the
   length of the secret).
2. **Only the script edits `data.json`.** The file is not plain JSON by default (see "How the settings
   file works"), so manual edits corrupt it.
3. **Dry run first, then apply**, unless the user asked to apply directly.
4. **Do not create, rotate or delete IAM keys** as part of this skill. It only copies credentials that
   already exist in the session.
5. **Never commit** a vault path list, a `data.json` or a backup to any repository.

## Workflow

Run everything from the skill folder (paths below are relative to it).

1. **Check which vaults are targeted.**
   ```bash
   python3 scripts/refresh_credentials.py --list-vaults
   ```
   If the list is empty, ask the user for the vault root (the folder that contains `.obsidian/`) and
   register it once (see "Vaults").
2. **Dry run.** It reads the credentials from the environment, shows the masked change per vault and
   writes nothing.
   ```bash
   python3 scripts/refresh_credentials.py --dry-run
   ```
3. **Apply.** On macOS add `--restart-obsidian` so the app is closed before the write and reopened
   after it (ask the user first if they have unsaved work or a sync in progress).
   ```bash
   python3 scripts/refresh_credentials.py --restart-obsidian     # macOS
   python3 scripts/refresh_credentials.py                        # any OS, then restart Obsidian by hand
   ```
4. **Report** the summary line and the masked values to the user, plus any `ACTION NEEDED` block.
5. **Optional check**: add `--verify` to test the new credentials with `head-bucket` on the bucket that
   the plugin is configured with (needs the AWS CLI). Then ask the user to run a sync in Obsidian.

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

- Default source: `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` of the shell that runs the script.
  If they are missing the script stops with exit code `2`: ask the user to export them in the session
  (never ask them to paste the values in the chat) or to name a profile.
- Alternative: `--profile <your-aws-profile>` reads them with `aws configure export-credentials`
  (AWS CLI v2), without printing them.
- **Temporary credentials do not work with Remotely Save.** Keys that come with `AWS_SESSION_TOKEN`
  (assumed roles, IAM Identity Center, `aws login`) need a session token, and the plugin has no field for
  it (checked on version 0.5.25, the script inspects the installed `main.js`). The script refuses to
  write them and explains why. The plugin needs long-term keys of an IAM user. Recommend a dedicated
  user whose policy allows only `s3:ListBucket` on the vault bucket and `s3:GetObject`, `s3:PutObject`,
  `s3:DeleteObject` on its objects, with the bucket kept private.
- Only the two key fields change. Endpoint, Region, bucket, prefix and every other setting stay as they
  are.

## How the settings file works

- Location: `VAULT/.obsidian/plugins/remotely-save/data.json`.
- With the default option "obfuscate settings file" the content is
  `{"readme": "...", "d": "<blob>"}`, where the blob is the settings JSON, encoded as base64url without
  padding and then reversed. It is obfuscation, not encryption: treat the file as a secret.
- With that option off, the file is the settings JSON itself. The script detects the format and writes
  the same one back.
- The S3 fields are `s3.s3AccessKeyID` and `s3.s3SecretAccessKey`.
- Obsidian loads the file when the plugin starts and writes it back whenever a setting changes. If the
  app is open during the update it keeps using the old keys and can overwrite the file, so restart
  Obsidian (or disable and enable the plugin) right after the update. `--restart-obsidian` does it on
  macOS.
- Backups: before every write, the previous file is copied to
  `~/.local/state/obsidian-aws-refresh-credentials/backups/` with mode `0600` (last 5 per vault). They
  are kept outside the vault so the plugin never uploads them. To roll back, close Obsidian and copy
  the wanted backup over `data.json`.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `Remotely Save settings not found` | Wrong vault path, or the plugin was never configured there. Open the vault, set up the S3 remote once, retry. |
| Refused: "credentials are temporary" | The session uses role or SSO credentials. Export long-term IAM user keys instead (see "Credentials"). |
| Sync still fails right after the update | Obsidian was open and still holds the old keys. Quit and reopen it, then sync. |
| Old keys came back | A setting was changed in Obsidian before restarting, which rewrote the file. Run the script again with `--restart-obsidian`. |
| `--verify` says 403 | The keys are valid but the IAM policy does not allow the bucket, or the bucket or Region in the plugin is wrong. |
| Mobile devices still fail | Each device has its own settings. Update them in the app, or with the plugin's settings export (QR code). |
