import requests


class ApiClient:
    """Thin requests-based REST client: base URL + shared session +
    header/auth injection, so product-specific endpoint modules don't
    each reimplement URL joining and default headers."""

    def __init__(self, base_url: str, timeout: float = 10.0, headers: dict = None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        if headers:
            self.session.headers.update(headers)

    def set_auth_header(self, token: str, scheme: str = "Bearer") -> None:
        self.session.headers["Authorization"] = f"{scheme} {token}"

    def _url(self, path: str) -> str:
        return f"{self.base_url}/{path.lstrip('/')}"

    def get(self, path: str, **kwargs) -> requests.Response:
        return self.session.get(self._url(path), timeout=self.timeout, **kwargs)

    def post(self, path: str, **kwargs) -> requests.Response:
        return self.session.post(self._url(path), timeout=self.timeout, **kwargs)

    def put(self, path: str, **kwargs) -> requests.Response:
        return self.session.put(self._url(path), timeout=self.timeout, **kwargs)

    def delete(self, path: str, **kwargs) -> requests.Response:
        return self.session.delete(self._url(path), timeout=self.timeout, **kwargs)
