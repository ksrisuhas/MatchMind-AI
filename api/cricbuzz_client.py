import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from api.cricbuzz_parser import listings, parse_match


class DataError(RuntimeError):
    """Safe for display to the user."""


class CricbuzzClient:
    HOST = "cricbuzz-cricket.p.rapidapi.com"

    def __init__(self, settings, session=None):
        key = settings.rapidapi_key.get_secret_value()
        if not key.strip():
            raise DataError("Set RAPIDAPI_KEY in .env or switch to Demo.")
        self.timeout = settings.api_timeout_seconds
        self.headers = {"X-RapidAPI-Host": self.HOST, "X-RapidAPI-Key": key}
        self.session = session or requests.Session()
        self.session.mount(
            "https://",
            HTTPAdapter(
                max_retries=Retry(
                    total=2,
                    backoff_factor=0.4,
                    allowed_methods={"GET"},
                    status_forcelist=[502, 503, 504],
                    respect_retry_after_header=False,
                    raise_on_status=False,
                )
            ),
        )

    def _get(self, path):
        try:
            response = self.session.get(
                f"https://{self.HOST}/{path}",
                headers=self.headers,
                timeout=self.timeout,
                allow_redirects=False,
            )
            if response.status_code in {401, 403}:
                raise DataError("Check the RapidAPI key and cricket subscription.")
            if response.status_code == 429:
                raise DataError("RapidAPI quota reached. Try again later or use Demo.")
            if response.status_code != 200:
                raise DataError(f"Cricket service returned HTTP {response.status_code}.")
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError
            return data
        except (requests.RequestException, ValueError) as error:
            raise DataError(
                "Could not read cricket data. Check the connection and retry."
            ) from error

    def matches(self, category):
        if category not in {"recent", "live", "upcoming"}:
            raise ValueError("Unknown match category")
        try:
            return listings(self._get(f"matches/v1/{category}"))
        except (TypeError, AttributeError) as error:
            raise DataError("Unexpected match list format.") from error

    def match(self, match_id):
        if not str(match_id).isdecimal() or int(match_id) < 1:
            raise ValueError("Invalid match ID")
        path = f"mcenter/v1/{match_id}"
        return parse_match(self._get(path), self._get(path + "/hscard"), match_id)
