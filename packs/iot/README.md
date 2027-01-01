## Ordered device ingestion

Bind one DeviceFeed(asset, last_revision) per authorized sensor. Call feed.consume(message, persist) on a single consumer. The existing MQTT adapter enforces topic and retained-message checks. Commit the entire event with a unique asset and revision before acknowledging it. Rebuild the cursor from storage on restart. Configure certificate verification, broker ACLs and bounded reconnects separately. See kit_adapters/state.example.json.

The writer is synchronous. Return None or literal True only after committing the entire reading. Roll back and raise, or return False on failure. A failed call leaves the cursor unchanged. Retry the same reading after resolving the failure. Coroutines, scheduled work and other return values cannot confirm persistence. A second call during a write fails immediately. The in-process guard covers one feed only. Across workers, compare and update the per-asset revision in the same database transaction as the reading. Reconcile uncertain commit outcomes against storage before retrying. Acknowledge delivery only after consume succeeds.

Use examples/iot.json for synthetic settings and kit_adapters/state.schema.json for the accepted reading contract. Evidence covers a simulated provider only.
