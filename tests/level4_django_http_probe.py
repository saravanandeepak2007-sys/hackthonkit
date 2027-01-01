"""Child of the generated Django test. Expose only the selected HTTP pins."""

import json
import os
import secrets
import sys
from importlib.machinery import PathFinder
from importlib.metadata import DistributionFinder, MetadataPathFinder
from pathlib import Path


class PreparedHTTP:
    """Restrict the extra site directory to the declared modules and metadata."""

    def __init__(self, site):
        self.site = site
        pins = Path("kit_adapters/requirements.lock").read_text(encoding="ascii").splitlines()
        self.names = {pin.split("==")[0] for pin in pins}
        self.modules = {name.replace("-", "_") for name in self.names}

    def find_spec(self, fullname, path=None, target=None):
        if path is None and fullname in self.modules:
            return PathFinder.find_spec(fullname, [self.site])
        return None

    def find_distributions(self, context):
        if context.name in self.names:
            selected = DistributionFinder.Context(name=context.name, path=[self.site])
            return MetadataPathFinder.find_distributions(selected)
        return ()


def exercise():
    import httpx
    from assistant_reply import reply
    from status_summary import summarize
    from verify_projection import verify

    class Body(httpx.SyncByteStream):
        def __init__(self, value):
            self.value = value

        def __iter__(self):
            yield json.dumps(self.value).encode()

    def respond(request):
        if request.url.host == "127.0.0.1":
            value = {"done": True, "response": "fixture"}
        elif request.url.host == "demo.supabase.co":
            value = [{"id": int(request.headers["Authorization"] == "Bearer first")}]
        else:
            value = {"available": True}
        return httpx.Response(200, stream=Body(value), headers={"Content-Type": "application/json"})

    transport = httpx.MockTransport(respond)
    sources = json.loads(Path("examples/external-api.json").read_bytes())
    assert summarize(sources, dict.fromkeys(sources, "demo-key"), transport=transport)["available"]
    cfg = json.loads(Path("examples/ai.json").read_bytes())
    assert reply(**cfg, transport=transport)["answer"] == "fixture"
    assert verify(
        "demo.supabase.co",
        "items",
        "sb_publishable_fixture",
        ["first", "second"],
        [1, 0],
        approved=True,
        transport=transport,
    )


def main():
    sys.path.insert(0, str(Path.cwd()))
    os.environ.update(
        DJANGO_SETTINGS_MODULE="config.settings",
        DJANGO_SECRET_KEY=secrets.token_urlsafe(64),
        DJANGO_DB_PATH=str(Path.cwd() / "test.sqlite3"),
    )
    import django
    from check_dependencies import main as check_versions
    from django.core.management import call_command

    django.setup()
    call_command("check")
    prepared = PreparedHTTP(sys.argv[1])
    sys.meta_path.append(prepared)
    assert check_versions() == 0
    exercise()
    used = {
        key.split(".")[0]
        for key, module in sys.modules.items()
        if getattr(module, "__file__", None) and Path(module.__file__).is_relative_to(prepared.site)
    }
    assert used <= prepared.modules, used


if __name__ == "__main__":
    main()
