#!/usr/bin/env python3
"""Validate redacted cloakenv KeePass inventory JSON against secrets-vault-classifier specs.

Never reads plaintext secrets: expects redacted `cloakenv inspect template <name> -o json`
output and verifies all entry values are "<REDACTED>" before processing.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

VALID_NAMESPACES: dict[str, set[str] | None] = {
    "type": {
        # Connections & Logins
        "login", "ssh", "db", "smtp", "wifi",
        # APIs, AI & Tooling
        "api", "openai", "gemini", "anthropic", "mcp", "oauth2", "s3", "github-app", "secret",
        # Entities, Keys, Wallets, Licences & Files
        "network", "keypair", "wallet", "licence", "file",
        # Physical & Personal Records
        "card", "identity", "membership", "policy", "vehicle",
        # Disaster Recovery
        "recovery",
        # Stackable Factors
        "totp", "passkey", "pin",
    },
    "env": {"cloud", "homelab", "local"},
    "auth": {"password", "key", "sso", "bearer", "header", "basic", "query", "oauth2", "psk", "eap", "cert"},
    "app": None,  # open lowercase slug: [a-z0-9-]+
    "hw": {"laptop", "server", "phone", "tablet", "router"},
    "org": {"personal", "work", "family"},
    "cat": {"finance", "media", "ident", "membership", "legal"},
    "loc": {"safe", "filing-cabinet", "wallet"},
}

LEGACY_NAMESPACES = {"spec", "proto", "asset", "own"}
STACKABLE_TYPES = {"totp", "passkey", "pin"}
PRIMARY_TYPES = VALID_NAMESPACES["type"] - STACKABLE_TYPES  # type: ignore[operator]

KIND_BY_TYPE: dict[str, str] = {
    "network": "Network",
    "wifi": "WiFi",
    "login": "Login",
    "ssh": "SSH",
    "db": "DB",
    "smtp": "SMTP",
    "api": "Token",
    "openai": "Token",
    "gemini": "Token",
    "anthropic": "Token",
    "secret": "Token",
    "mcp": "MCP",
    "oauth2": "OAuth2",
    "s3": "S3",
    "github-app": "App",
    "licence": "Licence",
    "keypair": "Keypair",
    "wallet": "Wallet",
    "file": "File",
    "card": "Card",
    "identity": "Identity",
    "membership": "Membership",
    "policy": "Policy",
    "vehicle": "Vehicle",
    "recovery": "Recovery",
    "pin": "PIN",
    "passkey": "Passkey",
}

BUILTIN_KEYS = {
    "Title", "title", "UserName", "Password", "password", "URL", "Notes",
    "path", "uuid", "tags", "group", "vault", "provider",
}

TOOL_EXACT_KEYS = {"otp"}
TOOL_PREFIXES = ("KPEX_PASSKEY_", "AndroidApp", "KP2A_URL", "_etm_")

ATTACHMENT_TYPES = {"keypair", "wifi", "github-app", "licence", "file"}
ATTACHMENT_EXTS = (".pub", ".pem", ".key", ".crt", ".cer", ".p12", ".pfx", ".lic", ".ovpn", ".der")

REQUIRED_ATTRS_BY_TYPE: dict[str, list[str]] = {
    "network": ["net_hostname", "net_fqdn"],
    "wifi": ["wifi_ssid", "wifi_security"],
    "keypair": ["keypair_algorithm"],
    "ssh": ["ssh_host", "ssh_hostname"],
    "db": ["db_engine", "db_host", "db_port", "db_name"],
    "smtp": ["smtp_host", "smtp_port"],
    "openai": ["llm_provider_type", "llm_provider_id", "llm_provider", "api_base_url", "auth_header", "auth_value"],
    "gemini": ["llm_provider_type", "llm_provider_id", "llm_provider", "api_base_url", "auth_header", "auth_value"],
    "anthropic": ["llm_provider_type", "llm_provider_id", "llm_provider", "api_base_url", "auth_header", "auth_value"],
    "mcp": ["mcp_name", "mcp_transport"],
    "oauth2": ["oauth2_client_id", "oauth2_client_secret"],
    "s3": ["s3_access_key_id", "s3_secret_access_key"],
    "github-app": ["github_app_id", "github_app_installation_id", "github_app_pem_attachment"],
    "wallet": ["wallet_address", "wallet_seed_phrase"],
    "card": ["card_number", "card_holder", "card_cvv"],
    "identity": ["ident_holder", "ident_number"],
    "membership": ["membership_holder", "membership_number"],
    "policy": ["policy_holder", "policy_number"],
    "vehicle": ["vehicle_registration", "vehicle_vin"],
    "file": ["file_attachment"],
}

ALLOWED_PREFIXES_BY_TYPE: dict[str, tuple[str, ...]] = {
    "network": ("net_",),
    "wifi": ("wifi_",),
    "keypair": ("keypair_",),
    "ssh": ("ssh_",),
    "db": ("db_",),
    "smtp": ("smtp_", "auth_"),
    "api": ("api_", "auth_"),
    "openai": ("api_", "auth_", "llm_"),
    "gemini": ("api_", "auth_", "llm_", "gemini_"),
    "anthropic": ("api_", "auth_", "llm_", "anthropic_"),
    "mcp": ("mcp_", "auth_"),
    "oauth2": ("oauth2_",),
    "s3": ("s3_",),
    "github-app": ("github_app_",),
    "secret": ("secret_",),
    "licence": ("licence_",),
    "wallet": ("wallet_",),
    "card": ("card_",),
    "identity": ("ident_",),
    "membership": ("membership_",),
    "policy": ("policy_",),
    "vehicle": ("vehicle_",),
    "recovery": ("recovery_",),
    "file": ("file_",),
    "login": ("recovery_", "auth_"),
}

MATRIX_RULES: dict[str, dict[str, Any]] = {
    "network": {"must": {"env", "org"}, "forbid": {"auth", "cat", "loc"}},
    "wifi": {"must": {"env", "auth", "org"}, "env_allowed": {"local", "homelab"}, "auth_allowed": {"psk", "eap", "cert"}, "forbid": {"cat", "loc"}},
    "login": {"must": {"env", "org"}, "auth_allowed": {"password", "sso"}, "forbid": {"hw", "loc"}},
    "ssh": {"must": {"env", "auth", "org"}, "auth_allowed": {"key", "password"}, "forbid": {"hw", "cat", "loc"}},
    "db": {"must": {"env", "org"}, "forbid": {"auth", "hw", "cat", "loc"}},
    "smtp": {"must": {"env", "auth", "org"}, "auth_allowed": {"password", "oauth2"}, "forbid": {"hw", "cat", "loc"}},
    "api": {"must": {"env", "org"}, "auth_allowed": {"bearer", "header", "basic", "query"}, "cat_allowed": {"finance"}, "forbid": {"hw", "loc"}},
    "openai": {"must": {"env", "auth", "org"}, "auth_allowed": {"bearer", "header", "basic", "query"}, "forbid": {"hw", "cat", "loc"}},
    "gemini": {"must": {"env", "auth", "org"}, "auth_allowed": {"bearer", "header", "basic", "query", "oauth2"}, "forbid": {"hw", "cat", "loc"}},
    "anthropic": {"must": {"env", "auth", "org"}, "auth_allowed": {"bearer", "header", "basic", "query"}, "forbid": {"hw", "cat", "loc"}},
    "mcp": {"must": {"env", "app", "org"}, "auth_allowed": {"bearer", "header", "basic", "oauth2"}, "forbid": {"hw", "cat", "loc"}},
    "oauth2": {"must": {"env", "org"}, "forbid": {"auth", "hw", "cat", "loc"}},
    "s3": {"must": {"env", "org"}, "forbid": {"auth", "hw", "cat", "loc"}},
    "github-app": {"must": {"env", "org"}, "forbid": {"auth", "hw", "cat", "loc"}},
    "secret": {"must": {"env", "org"}, "forbid": {"auth", "hw", "cat", "loc"}},
    "licence": {"must": {"env", "org"}, "forbid": {"auth", "hw", "cat", "loc"}},
    "keypair": {"must": {"env", "org"}, "forbid": {"auth", "hw", "cat", "loc"}},
    "wallet": {"must": {"env", "org"}, "env_allowed": {"local"}, "cat_allowed": {"finance"}, "loc_allowed": {"safe"}, "forbid": {"auth", "app", "hw"}},
    "file": {"must": {"env", "org"}, "forbid": {"auth", "hw", "cat", "loc"}},
    "card": {"must": {"cat", "loc", "org"}, "cat_allowed": {"finance"}, "loc_allowed": {"wallet", "safe"}, "forbid": {"env", "auth", "app", "hw"}},
    "identity": {"must": {"cat", "org"}, "cat_allowed": {"ident"}, "loc_allowed": {"safe", "wallet"}, "forbid": {"env", "auth", "app", "hw"}},
    "membership": {"must": {"cat", "org"}, "cat_allowed": {"membership"}, "loc_allowed": {"wallet"}, "forbid": {"env", "auth", "app", "hw"}},
    "policy": {"must": {"cat", "org"}, "cat_allowed": {"legal", "finance"}, "loc_allowed": {"filing-cabinet"}, "forbid": {"env", "auth", "app", "hw"}},
    "vehicle": {"must": {"org"}, "loc_allowed": {"filing-cabinet"}, "forbid": {"env", "auth", "app", "hw", "cat"}},
    "recovery": {"must": {"org"}, "forbid": {"auth", "app", "cat"}},
    "passkey": {"must": {"env", "org"}, "env_allowed": {"cloud", "homelab"}, "forbid": {"auth", "app", "hw", "cat", "loc"}},
    "pin": {"must": {"org"}, "cat_allowed": {"finance"}, "forbid": {"auth", "app", "loc"}},
}


def is_tool_managed(key: str) -> bool:
    return key in TOOL_EXACT_KEYS or key.startswith(TOOL_PREFIXES)


def is_snake_case(key: str) -> bool:
    return bool(re.match(r"^[a-z][a-z0-9_]*$", key))


def looks_like_attachment(key: str, primary_type: str | None) -> bool:
    if primary_type not in ATTACHMENT_TYPES:
        return False
    lower = key.lower()
    if lower.endswith(ATTACHMENT_EXTS):
        return True
    if primary_type == "keypair" and (lower.startswith("id_") or "." in key):
        return True
    return primary_type == "file" and "." in key


def verify_redacted(entries: list[dict[str, Any]]) -> list[str]:
    unredacted: list[str] = []
    for idx, entry in enumerate(entries):
        for k, v in entry.items():
            if v != "<REDACTED>":
                unredacted.append(f"entry[{idx}] key={k}")
                break
    return unredacted


def validate_entry(src: dict[str, Any], is_template: bool) -> tuple[list[str], list[str], str | None]:
    errors: list[str] = []
    warnings: list[str] = []

    title = src.get("title", "")
    tags = src.get("tags") or []
    keys = set(src.get("output_keys") or [])

    if not tags:
        errors.append("missing tags")
        return errors, warnings, None

    ns_map: dict[str, list[str]] = defaultdict(list)
    for tag in tags:
        if ":" not in tag:
            errors.append(f"tag missing namespace: {tag!r}")
            continue
        ns, val = tag.split(":", 1)
        if ns in LEGACY_NAMESPACES:
            errors.append(f"legacy tag namespace {ns!r} in {tag!r} (migrate to new schema)")
            continue
        if ns not in VALID_NAMESPACES:
            errors.append(f"unknown tag namespace {ns!r} in {tag!r}")
            continue
        allowed = VALID_NAMESPACES[ns]
        if allowed is None:
            if not re.match(r"^[a-z0-9][a-z0-9-]*$", val):
                errors.append(f"invalid slug for {ns}: {tag!r}")
        elif val not in allowed:
            errors.append(f"invalid value for {ns}: {tag!r}")
        ns_map[ns].append(val)

    types = ns_map.get("type", [])
    had_invalid_type = any(e.startswith("invalid value for type:") for e in errors)
    primaries = [t for t in types if t in PRIMARY_TYPES]
    stackables = [t for t in types if t in STACKABLE_TYPES]

    anchor: str | None = None
    if len(primaries) > 1:
        errors.append(f"multiple primary types: {primaries}")
    elif len(primaries) == 1:
        anchor = primaries[0]
        if "totp" in stackables and anchor != "login":
            errors.append(f"type:totp can only stack on type:login (found on type:{anchor})")
        if "passkey" in stackables and anchor != "login":
            errors.append(f"type:passkey can only stack on type:login (found on type:{anchor})")
        if "pin" in stackables and anchor not in {"login", "card"}:
            errors.append(f"type:pin can only stack on type:login or type:card (found on type:{anchor})")
    else:
        if stackables == ["passkey"]:
            anchor = "passkey"
        elif stackables == ["pin"]:
            anchor = "pin"
        elif not had_invalid_type:
            if not types:
                errors.append("missing type: anchor")
            else:
                errors.append(f"invalid standalone stackable types: {stackables}")

    if anchor and anchor in MATRIX_RULES:
        rule = MATRIX_RULES[anchor]
        for req_ns in rule["must"]:
            if req_ns not in ns_map:
                errors.append(f"type:{anchor} requires {req_ns}: tag")
        for forb_ns in rule["forbid"]:
            if forb_ns in ns_map:
                errors.append(f"type:{anchor} forbids {forb_ns}: tag (found {ns_map[forb_ns]})")
        for ns_key, allowed_key in (("env", "env_allowed"), ("auth", "auth_allowed"), ("cat", "cat_allowed"), ("loc", "loc_allowed")):
            if allowed_key in rule and ns_key in ns_map:
                bad = [v for v in ns_map[ns_key] if v not in rule[allowed_key]]
                if bad:
                    errors.append(f"type:{anchor} invalid {ns_key}: values {bad} (expected {sorted(rule[allowed_key])})")
        if anchor == "pin" and primaries == [] and "hw" in ns_map and "local" not in ns_map.get("env", []):
            errors.append("standalone type:pin with hw: requires env:local")
        if anchor == "pin" and primaries == [] and not ({"env", "hw"} & set(ns_map)):
            errors.append("standalone type:pin requires at least one context tag (env: or hw:)")
        if anchor == "recovery" and not ({"env", "hw", "loc"} & set(ns_map)):
            errors.append("type:recovery requires at least one context tag (env:, hw:, or loc:)")
        if anchor == "card" and "pin" not in stackables:
            warnings.append("type:card without type:pin (expected only for virtual/PIN-less cards)")

    # Bidirectional tool & factor invariants
    if "otp" in keys and "totp" not in stackables:
        errors.append("has 'otp' attribute without type:totp tag")
    if "totp" in stackables and "otp" not in keys and not is_template:
        errors.append("has type:totp tag without 'otp' attribute")

    has_passkey_attr = any(k.startswith("KPEX_PASSKEY_") for k in keys)
    if has_passkey_attr and "passkey" not in types:
        errors.append("has KPEX_PASSKEY_* attribute without type:passkey tag")
    if "passkey" in types and not has_passkey_attr and not is_template:
        errors.append("has type:passkey tag without KPEX_PASSKEY_* attributes")

    pin_attrs = sorted(k for k in keys if k.startswith("pin_"))
    if pin_attrs and "pin" not in stackables:
        errors.append(f"has {pin_attrs} without stacked type:pin tag")
    if "pin" in stackables and primaries and not pin_attrs and not is_template:
        errors.append("has stacked type:pin without pin_* attribute")
    if anchor == "pin" and primaries == [] and pin_attrs:
        errors.append(f"standalone type:pin must store PIN in Password, not {pin_attrs}")

    env_attrs = sorted(k for k in keys if k.startswith("env:"))
    if env_attrs and "dotenv" not in ns_map.get("app", []):
        errors.append(f"has {env_attrs} attribute(s) without app:dotenv tag")
    if "dotenv" in ns_map.get("app", []) and not env_attrs and not is_template:
        warnings.append("has app:dotenv tag without any env:* attributes")

    # Required & conditional attributes by type
    if anchor and not is_template:
        for req_attr in REQUIRED_ATTRS_BY_TYPE.get(anchor, []):
            if req_attr not in keys:
                errors.append(f"type:{anchor} missing required attribute {req_attr!r}")
        if anchor == "card" and "pin" in stackables and "pin_card" not in keys:
            errors.append("type:card with stacked type:pin missing required attribute 'pin_card'")
        if anchor == "ssh" and "key" in ns_map.get("auth", []) and "ssh_identity_file" not in keys:
            errors.append("type:ssh with auth:key missing required attribute 'ssh_identity_file'")
        if anchor == "keypair" and "ssh-config" in ns_map.get("app", []) and "keypair_pub_attachment" not in keys:
            errors.append("type:keypair with app:ssh-config missing required attribute 'keypair_pub_attachment'")
        if anchor == "login" and "sso" in ns_map.get("auth", []) and "auth_sso_provider" not in keys:
            errors.append("type:login with auth:sso missing required attribute 'auth_sso_provider'")
        if anchor == "api":
            auth_modes = set(ns_map.get("auth", []))
            if auth_modes & {"bearer", "header"}:
                for req_attr in ("api_base_url", "auth_header", "auth_value"):
                    if req_attr not in keys:
                        errors.append(f"type:api with auth:{sorted(auth_modes)[0]} missing required attribute {req_attr!r}")
            elif "query" in auth_modes:
                for req_attr in ("api_base_url", "api_query_param"):
                    if req_attr not in keys:
                        errors.append(f"type:api with auth:query missing required attribute {req_attr!r}")
            elif "basic" in auth_modes and "api_base_url" not in keys:
                errors.append("type:api with auth:basic missing required attribute 'api_base_url'")
        if anchor == "mcp":
            if "mcp_command" not in keys and "mcp_url" not in keys:
                errors.append("type:mcp requires 'mcp_command' (stdio) or 'mcp_url' (http/sse)")
            if "auth_header" in keys and "auth" not in ns_map:
                errors.append("type:mcp with 'auth_header' requires auth: tag")

    # Custom attribute naming & tag-locked prefix check
    allowed_prefixes = ALLOWED_PREFIXES_BY_TYPE.get(anchor or "", ())
    if "pin" in stackables:
        allowed_prefixes = allowed_prefixes + ("pin_",)
    if "auth" in ns_map:
        allowed_prefixes = allowed_prefixes + ("auth_",)

    for k in sorted(keys):
        if k in BUILTIN_KEYS or is_tool_managed(k) or k.startswith("env:"):
            continue
        if looks_like_attachment(k, anchor):
            continue
        if k == "pin":
            errors.append("forbidden bare 'pin' attribute (use pin_auth/pin_security/pin_card or Password)")
            continue
        if k == "Algorithm":
            errors.append("legacy 'Algorithm' attribute (use 'keypair_algorithm')")
            continue
        if k == "expiry_date" or k.endswith("_expiry_date"):
            errors.append(f"forbidden custom expiry attribute {k!r} (use KeePassXC native Entry Expiration)")
            continue
        if not is_snake_case(k):
            errors.append(f"non-snake_case custom attribute {k!r}")
            continue
        if anchor and allowed_prefixes and not k.startswith(allowed_prefixes):
            msg = f"attribute {k!r} does not match tag-locked prefixes {allowed_prefixes} for type:{anchor}"
            if anchor == "login":
                warnings.append(msg)
            else:
                errors.append(msg)

    # Naming grammar check (skip Templates/[Template] *)
    if not is_template and anchor and anchor in KIND_BY_TYPE:
        expected_kind = KIND_BY_TYPE[anchor]
        if " - " not in title:
            errors.append(f"title {title!r} missing ' - ' hierarchy (expected <Kind> {expected_kind!r})")
        else:
            parts = [p.strip() for p in title.split(" - ")]
            if any(p == "" for p in parts):
                errors.append(f"title {title!r} contains empty ' - ' segment")
            elif expected_kind not in parts[1:]:
                errors.append(f"title {title!r} missing canonical <Kind> {expected_kind!r} for type:{anchor}")

    return errors, warnings, anchor


def validate_inventory(data: dict[str, Any], include_templates: bool = False) -> dict[str, Any]:
    sources = data.get("sources") or []
    entries = data.get("entries") or []
    if len(sources) != len(entries):
        raise ValueError(f"sources ({len(sources)}) and entries ({len(entries)}) length mismatch")

    unredacted = verify_redacted(entries)
    if unredacted:
        raise ValueError(f"refusing unredacted input ({unredacted[0]})")

    results: list[dict[str, Any]] = []
    title_paths: dict[str, list[str]] = defaultdict(list)
    type_counts: Counter[str] = Counter()
    skipped_recycle = 0
    skipped_templates = 0

    for src in sources:
        path = src.get("path", "")
        top = path.split("/", 1)[0] if path else ""
        if top == "Recycle Bin":
            skipped_recycle += 1
            continue
        is_template = top == "Templates"
        if is_template and not include_templates:
            skipped_templates += 1
            continue

        errors, warnings, anchor = validate_entry(src, is_template=is_template)
        type_counts[anchor or "NONE"] += 1
        if not is_template:
            title_paths[src.get("title", "")].append(path)
        if errors or warnings:
            results.append({
                "path": path,
                "title": src.get("title", ""),
                "type": anchor,
                "errors": errors,
                "warnings": warnings,
            })

    duplicate_titles = {t: paths for t, paths in sorted(title_paths.items()) if len(paths) > 1}
    error_entries = sum(1 for r in results if r["errors"])
    warning_entries = sum(1 for r in results if r["warnings"])
    total_errors = sum(len(r["errors"]) for r in results) + len(duplicate_titles)
    total_warnings = sum(len(r["warnings"]) for r in results)

    return {
        "summary": {
            "total_in_export": len(sources),
            "validated": sum(type_counts.values()),
            "skipped_recycle_bin": skipped_recycle,
            "skipped_templates": skipped_templates,
            "entries_with_errors": error_entries,
            "entries_with_warnings": warning_entries,
            "total_errors": total_errors,
            "total_warnings": total_warnings,
            "duplicate_titles": len(duplicate_titles),
            "type_distribution": dict(sorted(type_counts.items())),
        },
        "duplicate_titles": duplicate_titles,
        "findings": results,
    }


def format_text(report: dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        "KeePass Vault Compliance Report",
        "================================",
        f"Validated entries   : {s['validated']} (skipped Recycle Bin: {s['skipped_recycle_bin']}, Templates: {s['skipped_templates']})",
        f"Entries with errors : {s['entries_with_errors']} (total errors: {s['total_errors']})",
        f"Entries w/ warnings : {s['entries_with_warnings']} (total warnings: {s['total_warnings']})",
        f"Duplicate titles    : {s['duplicate_titles']}",
        "",
    ]
    if report["duplicate_titles"]:
        lines.append("Duplicate Active Titles:")
        for title, paths in report["duplicate_titles"].items():
            lines.append(f"  - {title!r}: {paths}")
        lines.append("")

    if report["findings"]:
        lines.append("Entry Findings:")
        for item in report["findings"]:
            lines.append(f"  [{item['path']}] (type:{item['type'] or 'NONE'})")
            for err in item["errors"]:
                lines.append(f"    ERROR: {err}")
            for warn in item["warnings"]:
                lines.append(f"    WARN : {warn}")
    else:
        lines.append("All validated entries are 100% compliant.")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate redacted cloakenv KeePass inventory JSON.")
    parser.add_argument("--input", required=True, help="Path to redacted JSON from `cloakenv inspect template ... -o json`")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Output format (default: text)")
    parser.add_argument("--include-templates", action="store_true", help="Include Templates/ group entries")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as errors (non-zero exit)")
    args = parser.parse_args()

    raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
    try:
        report = validate_inventory(raw, include_templates=args.include_templates)
    except ValueError as exc:
        print(f"Validation aborted: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(format_text(report), end="")

    s = report["summary"]
    if s["total_errors"] > 0 or (args.strict and s["total_warnings"] > 0):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
