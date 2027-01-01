## Local dashboard

Use Django's SQLite setup below, including migrations, then run these commands from the generated project with its Python interpreter. Enter unique passwords interactively. The dashboard requires no staff privileges.

    python manage.py create_dashboard_user alice
    python manage.py create_dashboard_user bob
    python manage.py test
    python manage.py runserver 127.0.0.1:8001 --noreload

Open http://127.0.0.1:8001/dashboard/ in two separate browser profiles. Sign in as different users. Create, edit, complete and remove an item, reload after a restart, and verify that the second user cannot view, modify or delete the first user's items. Sign out and check that the next protected read returns 401. Use --read-only when creating a viewer.

Login uses Django's same-origin form at /dashboard/login/ and logout requires POST to /dashboard/logout/. Use the CSRF field from the authenticated page for writes. Login rotates it. Missing or rejected CSRF can return HTML 403 before JSON validation. See contracts/dashboard.json for the session API. Include both title and completed in writes. Titles are trimmed and limited to 120 characters. Request bodies are limited to 4096 bytes. The list returns at most 50 items per page. Send offset once as an unsigned decimal integer from 0 through 1000000. X-Has-Next reports whether another page exists. After creation, follow X-Item-Offset to the new item's page. Internal line breaks are preserved.

The dashboard sends the current quoted ETag in If-Match for updates and deletes. Use the ETag from an item response or its entry in the X-Item-ETags list header. On 412, refresh and reconcile the latest record before retrying. Unsaved titles and completion changes survive list refreshes and saves to other rows in this tab. When versions conflict, copy any draft you need before selecting Use saved version. Reloading the browser, signing out or losing access clears drafts. Legacy clients omitting If-Match retain unconditional writes. Only authorized owners can read or change items.

Local rehearsal only. No signup, recovery emails, login throttling or public hosting. Never expose a debug server. The original /api/v1/items stays read-only.

### Disposable demo and recovery

From the generated project, run python demo_dashboard.py with the prepared Django interpreter. It creates two synthetic users and separate checklists, tests logins, refuses cross-owner access and verifies both copies of a new SQLite backup. For a live local demo run python demo_dashboard.py --serve and set unique temporary passwords for Alice and Bob when prompted. Sign in as alice and bob in separate browser profiles. Stop with Ctrl+C. This disposable workflow always uses a private new database and discards it at exit. Use the database pack instructions separately for data that must persist.
