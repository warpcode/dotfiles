---
name: secrets-vault-classifier
description: >
  Reference rules for classifying KeePass/KeePassXC vault entries (e.g. Accounts.kdbx)
  using a flat tag taxonomy and metadata conventions. Use when classifying KeePass
  credentials, tags, or metadata; deciding which type:, env:, proto:, spec:, app:,
  hw:, org:, cat:, loc:, or asset: tags to apply; auditing existing tags; designing
  new entry templates; or resolving secret taxonomy questions.
---

# KeePass Classification Knowledge Centre

Classify KeePass/KeePassXC entries using a flat tag taxonomy anchored on `type:`. Contextual namespaces qualify the anchor and never stand alone. Rules below are defaults unless overridden by the user for a specific entry.

## Tag Namespaces

| Namespace | Role | Valid Values |
|---|---|---|
| `type:` | **Anchor** — credential format | `userpass` `token` `keypair` `totp` `passkey` `pin` `recovery` `document` `file` |
| `env:` | Network perimeter | `cloud` `homelab` `local` |
| `proto:` | Connection protocol (stackable) | `http` `ssh` `rdp` `winrm` `gui` `console` `db` `smb` `ldap` `smtp` |
| `spec:` | API / schema contract | `openai` `anthropic` `s3` `oauth2` `oidc` `smtp` |
| `app:` | Automation consumer / stack | `ssh-config` `litellm` `openhands` `dotenv` `<stack-name>` |
| `hw:` | Physical hardware target | `laptop` `server` `phone` `tablet` |
| `org:` | Ownership context | `personal` `work` `family` |
| `cat:` | Non-technical category | `finance` `media` `ident` |
| `loc:` | Physical storage location | `safe` `filing-cabinet` `wallet` |
| `asset:` | Physical asset type | `card` `vehicle` `wallet` `software` |

## Classification Flow

```mermaid
flowchart TD
    A([New vault entry]) --> B{Credential form?}
    B --> UP["User account / login"] --> C["type:userpass + proto:"]
    B --> STR{Machine token or secret}
    STR --> T1["TOTP seed"] --> D["type:totp (stack on userpass)"]
    STR --> T2["API / OAuth / S3 key"] --> E["type:token + proto:http (+ spec:/app:)"]
    STR --> T3["Software licence key"] --> F["type:token + asset:software"]
    B --> KP["Crypto key / cert"] --> G["type:keypair (+ Algorithm attr)"]
    B --> PK["WebAuthn passkey"] --> H["type:passkey + proto:http"]
    B --> PIN{Short numeric PIN}
    PIN --> P1["Device unlock"] --> I["type:pin + hw: + env:local"]
    PIN --> P2["Physical asset"] --> J["type:pin + asset:"]
    B --> REC["Recovery / backup / BIP39"] --> K["type:recovery"]
    B --> DOC["Real-world ID / record"] --> L["type:document"]
    B --> FILE["Attached file (.lic/.pem/.pfx)"] --> M["type:file"]
```

## Compatibility Matrix

`MUST` = required &nbsp;&nbsp; `MAY` = optional &nbsp;&nbsp; `IF ...` = conditional &nbsp;&nbsp; `✗` = MUST NOT use

| Type | `env:` | `proto:` | `spec:` | `app:` | `hw:` | `org:` | `cat:` | `loc:` | `asset:` |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `userpass` | MUST | MUST (1+) | MAY | MAY | ✗ | MUST | MAY | ✗ | ✗ |
| `token` | MUST | IF API | IF API | MAY | ✗ | MUST | ✗ | ✗ | IF software |
| `keypair` | MUST | MAY | ✗ | MAY | ✗ | MUST | ✗ | ✗ | ✗ |
| `totp` | inherit | inherit | inherit | inherit | ✗ | inherit | inherit | ✗ | ✗ |
| `passkey` | inherit / MUST | inherit / MUST (`http`) | ✗ | ✗ | ✗ | inherit / MUST | ✗ | ✗ | ✗ |
| `pin` | IF device/app | IF app | ✗ | ✗ | IF device | MUST | ✗ | ✗ | IF asset |
| `recovery` | IF digital | ✗ | ✗ | ✗ | IF disk | MUST | ✗ | IF physical | IF wallet |
| `document` | ✗ | ✗ | ✗ | ✗ | ✗ | MUST | MAY (`ident`, `finance`) | MAY | IF vehicle/card |
| `file` | MUST | MAY | ✗ | MAY | ✗ | MUST | ✗ | ✗ | MAY (software) |

## Type Semantics & Ambiguity Resolution

- **`type:userpass` vs `hw:` vs `type:keypair`**: User accounts represent logical OS/service identities, never physical hardware (`hw:` is forbidden). Multi-protocol logins stay one entry (e.g. `proto:gui proto:rdp proto:winrm`). Store raw cryptographic keys once as `type:keypair` (with custom `Algorithm`), and reference them from `type:userpass` + `proto:ssh` entries.
- **`type:totp`**: Stacking tag added to a parent `type:userpass` entry; never standalone.
- **`type:passkey`**: Stack `type:passkey` onto the parent `type:userpass` entry whenever a password login exists (preserving `KPEX_PASSKEY_*` attributes on the parent). Use standalone `type:passkey` (`env:cloud` or `env:homelab` + `proto:http` + `org:`) only for passkey-only accounts with no password login.
- **`type:token` (`proto:` vs `asset:software` vs static secret)**: Network/API tokens take `proto:http` (and optional `spec:`/`app:`); static software activation serials take `asset:software` instead. Non-API static secrets (encryption passphrases, Ansible vault passwords, rclone crypt salts, Wi-Fi PSKs) use `type:token` + `env:` + `org:` and may omit both `proto:` and `asset:`. Never combine `proto:` and `asset:` on `type:token`. Keep `type:token` entries standalone (never consolidate into parent `type:userpass` entries) to preserve independent key rotation, least-privilege blast-radius isolation in `cloakenv` (never exposing human passwords/TOTP/passkeys alongside API keys), and 1-to-many multi-provider fan-out.
- **`type:pin`**: Standalone `type:pin` entries are strictly for credentials with **no accompanying username/password**:
  - **Hardware device unlock PIN**: `type:pin` + `hw:<device>` + `env:local` + `org:`.
  - **PIN-only cloud/app account (no user/password)**: `type:pin` + `env:cloud` + `proto:http` + `org:`.
  - **Physical asset PIN**: `type:pin` + `asset:` + `org:` (never `env:cloud` or `env:homelab`).
  - **Companion PIN on an account with login credentials**: Consolidate onto the parent `type:userpass` entry (no `type:pin` tag) using a descriptive `snake_case` attribute — **never bare `pin`**: `auth_pin` (login/app authentication PIN), `parental_control_pin` (child lock / age restriction), `security_pin` (2FA / E2EE / action verification), or `telephone_pin` (phone/IVR verification).
  - **Payment card ATM/chip PIN**: Store as `card_pin` on `type:document` + `asset:card` + `cat:finance` + `loc:wallet`.
- **`type:recovery` (`loc:` vs `env:`)**: Account MFA recovery codes (`recovery_code_1..N`) and account backup encryption keys (`backup_encryption_key`) belong as attributes on the parent `type:userpass` entry when one exists. Reserve standalone `type:recovery` for independent recovery material (crypto wallet BIP39 seeds, infrastructure backup keys, disk encryption keys, or standalone recovery without a login). Use `env:` for digital vault recovery codes, `hw:` for disk encryption (FileVault/BitLocker/LUKS), `loc:` for physical copies (paper/metal), and `asset:wallet` for hardware/wallet crypto seeds; combine `env:` + `loc:` if both forms exist.
- **`type:document` & `type:file`**: `document` records physical/identity/payment-card data (`loc:`, `cat:ident` or `cat:finance`, `asset:vehicle` or `asset:card`, no `env:`/`proto:`/`hw:`); `file` holds attached `.lic`/`.pem`/`.pfx`/`.ovpn` credentials (`env:` + `org:`, optional `asset:software` or `proto:`).

## Entry Naming Grammar

Use a consistent Title Case hierarchy so entries sort predictably and template cleanly:

```text
<Service> - [<Account/Scope> - ]<Kind>[ - <Qualifier>]
```

- **Canonical `<Kind>` values**: `Login`, `Token`, `Keypair`, `Recovery`, `PIN`, `Card`, `Licence`, `App`.
- Use **`Login`** uniformly for `type:userpass` logins (avoid `Web Login`, `Child Login`, `App Password`, `Lock Password`).
- Use **`Token`** uniformly for `type:token` entries (API keys, PATs, OAuth client tokens, static vault/Wi-Fi secrets), avoiding redundant words (e.g., `HashiCorp Vault - Token - Root`, not `HashiCorp Vault - Token - Root Token`).
- Include `<Account/Scope>` only when distinguishing multiple accounts/hosts for the same service (e.g., `Google - Main - Login`, `Google - Warpcode - Login`).
- Keep external `cloakenv` title queries (e.g., `GitHub - Main - Apps - warpcode-bot`) synchronized with `~/.config/cloakenv/config.yaml` when renaming.

## Custom Attribute Conventions

- Use **`snake_case`** for all user-defined custom attributes, and always qualify PIN roles descriptively — never use bare `pin` (use `auth_pin`, `parental_control_pin`, `security_pin`, `telephone_pin`, `card_pin`, `backup_encryption_key`, `card_number`, `card_holder`, `cvv`).
- For **`cloakenv` environment hydration**, attach `env:<VAR_NAME>` custom attributes (e.g., `env:OPENROUTER_API_KEY`, `env:JULES_API_KEY`) paired with `app:dotenv` (and `app:<stack>`) tags so `RuleEngine` `match: "^env:(.*)$"` rules extract variables cleanly. Use `provider_id` to distinguish multiple `type:token` entries from the same vendor in `cloakenv` templates.
- Preserve tool-managed attributes verbatim: `otp`, `KPEX_PASSKEY_*`, `AndroidApp*`, `KP2A_URL*`, `_etm_*`, and `Algorithm`.

## Canonical Examples

| Credential | Tags |
|---|---|
| Linux server user account (for `~/.ssh/config`) | `type:userpass` `env:homelab` `proto:ssh` `proto:console` `app:ssh-config` `org:personal` |
| Windows PC account (Local / MS Account) | `type:userpass` `env:local` `proto:gui` `proto:rdp` `proto:winrm` `org:personal` |
| Managed switch admin login | `type:userpass` `env:homelab` `proto:http` `proto:ssh` `org:personal` |
| Homelab database login (Immich stack) | `type:userpass` `env:homelab` `proto:db` `app:immich` `org:personal` |
| OpenRouter / OpenAI API key | `type:token` `env:cloud` `proto:http` `spec:openai` `app:litellm` `app:openhands` `org:personal` |
| GitHub Personal Access Token | `type:token` `env:cloud` `proto:http` `org:personal` |
| VMware licence key (string) | `type:token` `env:local` `asset:software` `org:personal` |
| SSH private key (`id_ed25519`) | `type:keypair` `env:homelab` `proto:ssh` `org:personal` |
| Google account + MFA seed + passkey | `type:userpass` `type:totp` `type:passkey` `env:cloud` `proto:http` `org:personal` |
| Passkey-only web account (no password) | `type:passkey` `env:cloud` `proto:http` `org:personal` |
| Payment card (number, CVV, PIN) | `type:document` `asset:card` `cat:finance` `loc:wallet` `org:personal` |
| Tablet unlock PIN | `type:pin` `hw:tablet` `env:local` `org:family` |
| PIN-only cloud/app account (no password) | `type:pin` `env:cloud` `proto:http` `org:personal` |
| Standalone MFA backup codes (no parent login) | `type:recovery` `env:cloud` `org:work` |
| Laptop FileVault / LUKS recovery key | `type:recovery` `env:local` `hw:laptop` `org:personal` |
| BIP39 seed (physical copy) | `type:recovery` `loc:safe` `asset:wallet` `org:personal` |
| Passport / National Insurance record | `type:document` `loc:safe` `cat:ident` `org:personal` |
| VMware licence file (`.lic`) | `type:file` `env:homelab` `asset:software` `org:personal` |

## Reference Routing

| Need | Reference | Load When |
|---|---|---|
| Custom attribute schemas for automation | `@references/custom-attributes-automation.md` | Configuring `ssh-config`, LiteLLM/OpenAI, `cloakenv` `.env` hydration (`env:<VAR_NAME>`), consolidated `snake_case` attributes, or `type:keypair` `Algorithm` fields |
