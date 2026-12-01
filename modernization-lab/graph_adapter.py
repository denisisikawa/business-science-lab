"""Read-only Graph mapping; transport/token acquisition belong to the host.

No live requests or tokens are created by this module. Never blindly retry writes.
"""
from urllib.parse import quote, urlsplit


class Throttled(RuntimeError):
    def __init__(self, retry_after):
        super().__init__("Graph throttled; schedule a later attempt")
        self.retry_after = retry_after


def read_synthetic_items(site_id, list_id, transport, max_pages=10):
    """transport(url) -> (status, headers, JSON). Host attaches access token securely."""
    url = ("https://graph.microsoft.com/v1.0/sites/" + quote(site_id, safe="")
           + "/lists/" + quote(list_id, safe="") + "/items?expand=fields")
    rows, seen = [], set()
    for _ in range(max_pages):
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.netloc != "graph.microsoft.com" or url in seen:
            raise ValueError("Unsafe or repeated Graph pagination URL")
        seen.add(url)
        status, headers, data = transport(url)
        if status == 429:
            delay = next((v for k, v in headers.items() if k.lower() == "retry-after"), "30")
            raise Throttled(delay)
        if status != 200:
            raise RuntimeError(f"Graph HTTP {status}; response body deliberately omitted")
        for item in data["value"]:
            fields = item["fields"]
            if fields.get("Synthetic") is not True:
                raise ValueError("Only explicitly synthetic records are accepted")
            attempts = fields["Attempts"]
            if isinstance(attempts, bool) or not isinstance(attempts, (int, float)) or not 0 <= attempts <= 3 or int(attempts) != attempts:
                raise ValueError("Invalid Attempts")
            if fields["Status"] not in {"pending", "retry", "succeeded", "dead", "deleted"}:
                raise ValueError("Invalid Status")
            rows.append({"status": fields["Status"], "attempts": int(attempts), "synthetic": True})
        url = data.get("@odata.nextLink")
        if not url:
            return rows
    raise ValueError("Page limit exceeded; no partial dataset returned")
