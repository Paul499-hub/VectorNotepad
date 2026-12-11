import json
from getpass import getpass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main():
    # Check if unlock is needed
    request = Request(
        "http://127.0.0.1:8000/",
        method="GET",
    )
    with urlopen(request, timeout=300) as response:
        result = json.load(response)
    if not result["locked"]:
        return
    # Enter unlock flow
    password = getpass("Enter password: ")
    request = Request(
        "http://127.0.0.1:8000/unlock",
        data=json.dumps({"password": password}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=300) as response:
            result = json.load(response)
    except HTTPError as error:
        raise SystemExit(f"Could not unlock Venote (HTTP {error.code}).") from None
    if result.get("locked") is not False:
        raise SystemExit("Unlock failed...")
    print("Unlocked")
    

if __name__ == "__main__":
    main()