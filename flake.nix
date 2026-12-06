{
  description = "beetshelf: a web UI for a beets music library";

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs?ref=nixos-unstable";
    systems.url = "github:nix-systems/default";
  };

  outputs = {
    self,
    nixpkgs,
    systems,
  }: let
    inherit (nixpkgs) lib;
    eachSystem = f: lib.genAttrs (import systems) (system: f nixpkgs.legacyPackages.${system});
  in {
    formatter = eachSystem (pkgs: pkgs.alejandra);

    overlays.default = final: _: {
      beetshelf = final.python3Packages.callPackage ./nix/package.nix {
        web = final.callPackage ./nix/web.nix {};
      };
    };

    packages = eachSystem (pkgs: let
      web = pkgs.callPackage ./nix/web.nix {};
    in {
      inherit web;
      default = pkgs.python3Packages.callPackage ./nix/package.nix {inherit web;};
    });

    nixosModules.default = import ./nix/module.nix self;

    checks = eachSystem (pkgs:
      {inherit (self.packages.${pkgs.stdenv.hostPlatform.system}) default;}
      // lib.optionalAttrs pkgs.stdenv.hostPlatform.isLinux {
        module = pkgs.testers.runNixOSTest (import ./nix/test.nix self);
      });

    devShells = eachSystem (pkgs: let
      python = pkgs.python314;
    in {
      default = pkgs.mkShell {
        packages = [
          python
          pkgs.uv
          pkgs.nodejs_24
          pkgs.pnpm
          pkgs.just
          pkgs.prek
        ];
        env = {
          UV_PYTHON = python.interpreter;
          UV_PYTHON_DOWNLOADS = "never";
          # For manylinux wheels uv installs into .venv.
          LD_LIBRARY_PATH = lib.makeLibraryPath [pkgs.stdenv.cc.cc.lib pkgs.zlib];
        };
      };
    });
  };
}
