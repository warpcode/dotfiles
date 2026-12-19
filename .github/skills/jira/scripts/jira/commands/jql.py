from ..client import JIRA_API_VERSION, get_status_map
from ..formatters import process_issue
from ..utils import die, emit_json

def cmd_jql(client, args):
    mandatory_fields = ["parent", "summary", "description", "status", "assignee", "issuetype", "comment", "created", "updated", "priority", "labels", "components"]
    fields_list = mandatory_fields
    if args.fields:
        fields_list = list(set(mandatory_fields + [f.strip() for f in args.fields.split(",") if f.strip()]))

    payload = {
        "jql": args.query,
        "maxResults": args.max_results,
        "fields": fields_list
    }

    requested_expands = [e.strip() for e in args.expand.split(",") if e.strip()]
    if requested_expands:
        payload["expand"] = ",".join(requested_expands)

    if args.param:
        for p in args.param:
            if '=' not in p:
                die(f"Error: --param requires key=value format (got: {p})")
            k, v = p.split('=', 1)
            # Try to convert to number if possible to match JQ behavior
            if v.isdigit():
                v = int(v)
            payload[k] = v

    endpoint = f"rest/api/{JIRA_API_VERSION}/search/jql"
    all_pages = getattr(args, "all_pages", False)
    out_path = getattr(args, "out", None)
    response = client.call("POST", endpoint, payload)

    if args.raw and not all_pages:
        emit_json(response, out_path)
        return

    status_map = None
    if not args.raw and "changelog" in requested_expands:
        status_map = get_status_map(client, args.project)

    raw_issues = list(response.get("issues") or [])
    gaps = []
    is_last = response.get("isLast")
    next_token = response.get("nextPageToken")
    if "isLast" not in response:
        gaps.append("pagination_unknown: Jira response omitted 'isLast'")

    seen_tokens = set()
    while all_pages and is_last is False and next_token:
        if next_token in seen_tokens:
            gaps.append(f"pagination_cycle: repeated nextPageToken {next_token}")
            break
        seen_tokens.add(next_token)
        page_payload = dict(payload)
        page_payload["nextPageToken"] = next_token
        page_resp = client.call("POST", endpoint, page_payload)
        raw_issues.extend(page_resp.get("issues") or [])
        if "isLast" not in page_resp:
            gaps.append("pagination_unknown: subsequent Jira page omitted 'isLast'")
            is_last = None
            next_token = None
            break
        is_last = page_resp.get("isLast")
        next_token = page_resp.get("nextPageToken")

    if args.raw:
        raw_output = {
            "isLast": is_last,
            "resultsOnPage": len(raw_issues),
            "nextPageToken": next_token,
            "issues": raw_issues,
        }
        if gaps:
            raw_output["gaps"] = gaps
        for expand_key in requested_expands:
            if expand_key in response:
                raw_output[expand_key] = response[expand_key]
        emit_json(raw_output, out_path)
        return

    status_err = getattr(client, "_status_map_error", None)
    if status_err:
        gaps.append(f"status_map_error: {status_err}")

    processed_issues = [
        process_issue(issue, requested_expands, args.full_issue, status_map)
        for issue in raw_issues
    ]
    output = {
        "isLast": is_last,
        "resultsOnPage": len(processed_issues),
        "nextPageToken": next_token,
        "issues": processed_issues,
    }
    if gaps:
        output["gaps"] = gaps
    # Include any top-level expands present in source
    for expand_key in requested_expands:
        if expand_key in response:
            output[expand_key] = response[expand_key]

    emit_json(output, out_path)
