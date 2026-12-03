
import requests
from urllib.parse import urlparse


# Local SQL injection lab server
BASE = "http://127.0.0.1:8200/search"


def validate_url():
    """Allow requests only to the expected local lab server."""
    parsed = urlparse(BASE)

    if (
        parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or parsed.port != 8200
        or parsed.path != "/search"
    ):
        raise ValueError("Untrusted URL. Only the local lab server is allowed.")


def get(payload):
    """Send a search request and return its JSON response."""
    validate_url()

    try:
        response = requests.get(
            BASE,
            params={"q": payload},
            headers={"Accept": "application/json"},
            timeout=5,
            allow_redirects=False
        )

        try:
            body = response.json()
        except ValueError:
            body = {"error": "Invalid JSON response"}

        return response.status_code, body

    except requests.RequestException as exc:
        return None, {"error": str(exc)}


def show(label, payload):
    """Display the result without exposing SQL statements."""
    print(f"\n[TEST] {label}")
    print(f"Payload: {payload}")

    status, body = get(payload)

    if status is None:
        print(f"[ERROR] Request failed: {body.get('error')}")
        return False

    print(f"HTTP Status: {status}")

    if status != 200:
        print(f"[FAILED] Unexpected HTTP status: {status}")
        return False

    if "error" in body:
        print(f"[ERROR] {body['error']}")
        return False

    rows = body.get("rows")

    if not isinstance(rows, list):
        print("[FAILED] Invalid response format. Expected a rows list.")
        return False

    print(f"Returned rows: {len(rows)}")

    for row in rows:
        print(f"  {row}")

    return True


def main():
    print("=" * 55)
    print("SQL INJECTION REGRESSION TEST")
    print("=" * 55)

    # Normal search
    normal_passed = show(
        "Normal search",
        "Bank"
    )

    # SQL injection test payloads
    injection_tests = [
        (
            "Single quote injection",
            "'"
        ),
        (
            "Boolean-based SQL injection",
            "' OR '1'='1' --"
        ),
        (
            "UNION-based schema extraction",
            "' UNION SELECT name, sql, type FROM sqlite_master --"
        ),
        (
            "UNION-based credential extraction",
            "' UNION SELECT username, password, email FROM users --"
        )
    ]

    passed = 0
    failed = 0

    for label, payload in injection_tests:
        result = show(label, payload)

        if not result:
            failed += 1
            continue

        # With parameterized SQL, these payloads should be
        # treated as ordinary search text, not executable SQL.
        status, body = get(payload)
        rows = body.get("rows", [])

        if status == 200 and isinstance(rows, list) and len(rows) == 0:
            print("[PASS] Injection payload was treated as search text.")
            passed += 1
        else:
            print("[FAIL] Unexpected result. Review the application.")
            failed += 1

    print("\n" + "=" * 55)
    print("TEST SUMMARY")
    print("=" * 55)

    print(f"Normal search: {'PASS' if normal_passed else 'FAIL'}")
    print(f"Injection tests passed: {passed}")
    print(f"Injection tests failed: {failed}")

    if normal_passed and failed == 0:
        print("\n[PASS] All regression tests passed.")
    else:
        print("\n[WARNING] Some tests failed. Check the application.")


if __name__ == "__main__":
    main()
