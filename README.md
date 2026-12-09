# apiverket — Official Python SDK for Swedish Government & Public Data APIs

Zero-dependency Python client for **[Apiverket](https://apiverket.se/en)** — one unified JSON REST API covering **46 Swedish public data sources (30+ government agencies and open registries, `280+` GET endpoints)** with preserved agency attribution (`meta.sources`).

Try every endpoint immediately with **zero signup** using the built-in public sandbox key (`sk_test_demo`), then switch to a free or production API key from [apiverket.se/login](https://apiverket.se/login).

## Installation

```bash
pip install apiverket
```

Requires Python 3.9+ and uses only the Python standard library (zero third-party runtime dependencies).

## Quickstart (Works Immediately Without an Account)

```python
from apiverket import ApiverketClient

# Uses APIVERKET_API_KEY env var if set, otherwise defaults to "sk_test_demo"
client = ApiverketClient()

# 1. Swedish company lookup (Bolagsverket & SCB Företagsregister)
company = client.company("556012-5790")
print(company.data)
print("Sources:", company.sources)

# 2. Weather by Swedish city name (SMHI)
weather = client.weather("stockholm")
print(weather.data)

# 3. Hourly SE1–SE4 electricity spot prices
se3 = client.electricity_prices("SE3")
print(se3.data)

# 4. Call any of the 280+ OpenAPI endpoints directly
elevation = client.get("/v1/geo/elevation", {"lat": 59.3293, "lon": 18.0686})
print(elevation.data)
```

## Covered Swedish Public Data Sources & Government Agencies (46 Sources / 30+ Agencies)

| Agency / Source | Common Python Call | Documentation |
| --- | --- | --- |
| **Bolagsverket & SCB Company Register** | `client.company("556012-5790")` / `client.search_companies("Volvo")` | [Bolagsverket API](https://apiverket.se/en/data-sources/bolagsverket) · [Guide](https://apiverket.se/guides/swedish-company-data-api) |
| **SMHI Weather, Warnings & Pollen** | `client.weather("stockholm")` / `client.get("/v1/pollen/forecast")` | [SMHI API](https://apiverket.se/en/data-sources/smhi) · [Guide](https://apiverket.se/guides/swedish-weather-api) |
| **SCB (Statistics Sweden)** | `client.population("0180")` / `client.cpi()` | [SCB API](https://apiverket.se/en/data-sources/scb) · [Guide](https://apiverket.se/guides/scb-statistics-api) |
| **Electricity Spot Prices (SE1–SE4) & Svenska kraftnät** | `client.electricity_prices("SE3")` / `client.power_grid_status()` | [Electricity Prices API](https://apiverket.se/en/data-sources/elpriser) · [Guide](https://apiverket.se/guides/swedish-electricity-price-api) |
| **Trafikverket & Trafiklab** | `client.train_departures("Cst")` / `client.traffic_incidents()` | [Trafikverket API](https://apiverket.se/en/data-sources/trafikverket) · [Guide](https://apiverket.se/guides/trafikverket-train-traffic-api) |
| **Riksdagen & SFS Statutes** | `client.parliament_bills()` / `client.sfs_laws(q="2018:218")` | [Riksdagen API](https://apiverket.se/en/data-sources/riksdagen) · [Guide](https://apiverket.se/guides/riksdagen-sfs-law-api) |
| **Sveriges riksbank** | `client.policy_rates()` / `client.currency("EUR_SEK")` | [Riksbanken API](https://apiverket.se/en/data-sources/riksbanken) |
| **Skatteverket & EU VIES** | `client.get("/v1/tax/tables", {"year": 2025})` / `client.validate_vat("SE556012579001")` | [Skatteverket API](https://apiverket.se/en/data-sources/skatteverket) · [EU VIES API](https://apiverket.se/en/data-sources/vies) |
| **Lantmäteriet** | `client.get("/v1/geo/elevation", {"lat": 59.3293, "lon": 18.0686})` | [Lantmäteriet API](https://apiverket.se/en/data-sources/lantmateriet) |
| **Arbetsförmedlingen / JobTech** | `client.jobs("utvecklare", municipality="Stockholm")` | [Arbetsförmedlingen API](https://apiverket.se/en/data-sources/arbetsformedlingen) |
| **Polisen & Brå** | `client.police_events(location="Stockholm")` / `client.get("/v1/crime")` | [Polisen API](https://apiverket.se/en/data-sources/polisen) · [Brå API](https://apiverket.se/en/data-sources/bra) |
| **Kolada (290 Municipalities)** | `client.get("/v1/municipalities/0180/kpi/N01951")` | [Kolada API](https://apiverket.se/en/data-sources/kolada) |

Browse all **46 Swedish data sources** at [apiverket.se/en/data-sources](https://apiverket.se/en/data-sources) (Swedish: [apiverket.se/data-sources](https://apiverket.se/data-sources)) and the full OpenAPI 3.1 reference at [apiverket.se/docs](https://apiverket.se/docs).

## Error Handling

```python
from apiverket import ApiverketClient, ApiverketError

client = ApiverketClient()

try:
    client.get("/v1/unknown-endpoint")
except ApiverketError as err:
    print(err.status_code, err.code, err.message)
    if err.guidance:
        print("Suggested action:", err.guidance)
```

## AI Assistants & MCP Integration

Building with Claude, Cursor, or VS Code? Connect the official MIT-licensed MCP server alongside this SDK:

```bash
npx -y apiverket-mcp-server
```

Learn more at [apiverket.se/en/integrations/mcp](https://apiverket.se/en/integrations/mcp) and [github.com/vinvuk/apiverket-mcp](https://github.com/vinvuk/apiverket-mcp).

## License

MIT © Cuon Aktiebolag ([apiverket.se](https://apiverket.se/en))
