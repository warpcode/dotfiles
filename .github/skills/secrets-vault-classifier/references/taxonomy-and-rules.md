# KeePass Taxonomy, Compatibility Matrix, Attribute Law & Naming Rules

Normative reference for classifying KeePass/KeePassXC entries under **`1 type: = 1 schema = 1 KeePassXC Template = 1 attribute prefix`**.

## 1. Tag Namespaces (8 Orthogonal Axes)

| Namespace | Role | Valid Values |
|---|---|---|
| `type:` | **Primary schema anchor** (25 primary + 3 stackable) | **Connections & Logins:** `login` `ssh` `db` `smtp` `wifi`<br>**APIs, AI & Tooling:** `api` `openai` `gemini` `anthropic` `mcp` `oauth2` `s3` `github-app` `secret`<br>**Entities, Keys, Wallets, Licences & Files:** `network` `keypair` `wallet` `licence` `file`<br>**Physical & Personal Records:** `card` `identity` `membership` `policy` `vehicle`<br>**Disaster Recovery:** `recovery`<br>**Stackable Factors:** `totp` `passkey` `pin` |
| `env:` | Network perimeter | `cloud` `homelab` `local` |
| `auth:` | Auth mode *(explicit on multi-mode types)* | `password` `key` `sso` `bearer` `header` `basic` `query` `oauth2` `psk` `eap` `cert` |
| `app:` | Automation consumer / stack | `ssh-config` `litellm` `openhands` `hermes` `dotenv` `<stack-name>` |
| `hw:` | Physical hardware target | `laptop` `server` `phone` `tablet` `router` |
| `org:` | Ownership context | `personal` `work` `family` |
| `cat:` | Non-technical category | `finance` `media` `ident` `membership` `legal` |
| `loc:` | Physical storage location | `safe` `filing-cabinet` `wallet` |

## 2. Compatibility Matrix

`MUST` = required &nbsp;&nbsp; `MAY` = optional &nbsp;&nbsp; `IF ...` = conditional &nbsp;&nbsp; `✗` = MUST NOT use

| `type:` | `env:` | `auth:` | `app:` | `hw:` | `org:` | `cat:` | `loc:` |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `network` | MUST | ✗ | MAY | MAY | MUST | ✗ | ✗ |
| `wifi` | MUST (`local`/`homelab`) | MUST (`psk`/`eap`/`cert`) | MAY | MAY (`router`) | MUST | ✗ | ✗ |
| `login` | MUST | MAY (`password`/`sso`) | MAY | ✗ | MUST | MAY | ✗ |
| `ssh` | MUST | MUST (`key`/`password`) | MAY (`ssh-config`) | ✗ | MUST | ✗ | ✗ |
| `db` | MUST | ✗ | MAY | ✗ | MUST | ✗ | ✗ |
| `smtp` | MUST | MUST (`password`/`oauth2`) | MAY | ✗ | MUST | ✗ | ✗ |
| `api` | MUST | IF URL/HTTP (`bearer`/`header`/`basic`/`query`) | MAY | ✗ | MUST | MAY (`finance`) | ✗ |
| `openai` / `gemini` / `anthropic` | MUST | MUST (`bearer`/`header`/`basic`/`query`) | MAY | ✗ | MUST | ✗ | ✗ |
| `mcp` | MUST | IF `http`/`sse` | MUST (`<client>`) | ✗ | MUST | ✗ | ✗ |
| `oauth2` / `s3` / `github-app` | MUST | *(implicit)* | MAY | ✗ | MUST | ✗ | ✗ |
| `secret` | MUST | ✗ | MAY | ✗ | MUST | ✗ | ✗ |
| `licence` | MUST (`local`/`homelab`/`cloud`) | ✗ | MAY | ✗ | MUST | ✗ | ✗ |
| `keypair` | MUST | ✗ | MAY | ✗ | MUST | ✗ | ✗ |
| `wallet` | MUST (`local`) | ✗ | ✗ | ✗ | MUST | MAY (`finance`) | MAY (`safe`) |
| `file` | MUST | ✗ | MAY | ✗ | MUST | ✗ | ✗ |
| `card` | ✗ | ✗ | ✗ | ✗ | MUST | MUST (`finance`) | MUST (`wallet`/`safe`) |
| `identity` | ✗ | ✗ | ✗ | ✗ | MUST | MUST (`ident`) | MAY (`safe`/`wallet`) |
| `membership` | ✗ | ✗ | ✗ | ✗ | MUST | MUST (`membership`) | MAY (`wallet`) |
| `policy` | ✗ | ✗ | ✗ | ✗ | MUST | MUST (`legal`/`finance`) | MAY (`filing-cabinet`) |
| `vehicle` | ✗ | ✗ | ✗ | ✗ | MUST | ✗ | MAY (`filing-cabinet`) |
| `recovery` | IF digital | ✗ | ✗ | IF disk | MUST | ✗ | IF physical |
| `totp` *(stacked on `login`)* | inherit | inherit | inherit | ✗ | inherit | inherit | ✗ |
| `passkey` *(stacked or standalone)* | inherit / MUST | ✗ | ✗ | ✗ | inherit / MUST | ✗ | ✗ |
| `pin` *(stacked or standalone)* | inherit / IF device or app | inherit | ✗ | IF device | inherit / MUST | inherit / MAY (`finance`) | inherit |

## 3. Core Classification & Consolidation Rules

1. **Stackable Factors (`totp`, `passkey`, `pin`)**:
   - **`type:totp`**: Always stacked on `type:login` alongside `otp`; never standalone.
   - **`type:passkey`**: Stack onto parent `type:login` whenever a password login exists (`KPEX_PASSKEY_*` preserved verbatim); standalone only for passkey-only accounts (`env:cloud|homelab` + `org:`).
   - **`type:pin`**: Stack onto `type:login` (`pin_auth`, `pin_security`, `pin_security_<scope>`, `pin_parental`, `pin_telephone`) or physical `type:card` (`pin_card = {PASSWORD}`) whenever the PIN accompanies a login or card; virtual/PIN-less `type:card` entries omit both `type:pin` and `pin_card`. Standalone `type:pin` is strictly for independent PINs (device unlock `hw:` + `env:local`, PIN-only apps `env:cloud org:`, or physical lock `loc:`), stored directly in built-in `Password` — never a bare `pin` attribute.
2. **Account Recovery vs Standalone `type:recovery` vs `type:wallet`**:
   - Account MFA recovery (`recovery_code_1..N`, `recovery_backup_key`, `recovery_memorable_word`, `recovery_question_1..N`, `recovery_answer_1..N`) belongs on the parent `type:login`.
   - Crypto wallet seeds belong in `type:wallet` (`wallet_address = {USERNAME}`, `wallet_seed_phrase = {PASSWORD}`), **never** `type:recovery`.
   - Reserve `type:recovery` for disk encryption keys (LUKS/FileVault) or standalone recovery without a parent login.
3. **Standalone Machine Credentials (`api`, `openai`, `gemini`, `anthropic`, `mcp`, `oauth2`, `s3`, `github-app`, `secret`)**:
   - Never fold machine tokens/clients into human `type:login` entries; keep each standalone for independent rotation and least-privilege `cloakenv` isolation.
   - `URL` is optional on `type:api` (SDK-only keys), **MUST** on `type:openai`/`gemini`/`anthropic`, and **`auth:` is always explicit** on AI types.
   - Always set `llm_provider_type` (`openai` | `gemini` | `anthropic`) alongside `llm_provider` (vendor slug) and `llm_provider_id` (instance slug) so scripts branch deterministically by dialect.
   - `type:github-app` authenticates via its `.pem` attachment (`github_app_pem_attachment`); `UserName` holds the App ID/slug (`github_app_id = {USERNAME}`) and `Password` stays empty (or optional webhook/client secret).
4. **URL-First Derivation & UUID References**:
   - Store clean connection URIs in `URL` (never embed `Password` in `URL`) and reference reusable `type:network`, `type:keypair`, and IdP `type:login` entries by UUID (`{REF:...@I:<UUID>}`).
   - Derive host/port/scheme/path via `{URL:SCM}`, `{URL:HOST}`, `{URL:PORT}`, `{URL:PATH}` (supported identically by KeePassXC and `cloakenv` when `resolve_references: true`).
5. **Native Entry Expiration Only**:
   - All expiring credentials, cards, IDs, memberships, policies, licences, and files MUST use KeePassXC's built-in Entry Expiration — never custom `*_expiry_date` attributes.
6. **Group / Folder Topology**:
   - Flat tags are authoritative for all `cloakenv` queries; KeePassXC folders (`Personal/`, `Work/`, `Family/`) are for human navigation only. `Templates/` and `Recycle Bin/` are reserved system groups.

## 4. Attribute Naming Law (Tag-Locked `snake_case`)

All user-defined attributes MUST be `snake_case` (including `keypair_algorithm` — never `Algorithm`) and prefixed by the governing tag. Exempt external-tool keys: `otp`, `KPEX_PASSKEY_*`, `AndroidApp*`, `KP2A_URL*`, `_etm_*`. Structured config and record types strictly enforce tag-locked prefixes (errors in `validate_vault.py`), whereas human `type:login` entries permit ad-hoc `snake_case` personal/banking fields (e.g. `account_number`, `pickup_password`, `petlog_id`) with warnings only.

| Governing Tag | Prefix | Key Attributes |
|---|---|---|
| `type:network` | `net_*` | `net_hostname`, `net_fqdn`, `net_ipv4`, `net_ipv6`, `net_subnet`, `net_vlan_id`, `net_mac` |
| `type:wifi` | `wifi_*` | `wifi_ssid`, `wifi_security`, `wifi_hidden`, `wifi_eap_method`, `wifi_ca_cert_attachment`, `wifi_client_cert_attachment`, `wifi_vlan_id` |
| `type:keypair` | `keypair_*` | `keypair_algorithm`, `keypair_pub_attachment`, `keypair_priv_attachment`, `keypair_fingerprint`, `keypair_id` |
| `type:ssh` | `ssh_*` | `ssh_host`, `ssh_hostname`, `ssh_port`, `ssh_identity_file`, `ssh_proxy_jump`, `ssh_forward_agent` |
| `type:db` | `db_*` | `db_engine`, `db_host`, `db_port`, `db_name`, `db_dsn` |
| `type:smtp` | `smtp_*` | `smtp_host`, `smtp_port`, `smtp_from`, `smtp_tls` |
| `type:api` / `openai` / `gemini` / `anthropic` | `api_*`, `auth_*`, `llm_*` | `api_base_url`, `api_path`, `api_query_param`, `api_extra_headers`, `llm_provider_type`, `llm_provider_id`, `llm_provider`, `llm_models`, `gemini_project_id`, `gemini_region`, `anthropic_version` |
| `type:mcp` | `mcp_*` | `mcp_name`, `mcp_transport`, `mcp_command`, `mcp_args`, `mcp_env`, `mcp_url`, `mcp_tools` |
| `type:oauth2` | `oauth2_*` | `oauth2_client_id`, `oauth2_client_secret`, `oauth2_token_url`, `oauth2_auth_url`, `oauth2_scopes`, `oauth2_redirect_uri`, `oauth2_refresh_token` |
| `type:s3` | `s3_*` | `s3_access_key_id`, `s3_secret_access_key`, `s3_endpoint_url`, `s3_region`, `s3_bucket` |
| `type:github-app` | `github_app_*` | `github_app_id`, `github_app_client_id`, `github_app_installation_id`, `github_app_pem_attachment`, `github_app_webhook_secret`, `github_app_author_name`, `github_app_author_email` |
| `type:secret` | `secret_*` | `secret_salt`, `secret_signature_header`, `secret_rotated_date` |
| `type:licence` | `licence_*` | `licence_email`, `licence_key`, `licence_file_attachment` |
| `type:wallet` | `wallet_*` | `wallet_address`, `wallet_seed_phrase`, `wallet_passphrase`, `wallet_derivation_path`, `wallet_network` |
| `type:card` | `card_*` | `card_number`, `card_holder`, `card_cvv`, `card_security_number`, `card_network` |
| `type:identity` | `ident_*` | `ident_holder`, `ident_number`, `ident_issuer`, `ident_issue_date`, `ident_country` |
| `type:membership` | `membership_*` | `membership_holder`, `membership_number`, `membership_org`, `membership_tier` |
| `type:policy` | `policy_*` | `policy_holder`, `policy_number`, `policy_insurer`, `policy_type` |
| `type:vehicle` | `vehicle_*` | `vehicle_registration`, `vehicle_vin`, `vehicle_make_model` |
| `type:pin` *(stacked)* | `pin_*` | `pin_auth`, `pin_security`, `pin_security_<scope>`, `pin_parental`, `pin_telephone`, `pin_card` |
| `type:recovery` *(or stacked)* | `recovery_*` | `recovery_code_1..N`, `recovery_backup_key`, `recovery_memorable_word`, `recovery_question_1..N`, `recovery_answer_1..N` |
| `type:file` | `file_*` | `file_attachment` |
| `auth:*` | `auth_*` | `auth_header`, `auth_prefix`, `auth_value`, `auth_user_header`, `auth_sso_provider`, `auth_oauth2_ref` |
| `app:dotenv` | `env:*` | `env:<VAR_NAME>` |

## 5. Canonical Entry Naming Grammar

```text
<Service/Host> - [<Account/Scope> - ]<Kind>[ - <Qualifier>]
```

**1-to-1 `<Kind>` values:** `Network` (`network`), `WiFi` (`wifi`), `Login` (`login`), `SSH` (`ssh`), `DB` (`db`), `SMTP` (`smtp`), `Token` (`api`, `openai`, `gemini`, `anthropic`, `secret`), `MCP` (`mcp`), `OAuth2` (`oauth2`), `S3` (`s3`), `App` (`github-app`), `Licence` (`licence`), `Keypair` (`keypair`), `Wallet` (`wallet`), `File` (`file`), `Card` (`card`), `Identity` (`identity`), `Membership` (`membership`), `Policy` (`policy`), `Vehicle` (`vehicle`), `Recovery` (`recovery`), `PIN` (`pin`).

- Preserve proper Title Case and brand casing (`PayPal`, `GitHub`, `OpenRouter`, `UK Government`).
- Avoid repeating `<Kind>` inside `<Qualifier>` (e.g. `HashiCorp Vault - Token - Root`, not `HashiCorp Vault - Token - Root Token`).
- Always include `<Host>` or `<Device>` in host-folder titles (`Pixel 9 - PIN`, `ASUS Vivobook - Main - Login`) so active titles stay globally unique across groups.
- Keep `~/.config/cloakenv/config.yaml` synchronized whenever renaming entries queried by title.
