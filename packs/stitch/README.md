## Stitch handoff to the Django dashboard

Copy frontend/dashboard.mjs into the reviewed build. Serve the frontend through the same origin as /dashboard/ with a rendered Django CSRF form token. Use the existing login and POST logout forms. After login, read the rotated token on each write. Never persist tokens, add privileged keys or forward cookies to other origins.

Import dashboard and call dashboard().list(0). Render text safely. Pass the selected row's tags[id] from the list or tag from read(id) to save(id, {title, completed}, tag) or remove(id, tag). After create, load the returned offset. See contracts/dashboard.json. Keep drafts on timeout and 412, show a conflict and reconcile before retry. Redirect to login on 401, handle CSRF or permission 403 without assuming JSON, and distinguish 400 and 404. Use disabled submit controls until requests settle.

The module targets the session API. The starter read-only route and FastAPI Basic auth remain separate. A synthetic walkthrough provides local evidence. Verify a real export separately.
