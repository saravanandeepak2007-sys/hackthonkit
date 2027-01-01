## Versioned server-sent state events

After authentication, call stream_state.state_frames(events, asset, last_revision) with the authorized asset and a validated cursor. Stream the returned bytes as text/event-stream. Each state event carries a revision ID. Stop on disconnect, recheck permissions, bound source waits, and reconnect with a validated Last-Event-ID. No public route is registered. Up to 50 frames per call. Use polling for ordinary lists. Bidirectional sockets require separate review.

Use examples/realtime.json for synthetic settings and kit_adapters/state.schema.json for the decoded event contract. Evidence covers local processing only.
