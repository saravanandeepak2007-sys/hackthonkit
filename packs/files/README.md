## Bounded CSV temperature import

Use readings_csv.parse_readings(data, permitted) with raw bytes and a server-derived set of allowed asset IDs. Enforce a 64 KiB limit while reading the request. Accept only UTF-8 CSV with the exact asset,temperature_c header and 1–200 rows. Any bad or unauthorized row rejects the whole batch before persistence. Do not accept paths or arbitrary document formats.

Use examples/files.json for synthetic settings and contracts/files.schema.json for the result contract. Evidence covers local processing only.
