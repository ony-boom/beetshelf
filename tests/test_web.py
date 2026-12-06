from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from beetshelf.app import create_app
from beetshelf.settings import Settings


@pytest.fixture
def web(beets_config: Path, static: Path) -> Iterator[TestClient]:
    (static / "assets").mkdir(parents=True)
    (static / "index.html").write_text("<!doctype html>beetshelf")
    (static / "assets" / "app.js").write_text("app")
    (static / "favicon.svg").write_text("<svg/>")
    with TestClient(create_app(Settings(beets_config=beets_config), static=static)) as client:
        yield client


@pytest.mark.parametrize("path", ["/", "/albums/3", "/inbox?x=1"])
def test_routes_load_index(web: TestClient, path: str) -> None:
    response = web.get(path)
    assert response.status_code == 200
    assert response.text == "<!doctype html>beetshelf"


def test_serves_files(web: TestClient) -> None:
    assert web.get("/assets/app.js").text == "app"
    assert web.get("/favicon.svg").text == "<svg/>"


def test_does_not_escape_static(web: TestClient, tmp_path: Path) -> None:
    (tmp_path / "secret").write_text("secret")
    assert web.get("/..%2Fsecret").text == "<!doctype html>beetshelf"


def test_api_routes_stay_json(web: TestClient) -> None:
    response = web.get("/api/nope")
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


def test_no_web_build_serves_api_only(client: TestClient) -> None:
    assert client.get("/").status_code == 404
