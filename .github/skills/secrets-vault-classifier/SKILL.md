---
name: secrets-vault-classifier
description: >
  Reference rules and automated compliance validator for classifying KeePass/KeePassXC
  vault entries (e.g. Accounts.kdbx) as a normalized, templateable secure config store
  using 8 orthogonal tag namespaces (type:, env:, auth:, app:, hw:, org:, cat:, loc:).
  Use when classifying KeePass credentials, tags, or attributes; designing KeePassXC
  templates; building cloakenv config pipelines; auditing existing entries; or running
  validate_vault.py against redacted cloakenv inspect output.
---

# KeePass Secure Config & Classification Router

Classify KeePass/KeePassXC entries using **`1 type: = 1 schema = 1 KeePassXC Template = 1 attribute prefix`** across **8 orthogonal tag namespaces** (`type:`, `env:`, `auth:`, `app:`, `hw:`, `org:`, `cat:`, `loc:`) anchored on `type:` (25 primary types + 3 stackable factors: `totp`, `passkey`, `pin`).

## Non-Negotiable Invariants

- **Redacted-only auditing**: Always inspect KeePass entries via `cloakenv inspect` (unconditionally `<REDACTED>`); never print or read plaintext secrets.
- **Tags are authoritative**: `cloakenv` queries route on flat tags; folders are for human navigation (`Templates/` and `Recycle Bin/` are reserved).
- **Tag-locked `snake_case` attributes**: Every user-defined attribute uses `snake_case` prefixed by its governing tag (`keypair_algorithm`, `pin_*`, `llm_provider_type`, etc.). Only `otp`, `KPEX_PASSKEY_*`, `AndroidApp*`, `KP2A_URL*`, `_etm_*`, and `env:<VAR>` are exempt.
- **UUID foreign keys & clean URIs**: Store clean URIs in `URL` (never embed `Password` in `URL`), link entries via `{REF:...@I:<UUID>}`, and derive components via `{URL:SCM|HOST|PORT|PATH}`.
- **Native Entry Expiration only**: Use KeePassXC's built-in Entry Expiration on all expiring entries — never custom `*_expiry_date` attributes.

## Automated Compliance Validation

```bash
cloakenv -c /tmp/cloakenv-audit.yaml inspect template audit_all -o json > /tmp/audit_inventory.json
python3 ~/.gemini/config/skills/secrets-vault-classifier/scripts/validate_vault.py --input /tmp/audit_inventory.json --format text
```

Flags: `--format text|json`, `--include-templates` (include `Templates/`), `--strict` (treat warnings as errors). Exit `0` = compliant; `1` = violations; `2` = refused unredacted input.

## Reference Routing

| Need | Target | Load When |
|---|---|---|
| Full taxonomy, Compatibility Matrix, rules & naming grammar | `@references/taxonomy-and-rules.md` | Classifying entries, checking allowed tags/combinations, consolidating PINs/passkeys/recovery, or verifying naming & attribute prefixes |
| Complete KeePassXC `Templates/` drafts (all 27 templates) | `@references/templates-catalog.md` | Creating or updating KeePassXC `[Template] *` entries, built-in mappings (`{USERNAME}`, `{PASSWORD}`), or `{URL:...}`/`{REF:...}` defaults |
| `cloakenv` config-building blueprints | `@references/cloakenv-blueprints.md` | Writing `cloakenv` templates for `~/.ssh/config` + KeePassXC `ssh-agent`, multi-dialect LLM routers, `mcp.json`, or `.env` hydration |
| Legacy attribute migration map | `@references/custom-attributes-automation.md` | Migrating legacy attributes (`Algorithm`, `SSH_*`, bare `pin`, `*_expiry_date`, `APP_*`) to tag-locked `snake_case` |
| Automated compliance validator | `scripts/validate_vault.py` | Validating redacted `cloakenv inspect` JSON output against the full spec |
