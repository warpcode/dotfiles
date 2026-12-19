from ..utils import emit_json

def cmd_users(client, args):
    endpoint = "rest/api/3/user/search"
    out_path = getattr(args, "out", None)
    if args.project:
        endpoint = "rest/api/3/user/assignable/search"

    query_params = {"maxResults": args.max_results}
    if args.query:
        query_params["query"] = args.query
    if args.project:
        query_params["project"] = args.project
    if args.expand:
        query_params["expand"] = args.expand

    response = client.call("GET", endpoint, query_params=query_params)

    if args.raw:
        emit_json(response, out_path)
        return

    if args.exact and args.query:
        q = args.query.lower()
        response = [u for u in response if u.get("displayName", "").lower() == q or u.get("emailAddress", "").lower() == q]

    if args.full:
        emit_json(response, out_path)
    else:
        result = {u["accountId"]: u["displayName"] for u in response}
        emit_json(result, out_path)
