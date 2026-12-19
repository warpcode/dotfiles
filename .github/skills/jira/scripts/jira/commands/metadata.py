from ..client import JIRA_API_VERSION
from ..utils import emit_json

def cmd_fields(client, args):
    endpoint = f"rest/api/{JIRA_API_VERSION}/field"
    out_path = getattr(args, "out", None)
    response = client.call("GET", endpoint)

    if args.raw:
        emit_json(response, out_path)
        return

    if args.filter:
        f = args.filter.lower()
        response = [item for item in response if f in item.get("name", "").lower()]

    result = {item["id"]: item["name"] for item in response}
    emit_json(result, out_path)

def cmd_statuses(client, args):
    out_path = getattr(args, "out", None)
    if args.project:
        endpoint = f"rest/api/{JIRA_API_VERSION}/project/{args.project}/statuses"
        response = client.call("GET", endpoint)
        # Flatten statuses from all issue types while preserving insertion order.
        # 'not seen_add(...)' executes set.add() (returning None/falsy) when status ID is unseen.
        seen_ids = set()
        seen_add = seen_ids.add
        response = [
            status
            for itype in response
            for status in (itype.get("statuses") or [])
            if status["id"] not in seen_ids and not seen_add(status["id"])
        ]
    else:
        endpoint = f"rest/api/{JIRA_API_VERSION}/status"
        response = client.call("GET", endpoint)

    if args.raw:
        emit_json(response, out_path)
        return

    result = {
        item["id"]: {
            "name": item["name"],
            "category": (item.get("statusCategory") or {}).get("name")
        }
        for item in response
    }

    if args.category:
        cat = args.category.lower().replace(" ", "-")
        result = {
            k: v
            for k, v in result.items()
            if (v.get("category") or "").lower().replace(" ", "-") == cat
        }

    emit_json(result, out_path)

def cmd_types(client, args):
    endpoint = f"rest/api/{JIRA_API_VERSION}/issuetype"
    out_path = getattr(args, "out", None)
    response = client.call("GET", endpoint)
    if args.raw:
        emit_json(response, out_path)
        return
    result = {item["id"]: {"name": item["name"], "subtask": item.get("subtask")} for item in response}
    emit_json(result, out_path)

def cmd_priorities(client, args):
    endpoint = f"rest/api/{JIRA_API_VERSION}/priority"
    out_path = getattr(args, "out", None)
    response = client.call("GET", endpoint)
    if args.raw:
        emit_json(response, out_path)
        return
    result = {item["id"]: item["name"] for item in response}
    emit_json(result, out_path)

def cmd_resolutions(client, args):
    endpoint = f"rest/api/{JIRA_API_VERSION}/resolution"
    out_path = getattr(args, "out", None)
    response = client.call("GET", endpoint)
    if args.raw:
        emit_json(response, out_path)
        return
    result = {item["id"]: item["name"] for item in response}
    emit_json(result, out_path)

def cmd_projects(client, args):
    endpoint = f"rest/api/{JIRA_API_VERSION}/project"
    out_path = getattr(args, "out", None)
    response = client.call("GET", endpoint)
    if args.raw:
        emit_json(response, out_path)
        return
    result = {item["key"]: item["name"] for item in response}
    emit_json(result, out_path)
