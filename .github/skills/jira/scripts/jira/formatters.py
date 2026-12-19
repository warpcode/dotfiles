from .metrics import calculate_metrics

# Pre-allocated set constant at module level for O(1) block type testing
NEWLINE_BLOCK_TYPES = {"paragraph", "heading", "listItem", "tableCell"}


def _flatten_adf_list(node, parts):
    """Helper function to append ADF content to a list of parts with type safety and null guards."""
    if isinstance(node, dict):
        node_type = node.get("type")
        if node_type == "text":
            text = node.get("text")
            if isinstance(text, str) and text:
                parts.append(text)
        elif node_type == "hardBreak":
            parts.append("\n")
        elif node_type == "inlineCard":
            attrs = node.get("attrs")
            if isinstance(attrs, dict):
                url = attrs.get("url")
                if isinstance(url, str) and url:
                    parts.append(url)
        elif node_type == "mention":
            attrs = node.get("attrs")
            if isinstance(attrs, dict):
                text = attrs.get("text")
                if isinstance(text, str) and text:
                    parts.append(text)
        elif node_type in NEWLINE_BLOCK_TYPES:
            content = node.get("content")
            if content:
                _flatten_adf_list(content, parts)
            parts.append("\n")
        elif "content" in node:
            _flatten_adf_list(node["content"], parts)
    elif isinstance(node, list):
        for item in node:
            _flatten_adf_list(item, parts)

def flatten_adf(node):
    """Recursive function to handle nested ADF (Atlassian Document Format) content."""
    parts = []
    _flatten_adf_list(node, parts)
    return "".join(parts)

def process_issue(issue, requested_expands, full_issue=False, status_map=None):
    """Replicates the ISSUE_PROCESSOR_JQ logic for a single issue and adds statistical metrics."""
    fields = issue.get("fields") or {}

    # Extract comments
    comment_data = fields.get("comment") or {}
    comments = []
    for c in (comment_data.get("comments") or []):
        comments.append({
            "author": (c.get("author") or {}).get("displayName"),
            "created": c.get("created"),
            "updated": c.get("updated"),
            "body": flatten_adf(c.get("body")).rstrip("\n")
        })

    # Extract assignee and parent safely
    assignee_data = fields.get("assignee")
    assignee_name = assignee_data.get("displayName") if assignee_data else "Unassigned"

    parent_data = fields.get("parent")
    parent_key = parent_data.get("key") if parent_data else None

    result = {
        "id": issue.get("id"),
        "key": issue.get("key"),
        "parent": parent_key,
        "type": (fields.get("issuetype") or {}).get("name"),
        "summary": fields.get("summary"),
        "description": flatten_adf(fields.get("description")).rstrip("\n"),
        "comment": {
            "total": comment_data.get("total", 0),
            "comments": comments
        },
        "assignee": assignee_name,
        "status": (fields.get("status") or {}).get("name"),
        "priority": (fields.get("priority") or {}).get("name"),
        "labels": fields.get("labels") or [],
        "components": [comp.get("name") for comp in (fields.get("components") or []) if isinstance(comp, dict)],
        "created": fields.get("created"),
        "updated": fields.get("updated")
    }

    # Statistical Metrics (Advanced Reporting)
    metrics = calculate_metrics(issue, status_map)
    if metrics:
        result["metrics"] = metrics

    # Handle requested expands
    for expand_key in requested_expands:
        if expand_key in issue:
            val = issue[expand_key]
            if expand_key == "changelog":
                processed_histories = []
                val = val or {}
                for h in (val.get("histories") or []):
                    items = []
                    for item in (h.get("items") or []):
                        items.append({
                            "field": item.get("field"),
                            "fieldId": item.get("fieldId"),
                            "from": item.get("from"),
                            "fromString": item.get("fromString"),
                            "to": item.get("to"),
                            "toString": item.get("toString")
                        })
                    author_obj = h.get("author") or {}
                    processed_histories.append({
                        "id": h.get("id"),
                        "author": author_obj.get("displayName"),
                        "author_id": author_obj.get("accountId"),
                        "created": h.get("created"),
                        "items": items
                    })
                result["changelog"] = {"histories": processed_histories}
            elif expand_key == "transitions":
                result["transitions"] = [
                    {
                        "transitionId": t.get("id"),
                        "transitionname": t.get("name"),
                        "statusId": (t.get("to") or {}).get("id"),
                        "statusName": (t.get("to") or {}).get("name"),
                        "hasScreen": t.get("hasScreen"),
                        "isGlobal": t.get("isGlobal"),
                        "isInitial": t.get("isInitial"),
                        "isAvailable": t.get("isAvailable"),
                        "isConditional": t.get("isConditional"),
                        "isLooped": t.get("isLooped")
                    }
                    for t in (val or [])
                ]
            else:
                result[expand_key] = val

    if full_issue:
        result["original"] = issue

    return result
