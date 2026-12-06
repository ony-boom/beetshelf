{
  lib,
  buildPythonApplication,
  hatchling,
  beets,
  mediafile,
  fastapi,
  pydantic,
  pydantic-settings,
  structlog,
  uvicorn,
  pytestCheckHook,
  ruff,
  httpx2,
  inline-snapshot,
  web,
}:
buildPythonApplication {
  pname = "beetshelf";
  inherit (web) version;
  pyproject = true;

  src = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [
      ../pyproject.toml
      ../README.md
      ../LICENSE
      ../src
      ../tests
    ];
  };

  build-system = [hatchling];
  dependencies = [
    beets
    mediafile
    fastapi
    pydantic
    pydantic-settings
    structlog
    uvicorn
  ];

  preBuild = ''
    cp -r ${web} src/beetshelf/static
    chmod -R u+w src/beetshelf/static
  '';

  # The tools beets' own plugins shell out to (ffmpeg, flac, ...), as `beet` gets.
  makeWrapperArgs = beets.makeWrapperArgs or [];

  nativeCheckInputs = [
    pytestCheckHook
    ruff
    httpx2
    inline-snapshot
  ];
  pythonImportsCheck = ["beetshelf"];

  meta = {
    description = "A web UI for a beets music library";
    homepage = "https://github.com/ony-boom/beetshelf";
    license = lib.licenses.mit;
    mainProgram = "beetshelf";
  };
}
