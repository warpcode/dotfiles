# Custom Attribute Migration & Tag-Locked Reference

User-defined custom attributes follow the **`1 type: = 1 schema = 1 attribute prefix`** law in strict `snake_case`. Only external-tool-managed attributes (`otp`, `KPEX_PASSKEY_*`, `AndroidApp*`, `KP2A_URL*`, `_etm_*`) are exempt.

For complete copy-ready template definitions and `cloakenv` pipeline configs, see:
- [templates-catalog.md](templates-catalog.md) — All 27 KeePassXC `[Template] *` entries
- [cloakenv-blueprints.md](cloakenv-blueprints.md) — SSH, LLM router, `mcp.json`, and `.env` hydration pipelines

---

## Legacy-to-Standard Attribute Migration Map

| Legacy / Non-Standard Attribute | Target Tag / Type | Standard Tag-Locked Attribute |
|---|---|---|
| `Algorithm` | `type:keypair` | `keypair_algorithm` *(lowercase values: `ed25519`, `rsa-4096`, `ecdsa`, `gpg`, `secp256k1`)* |
| `SSH_Host`, `SSH_IdentityFile`, `SSH_ProxyJump` | `type:ssh` | `ssh_host`, `ssh_identity_file`, `ssh_proxy_jump` |
| `pin` *(bare)*, `app_pin`, `mobile_banking_pin` | Stacked `type:pin` on `type:login` | `pin_auth`, `pin_security`, `pin_security_<scope>`, `pin_parental`, `pin_telephone` |
| `pin` on standalone PIN entries | Standalone `type:pin` | Move into built-in `Password` *(no custom `pin` attribute)* |
| `Card holder`, `Number`, `CVV`, `PIN`, `Security Number` | `type:card` + `type:pin` | `card_holder`, `card_number = {USERNAME}`, `card_cvv`, `pin_card = {PASSWORD}`, `card_security_number` |
| `expiry_date`, `*_expiry_date` | Any expiring entry | Use KeePassXC built-in **Entry Expiration** (`Expires` / `ExpiryTime`) |
| `phrase` *(crypto wallet seed)* | `type:wallet` | `wallet_seed_phrase = {PASSWORD}` |
| `APP_ID`, `APP_INSTALLATION_ID`, `APP_SECRET_KEY` | `type:github-app` | `github_app_id = {USERNAME}`, `github_app_installation_id`, `github_app_pem_attachment` |
| `provider_id`, `llm_provider`, `llm_models` | `type:openai` / `gemini` / `anthropic` | Add `llm_provider_type` (`openai` \| `gemini` \| `anthropic`), `llm_provider_id`, `llm_provider`, `llm_models` |
| `recovery_code_1..N`, `backup_encryption_key`, `memorable_word`, `security_question_1..N`, `security_answer_1..N` | `type:login` *(consolidated)* | `recovery_code_1..N`, `recovery_backup_key`, `recovery_memorable_word`, `recovery_question_1..N`, `recovery_answer_1..N` |
| `env:<VAR_NAME>` | `app:dotenv` | Keep `env:<VAR_NAME>` verbatim *(must always pair with `app:dotenv` tag)* |
