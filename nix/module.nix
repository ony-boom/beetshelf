self: {
  config,
  lib,
  pkgs,
  ...
}: let
  cfg = config.services.beetshelf;
  yaml = pkgs.formats.yaml {};
in {
  options.services.beetshelf = {
    enable = lib.mkEnableOption "beetshelf, a web UI for beets";

    package = lib.mkOption {
      type = lib.types.package;
      default = self.packages.${pkgs.stdenv.hostPlatform.system}.default;
      defaultText = lib.literalExpression "beetshelf.packages.\${system}.default";
      description = ''
        The beetshelf package. For beets plugins with extra Python
        dependencies, override its beets:
        `pkg.override { beets = python3Packages.beets.override { pluginOverrides = ...; }; }`.
      '';
    };

    host = lib.mkOption {
      type = lib.types.str;
      default = "127.0.0.1";
      description = "Address to listen on.";
    };

    port = lib.mkOption {
      type = lib.types.port;
      default = 8338;
      description = "Port to listen on.";
    };

    openFirewall = lib.mkOption {
      type = lib.types.bool;
      default = false;
      description = "Open `port` in the firewall.";
    };

    user = lib.mkOption {
      type = lib.types.str;
      default = "beetshelf";
      description = "User to run as. Created if left as the default.";
    };

    group = lib.mkOption {
      type = lib.types.str;
      default = "beetshelf";
      description = "Group to run as. Created if left as the default.";
    };

    beetsDir = lib.mkOption {
      type = lib.types.path;
      default = "/var/lib/beetshelf";
      description = ''
        `BEETSDIR`: where beets keeps its state, and resolves relative paths
        in its config (such as the default `library.db`) against.
      '';
    };

    settings = lib.mkOption {
      inherit (yaml) type;
      default = {};
      example = lib.literalExpression ''
        {
          directory = "/srv/music";
          plugins = [ "musicbrainz" ];
          import.move = true;
        }
      '';
      description = ''
        beets configuration, see <https://beets.readthedocs.io/en/stable/reference/config.html>.
        Leave empty to use `beetsDir`/config.yaml, or set `configFile`.
      '';
    };

    configFile = lib.mkOption {
      type = lib.types.nullOr lib.types.path;
      default =
        if cfg.settings == {}
        then null
        else yaml.generate "beets.yaml" cfg.settings;
      defaultText = lib.literalMD "generated from `settings`, if set";
      description = "beets config file, applied over `beetsDir`/config.yaml.";
    };

    readWritePaths = lib.mkOption {
      type = lib.types.listOf lib.types.str;
      default = [];
      example = ["/srv/music" "/srv/downloads"];
      description = "The music library and the folders beets imports from.";
    };

    environmentFile = lib.mkOption {
      type = lib.types.nullOr lib.types.path;
      default = null;
      description = "Extra `BEETSHELF_*` variables, for secrets.";
    };
  };

  config = lib.mkIf cfg.enable {
    systemd.services.beetshelf = {
      description = "beetshelf, a web UI for beets";
      wantedBy = ["multi-user.target"];
      after = ["network-online.target"];
      wants = ["network-online.target"];
      environment =
        {
          BEETSDIR = cfg.beetsDir;
          BEETSHELF_HOST = cfg.host;
          BEETSHELF_PORT = toString cfg.port;
          BEETSHELF_LOG_JSON = "true";
        }
        // lib.optionalAttrs (cfg.configFile != null) {
          BEETSHELF_BEETS_CONFIG = cfg.configFile;
        };
      serviceConfig = {
        ExecStart = "${lib.getExe cfg.package} serve";
        EnvironmentFile = lib.optional (cfg.environmentFile != null) cfg.environmentFile;
        User = cfg.user;
        Group = cfg.group;
        StateDirectory = lib.mkIf (cfg.beetsDir == "/var/lib/beetshelf") "beetshelf";
        Restart = "on-failure";

        ProtectSystem = "strict";
        ReadWritePaths = [cfg.beetsDir] ++ cfg.readWritePaths;
        ProtectHome = lib.mkDefault "read-only";
        PrivateTmp = true;
        PrivateDevices = true;
        NoNewPrivileges = true;
        ProtectKernelTunables = true;
        ProtectKernelModules = true;
        ProtectControlGroups = true;
        RestrictAddressFamilies = ["AF_INET" "AF_INET6" "AF_UNIX"];
        RestrictNamespaces = true;
        LockPersonality = true;
        SystemCallArchitectures = "native";
      };
    };

    networking.firewall.allowedTCPPorts = lib.mkIf cfg.openFirewall [cfg.port];

    users.users = lib.mkIf (cfg.user == "beetshelf") {
      beetshelf = {
        isSystemUser = true;
        inherit (cfg) group;
        home = cfg.beetsDir;
      };
    };
    users.groups = lib.mkIf (cfg.group == "beetshelf") {beetshelf = {};};
  };
}
