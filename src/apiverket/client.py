from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping

SANDBOX_API_KEY = "sk_test_demo"
DEFAULT_BASE_URL = "https://apiverket.se"


class ApiverketError(Exception):
    """Raised when the Apiverket API returns a non-2xx HTTP status."""

    def __init__(
        self,
        status_code: int,
        message: str,
        *,
        code: str | None = None,
        guidance: Mapping[str, Any] | None = None,
        body: Any = None,
    ) -> None:
        super().__init__(f"HTTP {status_code}: {message}")
        self.status_code = status_code
        self.code = code
        self.message = message
        self.guidance = dict(guidance) if guidance else None
        self.body = body


@dataclass(frozen=True)
class ApiverketResponse:
    """Normalized Apiverket envelope (`data` + `meta` with `meta.sources` provenance)."""

    data: Any
    meta: dict[str, Any]
    raw: dict[str, Any]

    @property
    def sources(self) -> list[dict[str, Any]]:
        sources = self.meta.get("sources")
        return list(sources) if isinstance(sources, list) else []

    @property
    def mode(self) -> str | None:
        mode = self.meta.get("mode")
        return str(mode) if mode is not None else None


class ApiverketClient:
    """Zero-dependency Python client for Apiverket (https://apiverket.se/en).

    Defaults to the `APIVERKET_API_KEY` environment variable, or the zero-signup
    public sandbox key `sk_test_demo` when no key is configured.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 15.0,
        user_agent: str = "apiverket-python/0.1.0",
    ) -> None:
        resolved_key = api_key or os.environ.get("APIVERKET_API_KEY") or SANDBOX_API_KEY
        self.api_key = resolved_key.strip()
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.user_agent = user_agent

    def get(
        self,
        path: str,
        params: Mapping[str, Any] | None = None,
    ) -> ApiverketResponse:
        """Perform an authenticated GET request against any `/v1/...` Apiverket endpoint."""
        normalized_path = path if path.startswith("/") else f"/{path}"
        url = f"{self.base_url}{normalized_path}"
        if params:
            filtered = {
                k: str(v).lower() if isinstance(v, bool) else str(v)
                for k, v in params.items()
                if v is not None
            }
            if filtered:
                sep = "&" if "?" in url else "?"
                url = f"{url}{sep}{urllib.parse.urlencode(filtered)}"

        req = urllib.request.Request(
            url,
            method="GET",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json",
                "User-Agent": self.user_agent,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw_bytes = resp.read()
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            parsed: Any = None
            try:
                parsed = json.loads(err_body)
            except ValueError:
                pass
            err_obj = parsed.get("error", {}) if isinstance(parsed, dict) else {}
            msg = err_obj.get("message") or exc.reason or "Apiverket request failed"
            raise ApiverketError(
                exc.code,
                str(msg),
                code=err_obj.get("code"),
                guidance=err_obj.get("guidance"),
                body=parsed if parsed is not None else err_body,
            ) from exc

        payload = json.loads(raw_bytes.decode("utf-8"))
        if isinstance(payload, dict) and "data" in payload:
            meta = payload.get("meta")
            return ApiverketResponse(
                data=payload["data"],
                meta=meta if isinstance(meta, dict) else {},
                raw=payload,
            )
        return ApiverketResponse(data=payload, meta={}, raw={"data": payload})

    # --- High-intent convenience helpers across Swedish public agencies ---

    def company(self, organization_number: str) -> ApiverketResponse:
        """Look up a Swedish company by 10-digit organization number (Bolagsverket & SCB)."""
        digits = re.sub(r"\D", "", organization_number)
        if not digits:
            raise ValueError("organization_number must contain digits")
        return self.get(f"/v1/companies/{digits}")

    def search_companies(self, query: str, **params: Any) -> ApiverketResponse:
        """Search Swedish companies by name (`/v1/companies/search`)."""
        return self.get("/v1/companies/search", {"q": query, **params})

    def validate_vat(self, vat_number: str) -> ApiverketResponse:
        """Validate an EU/Swedish VAT number via EU VIES (`/v1/vat/validate/{vatNumber}`)."""
        cleaned = re.sub(r"[\s-]+", "", vat_number).upper()
        return self.get(f"/v1/vat/validate/{urllib.parse.quote(cleaned, safe='')}")

    def weather(self, city: str = "stockholm") -> ApiverketResponse:
        """Fetch current weather and summary forecast from SMHI by Swedish city name."""
        return self.get(f"/v1/weather/{urllib.parse.quote(city.strip(), safe='')}")

    def electricity_prices(
        self, area: str = "SE3", *, date: str | None = None
    ) -> ApiverketResponse:
        """Fetch hourly Swedish day-ahead electricity spot prices (`SE1`–`SE4`)."""
        zone = area.strip().upper()
        return self.get(f"/v1/energy/electricity/{urllib.parse.quote(zone, safe='')}", {"date": date})

    def power_grid_status(self) -> ApiverketResponse:
        """Fetch live national transmission-grid operating status from Svenska kraftnät."""
        return self.get("/v1/power-grid/status")

    def population(self, municipality_code: str = "0180") -> ApiverketResponse:
        """Fetch official SCB population statistics for a 4-digit municipality code."""
        return self.get(f"/v1/population/{urllib.parse.quote(municipality_code.strip(), safe='')}")

    def cpi(self, **params: Any) -> ApiverketResponse:
        """Fetch Consumer Price Index (CPI/KPI) inflation series from SCB."""
        return self.get("/v1/prices/cpi", params)

    def policy_rates(self) -> ApiverketResponse:
        """Fetch Riksbank policy rate and interest-rate overview (`/v1/rates`)."""
        return self.get("/v1/rates")

    def currency(self, pair: str = "EUR_SEK") -> ApiverketResponse:
        """Fetch SEK exchange rate for a currency pair from Sveriges riksbank."""
        return self.get(f"/v1/currencies/{urllib.parse.quote(pair.strip().upper(), safe='')}")

    def train_departures(self, station_signature: str = "Cst", **params: Any) -> ApiverketResponse:
        """Fetch live train departures from Trafikverket by station signature (e.g. `Cst`, `G`, `M`)."""
        return self.get(
            f"/v1/transport/trains/{urllib.parse.quote(station_signature.strip(), safe='')}",
            params,
        )

    def traffic_incidents(self, **params: Any) -> ApiverketResponse:
        """Fetch road traffic disruptions and roadworks from Trafikverket Datex."""
        return self.get("/v1/transport/traffic", params)

    def parliament_bills(self, **params: Any) -> ApiverketResponse:
        """Search Swedish government bills (propositioner) from Sveriges riksdag."""
        return self.get("/v1/parliament/bills", params)

    def sfs_laws(self, **params: Any) -> ApiverketResponse:
        """Search the Swedish Code of Statutes (Svensk författningssamling, SFS)."""
        return self.get("/v1/parliament/sfs", params)

    def police_events(self, **params: Any) -> ApiverketResponse:
        """Fetch public incident notices from the Swedish Police Authority (Polisen)."""
        return self.get("/v1/police/events", params)

    def jobs(self, query: str, **params: Any) -> ApiverketResponse:
        """Search active Swedish job postings from Arbetsförmedlingen Platsbanken."""
        return self.get("/v1/jobs/search", {"q": query, **params})
