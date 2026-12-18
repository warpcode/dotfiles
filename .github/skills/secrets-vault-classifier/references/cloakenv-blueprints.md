# `cloakenv` Config-Building Blueprints

All examples below use `resolve_references: true` on the KeePass vault, strictly tag-locked glob `include:` rules, and `index` for optional keys (`missingkey=error`-safe).

---

## 1. URL Derivation & Cross-Entry UUID Links

`cloakenv` (`internal/provider/keepass_ref.go`) and KeePassXC both expand:
- `{URL:SCM}` (`SCHEME`), `{URL:HOST}`, `{URL:PORT}`, `{URL:PATH}`, `{URL:QUERY}`, `{URL:RMVSCM}`
- `{USERNAME}`, `{PASSWORD}`, `{TITLE}`, `{S:<attr>}`
- `{REF:<Field>@I:<32-hex-uuid>}` (`T`, `U`, `P`, `A`, `A:HOST`, `N`, `S:<attr>`)

Store clean URIs in `URL` (never embed `Password` in `URL`), reference `type:network` / `type:keypair` / IdP `type:login` entries by UUID (`@I:...`), and derive structured fields (`ssh_hostname = {URL:HOST}`, `db_engine = {URL:SCM}`, `api_base_url = {URL}`).

---

## 2. Generating `~/.ssh/config` + `.pub` Files for KeePassXC `ssh-agent`

`cloakenv` exposes KeePass binary attachments in the entry map by exact attachment filename, while `{REF:S:...}` resolves string attributes. Store both private and `.pub` keys as attachments on `type:keypair`, set `keypair_pub_attachment` to the `.pub` filename, materialize the `.pub` file via `cloakenv`, and configure OpenSSH with `IdentityFile <file>.pub` + `IdentitiesOnly yes`. Private keys remain inside KeePassXC's `ssh-agent` and never touch disk.

```yaml
vaults:
  kp:
    provider: keepass
    vault_path: ~/.keepass/Accounts.kdbx
    resolve_references: true

templates:
  ssh_pub_homelab:
    driver: template
    vaults:
      - vault: kp
        query: '{{ and (hasTag "type:keypair" .tags) (eq .title "Homelab - Keypair - ED25519") }}'
        rules:
          - type: pass
            include: ["keypair_pub_attachment", "id_ed25519_homelab.pub"]
            key_format: none
    template: |
      {{- $e := index .entries 0 -}}
      {{ index $e $e.keypair_pub_attachment }}

  ssh_config:
    driver: template
    vaults:
      - vault: kp
        query: '{{ and (hasTag "type:ssh" .tags) (hasTag "app:ssh-config" .tags) }}'
        rules:
          - type: pass
            include: ["UserName", "ssh_*"]
            key_format: none
    template: |
      # Managed by cloakenv — private keys stay inside KeePassXC ssh-agent
      {{- range .entries }}
      Host {{ .ssh_host }}
        HostName {{ .ssh_hostname }}
        User {{ .UserName }}
        Port {{ default "22" (index . "ssh_port") }}
      {{- with (index . "ssh_identity_file") }}
        IdentityFile {{ . }}
        IdentitiesOnly yes
      {{- end }}
      {{- with (index . "ssh_proxy_jump") }}
        ProxyJump {{ . }}
      {{- end }}
      {{- with (index . "ssh_forward_agent") }}
        ForwardAgent {{ . }}
      {{- end }}
      {{ end }}
```

---

## 3. Multi-Dialect LLM Router Config (`type:openai` + `type:gemini` + `type:anthropic`)

Scripts and templates branch deterministically on `llm_provider_type` (`"openai"` vs `"gemini"` vs `"anthropic"`), independently of vendor slug (`llm_provider`) and auth mode (`auth_header` + `auth_value`):

```yaml
templates:
  llm_providers_json:
    driver: template
    vaults:
      - vault: kp
        query: '{{ and (hasTag "app:litellm" .tags) (or (hasTag "type:openai" .tags) (hasTag "type:gemini" .tags) (hasTag "type:anthropic" .tags)) }}'
        rules:
          - type: pass
            include: ["api_*", "auth_*", "llm_*", "gemini_*", "anthropic_*"]
            key_format: none
    template: |
      {
        "providers": [
      {{- range $i, $e := .entries }}
          {{- if $i }},{{ end }}
          {
            "id": {{ $e.llm_provider_id | toJSON }},
            "provider_type": {{ $e.llm_provider_type | toJSON }},
            "provider": {{ $e.llm_provider | toJSON }},
            "base_url": {{ $e.api_base_url | toJSON }},
            "auth_header": {{ $e.auth_header | toJSON }},
            "auth_value": {{ $e.auth_value | toJSON }}
          {{- if eq $e.llm_provider_type "anthropic" }},
            "anthropic_version": {{ default "2023-06-01" (index $e "anthropic_version") | toJSON }}
          {{- end }}
          }
      {{- end }}
        ]
      }
```

---

## 4. Rendering `mcp.json` (`type:mcp` for `stdio`, `http`, and `sse`)

```yaml
templates:
  mcp_json:
    driver: template
    vaults:
      - vault: kp
        query: '{{ and (hasTag "type:mcp" .tags) (hasTag "app:hermes" .tags) }}'
        rules:
          - type: pass
            include: ["mcp_*", "auth_*"]
            key_format: none
    template: |
      {
        "mcpServers": {
      {{- range $i, $e := .entries }}
          {{- if $i }},{{ end }}
          {{ $e.mcp_name | toJSON }}: {
            "type": {{ $e.mcp_transport | toJSON }}
          {{- if eq $e.mcp_transport "stdio" }},
            "command": {{ $e.mcp_command | toJSON }},
            "args": {{ (fromJSON (default "[]" (index $e "mcp_args"))) | toJSON }},
            "env": {{ (fromJSON (default "{}" (index $e "mcp_env"))) | toJSON }}
          {{- else }},
            "url": {{ $e.mcp_url | toJSON }}
            {{- with (index $e "auth_header") }},
            "headers": { {{ . | toJSON }}: {{ $e.auth_value | toJSON }} }
            {{- end }}
          {{- end }}
          }
      {{- end }}
        }
      }
```

---

## 5. `.env` Hydration (`app:dotenv` + `env:<VAR_NAME>`)

```yaml
envs:
  homelab_env:
    - vault: kp
      query: '{{ and (hasTag "app:homelab" .tags) (hasTag "app:dotenv" .tags) }}'
      rules:
        - type: match
          match: "^env:(.*)$"
          key: "$1"
```
