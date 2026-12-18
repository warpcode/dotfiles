# KeePassXC `Templates/` Group Catalog (All 27 Templates)

Every template below belongs in the KeePassXC `Templates` group (`Ctrl + K` to clone). Built-in fields left blank are omitted unless noted. All expiring credentials, cards, documents, licences, and files use KeePassXC's native **Entry Expiration** (`Expires` / `ExpiryTime`).

---

## 1. `[Template] Network` (`type:network`)
- **Tags:** `type:network env:homelab org:personal`
- **Built-ins:** `Title: <Host> - Network[ - <Interface>]`, `URL: https://...` *(optional)*
- **Custom Attributes:**
  - `net_hostname` = ``
  - `net_fqdn` = `{S:net_hostname}.home.arpa`
  - `net_ipv4` = ``
  - `net_ipv6` = ``
  - `net_subnet` = ``
  - `net_vlan_id` = ``
  - `net_mac` = ``

## 2. `[Template] WiFi` (`type:wifi`)
- **Tags:** `type:wifi env:local auth:psk org:personal`
- **Built-ins:** `Title: <Location> - WiFi - <SSID>`, `UserName: <SSID or EAP Identity>`, `Password: <PSK or EAP Password>`, `URL: https://...` *(optional router IP)*
- **Attachments:** *(optional for `auth:cert` / EAP-TLS)* CA `.crt`/`.pem`, client `.p12`/`.pem`
- **Custom Attributes:**
  - `wifi_ssid` = `{USERNAME}`
  - `wifi_security` = `wpa2-psk` *(or `wpa3-sae`, `wpa2-eap`)*
  - `wifi_hidden` = `false`
  - `wifi_eap_method` = `` *(if `eap`/`cert`: `peap`, `tls`, `ttls`)*
  - `wifi_ca_cert_attachment` = ``
  - `wifi_client_cert_attachment` = ``
  - `wifi_vlan_id` = `` *(or `{REF:S:net_vlan_id@I:<net-uuid>}`)*

## 3. `[Template] Keypair` (`type:keypair`)
- **Tags:** `type:keypair env:homelab org:personal`
- **Built-ins:** `Title: <Scope> - Keypair - <Algo>`, `Password: <Key Passphrase>`, **Expiry:** optional rotation date
- **Attachments:** `<key_name>` *(private key, enable KeePassXC SSH Agent)* + `<key_name>.pub` *(public key)*
- **Custom Attributes:**
  - `keypair_algorithm` = `ed25519`
  - `keypair_pub_attachment` = `<key_name>.pub`
  - `keypair_priv_attachment` = `<key_name>`
  - `keypair_fingerprint` = ``

## 4. `[Template] SSH` (`type:ssh`)
- **Tags:** `type:ssh env:homelab auth:key app:ssh-config org:personal`
- **Built-ins:** `Title: <Host> - SSH - <User>`, `UserName: <remote_user>`, `Password: <optional sudo password>`, `URL: ssh://{REF:S:net_fqdn@I:<net-uuid>}:22`
- **Custom Attributes:**
  - `ssh_host` = ``
  - `ssh_hostname` = `{URL:HOST}`
  - `ssh_port` = `{URL:PORT}`
  - `ssh_identity_file` = `~/.ssh/keys/{REF:S:keypair_pub_attachment@I:<keypair-uuid>}`
  - `ssh_proxy_jump` = ``
  - `ssh_forward_agent` = `no`

## 5. `[Template] DB` (`type:db`)
- **Tags:** `type:db env:homelab org:personal`
- **Built-ins:** `Title: <Stack> - DB - <Role>`, `UserName: <db_user>`, `Password: <db_pass>`, `URL: postgres://{REF:S:net_fqdn@I:<net-uuid>}:5432/<db_name>`
- **Custom Attributes:**
  - `db_engine` = `{URL:SCM}`
  - `db_host` = `{URL:HOST}`
  - `db_port` = `{URL:PORT}`
  - `db_name` = ``
  - `db_dsn` = `{URL:SCM}://{USERNAME}:{PASSWORD}@{URL:HOST}:{URL:PORT}{URL:PATH}`

## 6. `[Template] SMTP` (`type:smtp`)
- **Tags:** `type:smtp env:cloud auth:password org:personal`
- **Built-ins:** `Title: <Service> - SMTP - <Scope>`, `UserName: <smtp_user>`, `Password: <smtp_pass>`, `URL: smtps://smtp.example.com:465`
- **Custom Attributes:**
  - `smtp_host` = `{URL:HOST}`
  - `smtp_port` = `{URL:PORT}`
  - `smtp_from` = `{USERNAME}`
  - `smtp_tls` = `true`
  - `auth_oauth2_ref` = `` *(use `{REF:T@I:<oauth2-uuid>}` if `auth:oauth2`)*

## 7. `[Template] Login` (`type:login`)
- **Tags:** `type:login env:cloud org:personal` *(stack `type:totp`, `type:passkey`, `type:pin` as needed)*
- **Built-ins:** `Title: <Service> - [<Account> - ]Login`, `UserName`, `Password`, `URL`
- **Custom Attributes (add only as applicable):**
  - `pin_auth` / `pin_security` / `pin_parental` / `pin_telephone` *(requires `type:pin`)*
  - `recovery_code_1..N`, `recovery_backup_key`, `recovery_memorable_word`, `recovery_question_1..N`, `recovery_answer_1..N`

## 8. `[Template] SSO Login` (`type:login` + `auth:sso`)
- **Tags:** `type:login env:cloud auth:sso org:personal`
- **Built-ins:** `Title: <Service> - [<Account> - ]Login`, `UserName: {REF:U@I:<idp-uuid>}`, `Password:` *(empty)*, `URL: https://...`
- **Custom Attributes:**
  - `auth_sso_provider` = `{REF:T@I:<idp-uuid>}`

## 9. `[Template] API` (`type:api`)
- **Tags:** `type:api env:cloud auth:bearer org:personal` *(omit `auth:` if SDK-only with no URL)*
- **Built-ins:** `Title: <Service> - Token[ - <Scope>]`, `UserName:` *(optional token ID)*, `Password: <api_key>`, `URL:` *(optional base URL)*, **Expiry:** native KeePassXC Expiry if key expires
- **Custom Attributes:**
  - `api_base_url` = `{URL}`
  - `api_path` = `{URL:PATH}`
  - `auth_header` = `Authorization`
  - `auth_prefix` = `Bearer `
  - `auth_value` = `{S:auth_prefix}{PASSWORD}`
  - `api_query_param` = `` *(if `auth:query`)*

## 10. `[Template] OpenAI` (`type:openai`)
- **Tags:** `type:openai env:cloud auth:bearer org:personal` *(use `auth:header` for proxies like Azure `api-key`)*
- **Built-ins:** `Title: <Vendor> - Token - <Scope>`, `Password: <api_key>`, `URL: https://api.openai.com/v1`, **Expiry:** native KeePassXC Expiry if key expires
- **Custom Attributes:**
  - `llm_provider_type` = `openai`
  - `llm_provider_id` = ``
  - `llm_provider` = `openai` *(or `openrouter`, `groq`, `deepseek`, `nvidia`)*
  - `llm_models` = ``
  - `api_base_url` = `{URL}`
  - `api_path` = `{URL:PATH}`
  - `auth_header` = `Authorization`
  - `auth_prefix` = `Bearer `
  - `auth_value` = `{S:auth_prefix}{PASSWORD}`
  - `api_extra_headers` = `` *(optional JSON)*

## 11. `[Template] Gemini` (`type:gemini`)
- **Tags:** `type:gemini env:cloud auth:header org:personal`
- **Built-ins:** `Title: Google - <Account> - Token - Gemini <Tier>`, `Password: <api_key>`, `URL: https://generativelanguage.googleapis.com/v1beta`, **Expiry:** native KeePassXC Expiry if key expires
- **Custom Attributes:**
  - `llm_provider_type` = `gemini`
  - `llm_provider_id` = ``
  - `llm_provider` = `gemini`
  - `llm_models` = ``
  - `api_base_url` = `{URL}`
  - `api_path` = `{URL:PATH}`
  - `auth_header` = `x-goog-api-key`
  - `auth_prefix` = ``
  - `auth_value` = `{PASSWORD}`
  - `gemini_project_id` = ``
  - `gemini_region` = ``

## 12. `[Template] Anthropic` (`type:anthropic`)
- **Tags:** `type:anthropic env:cloud auth:header org:personal`
- **Built-ins:** `Title: Anthropic - Token - <Scope>`, `Password: <api_key>`, `URL: https://api.anthropic.com/v1`, **Expiry:** native KeePassXC Expiry if key expires
- **Custom Attributes:**
  - `llm_provider_type` = `anthropic`
  - `llm_provider_id` = ``
  - `llm_provider` = `anthropic`
  - `llm_models` = ``
  - `api_base_url` = `{URL}`
  - `api_path` = `{URL:PATH}`
  - `auth_header` = `x-api-key`
  - `auth_prefix` = ``
  - `auth_value` = `{PASSWORD}`
  - `anthropic_version` = `2023-06-01`

## 13. `[Template] MCP` (`type:mcp`)
- **Tags:** `type:mcp env:local app:hermes org:personal` *(add `auth:bearer|header` and change to `env:cloud|homelab` for `http`/`sse`)*
- **Built-ins:** `Title: <Server> - MCP - <Client>`, `Password: <remote auth token if any>`, `URL: <https://... if http/sse>`
- **Custom Attributes:**
  - `mcp_name` = ``
  - `mcp_transport` = `stdio` *(or `http`, `sse`)*
  - `mcp_command` = `` *(for `stdio`, e.g. `npx`, `uvx`)*
  - `mcp_args` = `[]` *(JSON array string)*
  - `mcp_env` = `{}` *(JSON map string; may contain `{REF:P@I:<uuid>}`)*
  - `mcp_url` = `{URL}`
  - `auth_header` = `` *(for `http`/`sse`)*
  - `auth_prefix` = ``
  - `auth_value` = `{S:auth_prefix}{PASSWORD}`

## 14. `[Template] OAuth2` (`type:oauth2`)
- **Tags:** `type:oauth2 env:cloud org:personal`
- **Built-ins:** `Title: <Service> - [<Account> - ]OAuth2 - <App>`, `UserName: <client_id>`, `Password: <client_secret>`, `URL: https://...`, **Expiry:** native KeePassXC Expiry if secret rotates
- **Custom Attributes:**
  - `oauth2_client_id` = `{USERNAME}`
  - `oauth2_client_secret` = `{PASSWORD}`
  - `oauth2_token_url` = ``
  - `oauth2_auth_url` = ``
  - `oauth2_scopes` = ``
  - `oauth2_redirect_uri` = ``
  - `oauth2_refresh_token` = ``

## 15. `[Template] S3` (`type:s3`)
- **Tags:** `type:s3 env:cloud org:personal`
- **Built-ins:** `Title: <Provider> - S3 - <Bucket/Role>`, `UserName: <access_key_id>`, `Password: <secret_access_key>`, `URL: https://s3.example.com`, **Expiry:** native KeePassXC Expiry if key rotates
- **Custom Attributes:**
  - `s3_access_key_id` = `{USERNAME}`
  - `s3_secret_access_key` = `{PASSWORD}`
  - `s3_endpoint_url` = `{URL}`
  - `s3_region` = ``
  - `s3_bucket` = ``

## 16. `[Template] GitHub App` (`type:github-app`)
- **Tags:** `type:github-app env:cloud org:personal`
- **Built-ins:** `Title: GitHub - <Account> - App - <slug>`, `UserName: <App ID>`, `Password:` *(empty — or optional webhook/client secret)*, `URL: https://github.com/apps/<slug>`, **Expiry:** native KeePassXC Expiry if key rotates
- **Attachments:** `<slug>.private-key.pem`
- **Custom Attributes:**
  - `github_app_id` = `{USERNAME}`
  - `github_app_client_id` = ``
  - `github_app_installation_id` = ``
  - `github_app_pem_attachment` = `<slug>.private-key.pem`
  - `github_app_webhook_secret` = ``
  - `github_app_author_name` = ``
  - `github_app_author_email` = ``

## 17. `[Template] Secret` (`type:secret`)
- **Tags:** `type:secret env:homelab org:personal`
- **Built-ins:** `Title: <Service> - Token - <Purpose>`, `UserName:` *(optional)*, `Password: <secret/passphrase/webhook HMAC>`, `URL:` *(optional)*, **Expiry:** native KeePassXC Expiry if rotating
- **Custom Attributes (optional):**
  - `secret_salt` = ``
  - `secret_signature_header` = `` *(for webhooks, e.g. `X-Hub-Signature-256`)*
  - `secret_rotated_date` = ``

## 18. `[Template] Licence` (`type:licence`)
- **Tags:** `type:licence env:local org:personal`
- **Built-ins:** `Title: <Product> - Licence`, `UserName: <licensed_email>`, `Password: <licence_key>`, `URL: https://...`, **Expiry:** native KeePassXC Expiry for subscription/support expiry
- **Attachments:** *(optional)* `<product>.lic`
- **Custom Attributes:**
  - `licence_email` = `{USERNAME}`
  - `licence_key` = `{PASSWORD}`
  - `licence_file_attachment` = ``

## 19. `[Template] Crypto Wallet` (`type:wallet`)
- **Tags:** `type:wallet env:local org:personal` *(optional `cat:finance`, `loc:safe`)*
- **Built-ins:** `Title: <Wallet> - Wallet[ - <Scope>]`, `UserName: <public_address>`, `Password: <seed_phrase>`
- **Custom Attributes:**
  - `wallet_address` = `{USERNAME}`
  - `wallet_seed_phrase` = `{PASSWORD}`
  - `wallet_passphrase` = `` *(protected, optional BIP-39 25th word)*
  - `wallet_derivation_path` = ``
  - `wallet_network` = ``

## 20. `[Template] PIN` (`type:pin` standalone)
- **Tags:** `type:pin env:local hw:phone org:personal` *(or `type:pin env:cloud org:personal` for PIN-only apps)*
- **Built-ins:** `Title: <Target> - PIN`, `Password: <pin>`, `URL:` *(optional)*
- **Custom Attributes:** *(none — never create a bare `pin` attribute)*

## 21. `[Template] Recovery` (`type:recovery` standalone)
- **Tags:** `type:recovery env:local hw:laptop org:personal` *(or `loc:safe` for physical backup)*
- **Built-ins:** `Title: <Target> - Recovery[ - <Scope>]`, `Password: <recovery_key>`, `Notes`

## 22. `[Template] Card` (`type:card` + `type:pin`)
- **Tags:** `type:card type:pin cat:finance loc:wallet org:personal`
- **Built-ins:** `Title: <Issuer> - Card - <Kind> <Last4>`, `UserName: <card_number>`, `Password: <card_pin>`, **Expiry:** Card Expiry
- **Custom Attributes:**
  - `card_number` = `{USERNAME}`
  - `pin_card` = `{PASSWORD}`
  - `card_holder` = ``
  - `card_cvv` = `` *(protected)*
  - `card_security_number` = `` *(protected, e.g. Amex 4-digit CID)*
  - `card_network` = ``

## 23. `[Template] Identity` (`type:identity`)
- **Tags:** `type:identity cat:ident loc:safe org:personal`
- **Built-ins:** `Title: <Issuer> - Identity - <Name>`, `UserName: <holder>`, `Password: <id_number>`, **Expiry:** Document Expiry
- **Custom Attributes:**
  - `ident_holder` = `{USERNAME}`
  - `ident_number` = `{PASSWORD}`
  - `ident_issuer` = ``
  - `ident_issue_date` = ``
  - `ident_country` = ``

## 24. `[Template] Membership` (`type:membership`)
- **Tags:** `type:membership cat:membership loc:wallet org:personal`
- **Built-ins:** `Title: <Org> - Membership[ - <Tier>]`, `UserName: <member_name>`, `Password: <membership_no>`, **Expiry:** Renewal Date
- **Custom Attributes:**
  - `membership_holder` = `{USERNAME}`
  - `membership_number` = `{PASSWORD}`
  - `membership_org` = ``
  - `membership_tier` = ``

## 25. `[Template] Policy` (`type:policy`)
- **Tags:** `type:policy cat:legal loc:filing-cabinet org:personal` *(or `cat:finance`)*
- **Built-ins:** `Title: <Insurer> - Policy - <Coverage>`, `UserName: <policyholder>`, `Password: <policy_number>`, **Expiry:** Renewal Date
- **Custom Attributes:**
  - `policy_holder` = `{USERNAME}`
  - `policy_number` = `{PASSWORD}`
  - `policy_insurer` = ``
  - `policy_type` = ``

## 26. `[Template] Vehicle` (`type:vehicle`)
- **Tags:** `type:vehicle loc:filing-cabinet org:personal`
- **Built-ins:** `Title: <Vehicle> - Vehicle - <Record>`, `UserName: <registration>`, `Password: <vin_or_v5c_ref>`
- **Custom Attributes:**
  - `vehicle_registration` = `{USERNAME}`
  - `vehicle_vin` = `{PASSWORD}`
  - `vehicle_make_model` = ``

## 27. `[Template] File` (`type:file`)
- **Tags:** `type:file env:homelab org:personal`
- **Built-ins:** `Title: <Service> - File - <Filename>`, `Password: <file passphrase if encrypted>`, **Expiry:** Certificate/File Expiry, **Attachment:** `<filename>`
- **Custom Attributes:**
  - `file_attachment` = `<filename>`
