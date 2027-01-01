## Two-feed status aggregation

Pass approved static origins and paths to status_summary.summarize(sources, tokens). Supply a private bearer token per source at runtime. Each provider must return exactly one boolean named available. The two sequential requests use three-second HTTP timeouts. Bound the total operation at the caller. A malformed feed fails the entire result. Never forward untrusted URLs or serve partial success.

Use examples/external-api.json for synthetic settings and contracts/external-api.schema.json for the result contract. Evidence covers a simulated provider only.
