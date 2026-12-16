# Custom Attribute Schemas for KeePass Automation

Tags filter **which** KeePass/KeePassXC entries to extract; built-in fields and Custom Attributes provide the structured key-value metadata required to render configuration files and environment hydration payloads.

---

## 1. SSH Config Generation (`type:userpass` + `proto:ssh` + `app:ssh-config`)

Extracted from user account entries to generate `~/.ssh/config` stanzas. Individual host logins reference a standalone `type:keypair` entry via `SSH_IdentityFile` or `{REF:...}`.

| Field | Kind | Purpose / Example |
|---|---|---|
| `UserName` | Built-in | Remote SSH login user (e.g. `root`, `jason`) |
| `Password` | Built-in | Account password for login or `sudo` elevation (may be empty if key-only) |
| `URL` | Built-in | `ssh://hostname-or-ip:port` or raw IP/FQDN |
| `SSH_Host` | Custom | Host alias in `~/.ssh/config` (e.g. `pve-01`); defaults to sanitised `Title` if omitted |
| `SSH_IdentityFile` | Custom | Path to local private key (e.g. `~/.ssh/id_ed25519_homelab`) |
| `SSH_ProxyJump` | Custom *(optional)* | Bastion host alias |

---

## 2. OpenAI / LLM API Registration (`type:token` + `spec:openai`)

Extracted for tools such as LiteLLM, OpenHands, or local routing proxies.

| Field | Kind | Purpose / Example |
|---|---|---|
| `Password` | Built-in | API secret key (`sk-...`) |
| `URL` | Built-in | Base API endpoint (e.g. `https://api.openai.com/v1`, `https://openrouter.ai/api/v1`) |
| `provider_id` | Custom | Unique provider slug when multiple keys share one vendor (e.g. `openrouter-free-low-trust`, `openrouter-paid-low-trust`) |
| `llm_provider` | Custom | Provider identifier for router config (e.g. `openai`, `openrouter`, `groq`, `anthropic`) |
| `llm_models` | Custom *(optional)* | Comma-separated list of exposed model IDs |

---

## 3. `cloakenv` `.env` & Template Hydration (`app:dotenv` + `app:<stack-name>`)

Used by `cloakenv` `RuleEngine` pipelines (`~/.config/cloakenv/config.yaml`) to map KeePass entries into runtime environment variables or rendered config files.

| Field | Kind | Purpose / Example |
|---|---|---|
| `env:<VAR_NAME>` | Custom | Target environment variable name mapped directly via `match: "^env:(.*)$"` -> `key: "$1"` (e.g. `env:OPENROUTER_API_KEY`, `env:OPENROUTER_API_URL`, `env:JULES_API_KEY`) |

Example `cloakenv` `envs:` block:

```yaml
envs:
  homelab:
    - vault: "kp"
      query: '{{ and (hasTag "app:homelab" .tags) (hasTag "app:dotenv" .tags) }}'
      rules:
        - type: match
          match: "^env:(.*)$"
          key: "$1"
```

### Multi-Token / Multi-Provider Pattern (e.g. Hermes + 3 OpenRouter Keys)

Keep each API key as a standalone `type:token` entry (never folded into the parent `Login` entry) so each key can be rotated, scoped, and queried independently without exposing passwords, TOTP seeds, or passkeys to runtime workloads:

- **Option A — Template fan-out (`driver: "template"`, recommended for structured provider configs):** Tag all 3 OpenRouter `type:token` entries with `app:hermes` + `spec:openai`, give each a distinct `provider_id` (e.g. `openrouter-free-low-trust`, `openrouter-free-zero-trust`, `openrouter-paid-low-trust`), `URL`, and `Password`, then iterate `{{- range .entries }}` in a `cloakenv` template to render separate provider blocks.
- **Option B — Flat `.env` injection (`app:dotenv`):** Assign distinct `env:<VAR_NAME>` attributes per token (`env:OPENROUTER_FREE_LOW_TRUST_API_KEY`, `env:OPENROUTER_FREE_ZERO_TRUST_API_KEY`, `env:OPENROUTER_PAID_LOW_TRUST_API_KEY`) so `match: "^env:(.*)$"` injects all 3 simultaneously without key collisions.

---

## 4. Cryptographic Key Metadata (`type:keypair`)

Metadata describing standalone cryptographic key material stored once in the vault.

| Field | Kind | Purpose / Example |
|---|---|---|
| `Algorithm` | Custom *(MUST include)* | Cryptographic algorithm (`Ed25519`, `RSA-4096`, `ECDSA`, `Curve25519`, `GPG`) |

---

## 5. Standard Consolidated Account & Document Attributes (`snake_case`)

User-defined custom attributes MUST use `snake_case` so templates and `cloakenv` rules can reference them consistently without field-name drift.

| Category | Standard Attribute(s) | Notes |
|---|---|---|
| Account PINs & locks *(never bare `pin`)* | `auth_pin`, `parental_control_pin`, `security_pin`, `telephone_pin`, `passcode` | Consolidated onto parent `type:userpass` entries: `auth_pin` (login/mobile-app auth PIN), `parental_control_pin` (child/age lock), `security_pin` (2FA/E2EE/verification; use `<scope>_security_pin` such as `messenger_security_pin` when multiple exist), `telephone_pin` (IVR/phone PIN), `passcode` (secondary banking passcode) |
| Recovery & security | `recovery_code_1..N`, `backup_encryption_key`, `memorable_word`, `security_question_1..N`, `security_answer_1..N` | Consolidated onto parent `type:userpass` entries whenever a parent login exists |
| Payment cards (`type:document` `asset:card` `cat:finance` `loc:wallet`) | `card_number`, `card_holder`, `cvv`, `card_pin`, `security_number`, `expiry_date` | Normalized from legacy Title Case / spaced card field names; track `expiry_date` (`YYYY-MM`) or KeePassXC native Entry Expiration to prevent expired-card duplicates |
| Tool-managed keys *(preserve verbatim)* | `otp`, `KPEX_PASSKEY_*`, `AndroidApp*`, `KP2A_URL*`, `_etm_*`, `Algorithm` | Managed by KeePassXC / KeePass2Android / Passkey extensions; do not rename |
