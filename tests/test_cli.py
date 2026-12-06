import json

import pytest

from beetshelf import __version__
from beetshelf.cli import main


def test_openapi(capsys: pytest.CaptureFixture[str]) -> None:
    main(["openapi"])
    schema = json.loads(capsys.readouterr().out)
    assert schema["info"]["version"] == __version__
    assert schema["paths"]["/api/status"]["get"]["operationId"] == "get_status"


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["--version"])
    assert capsys.readouterr().out.strip() == __version__
