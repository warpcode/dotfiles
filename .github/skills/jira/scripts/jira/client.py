import base64
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from .utils import err

JIRA_API_VERSION = "3"


class JiraAPIError(RuntimeError):
    """Raised when a Jira REST request fails validation, network, or HTTP checks."""

class JiraClient:
    def __init__(self, url, user, token, verbose=False):
        self.url = url.rstrip("/")
        self.user = user
        self.token = token
        self.verbose = verbose
        auth_str = f"{user}:{token}"
        self.auth_header = f"Basic {base64.b64encode(auth_str.encode()).decode()}"

    def call(self, method, endpoint, payload=None, query_params=None):
        if urlsplit(endpoint).scheme or urlsplit(endpoint).netloc:
            raise JiraAPIError("Error: API endpoint must be relative to the configured Jira URL.")
        url = f"{self.url}/{endpoint.lstrip('/')}"

        if query_params:
            from urllib.parse import urlencode
            url = f"{url}?{urlencode(query_params)}"

        if self.verbose:
            err(f"Request: {method} /{endpoint.lstrip('/')}")
            if payload:
                err(f"Payload: {json.dumps(payload)}")

        data = json.dumps(payload).encode() if payload else None
        req = Request(url, data=data, method=method)
        req.add_header("Authorization", self.auth_header)
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json")

        try:
            with urlopen(req) as response:
                status_code = response.getcode()
                body = response.read().decode()
                if self.verbose:
                    err(f"HTTP Status: {status_code}")
                return json.loads(body) if body else {}
        except HTTPError as e:
            status_code = e.code
            body = e.read().decode()
            if self.verbose:
                err(f"HTTP Status: {status_code}")
                err(f"Response: {body}")

            error_map = {
                401: "Authentication failed (401).",
                403: "Forbidden (403).",
                404: "Not Found (404).",
                400: "Bad Request (400)."
            }
            raise JiraAPIError(error_map.get(status_code, f"Request failed with HTTP {status_code}."))
        except JiraAPIError:
            raise
        except Exception as e:
            raise JiraAPIError(f"Request failed: {str(e)}") from e

def get_status_map(client, project_key=None):
    """Fetch all statuses and their categories to build a mapping."""
    cache = getattr(client, "_status_map_cache", None)
    if not isinstance(cache, dict):
        cache = {}
        try:
            client._status_map_cache = cache
        except AttributeError:
            pass

    if project_key in cache:
        return cache[project_key].copy()

    if project_key:
        endpoint = f"rest/api/{JIRA_API_VERSION}/project/{project_key}/statuses"
        try:
            response = client.call("GET", endpoint)
            # Flatten statuses from all issue types efficiently
            status_map = {}
            for itype in response:
                statuses = itype.get("statuses")
                if not statuses:
                    continue
                for status in statuses:
                    name = status.get("name")
                    if name and name not in status_map:
                        cat = status.get("statusCategory")
                        status_map[name] = cat.get("name") if isinstance(cat, dict) else None
            cache[project_key] = status_map
            return status_map.copy()
        except Exception as exc:
            err(f"Warning: project status map lookup failed for {project_key}: {exc}")

    # Fallback to global status list
    endpoint = f"rest/api/{JIRA_API_VERSION}/status"
    try:
        response = client.call("GET", endpoint)
        status_map = {}
        for item in response:
            name = item.get("name")
            if name:
                cat = item.get("statusCategory")
                status_map[name] = cat.get("name") if isinstance(cat, dict) else None
        cache[project_key] = status_map
        return status_map.copy()
    except Exception as exc:
        err(f"Warning: global status map lookup failed: {exc}")
        try:
            client._status_map_error = str(exc)
        except AttributeError:
            pass
        return {}
