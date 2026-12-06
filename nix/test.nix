self: {
  name = "beetshelf";

  nodes.machine = {
    imports = [self.nixosModules.default];
    services.beetshelf = {
      enable = true;
      settings.directory = "/srv/music";
      readWritePaths = ["/srv/music"];
    };
    systemd.tmpfiles.rules = ["d /srv/music 0755 beetshelf beetshelf -"];
  };

  testScript = ''
    machine.wait_for_unit("beetshelf.service")
    machine.wait_for_open_port(8338)
    status = machine.succeed("curl -sf localhost:8338/api/status")
    assert '"directory":"/srv/music"' in status, status
    machine.succeed("curl -sf localhost:8338/albums | grep -q '<title>beetshelf</title>'")
    machine.succeed("test -f /var/lib/beetshelf/library.db")
  '';
}
