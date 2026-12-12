{
  lib,
  stdenvNoCC,
  nodejs_24,
  pnpm,
  pnpmConfigHook,
  fetchPnpmDeps,
}:
stdenvNoCC.mkDerivation (finalAttrs: {
  pname = "beetshelf-web";
  inherit ((lib.importTOML ../pyproject.toml).project) version;

  src = lib.fileset.toSource {
    root = ../web;
    fileset = lib.fileset.difference ../web (lib.fileset.maybeMissing ../web/node_modules);
  };

  nativeBuildInputs = [
    nodejs_24
    pnpm
    pnpmConfigHook
  ];

  pnpmDeps = fetchPnpmDeps {
    inherit (finalAttrs) pname version src;
    fetcherVersion = 4;
    hash = "sha256-RJgAfMmZ1vC0exxzyP8/qFEd0GnVC/U/u+Cwe/lHieU=";
  };

  # Type checking is CI's job; this only bundles.
  buildPhase = ''
    runHook preBuild
    pnpm exec vite build --outDir $out --emptyOutDir
    runHook postBuild
  '';

  dontInstall = true;
})
