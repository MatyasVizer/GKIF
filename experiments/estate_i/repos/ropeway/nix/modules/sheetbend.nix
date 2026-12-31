# wind watcher: one systemd service on each station host that runs it.
{ config, pkgs, ... }:
{
  systemd.services.sheetbend = {
    wantedBy = [ "multi-user.target" ];
    environment = {
      LISTEN_PORT = "6320";
      BOWLINE_URL = "http://bowline.stavelund.internal:6310";
    };
    serviceConfig = {
      ExecStart = "${pkgs.stavelund.sheetbend}/bin/sheetbend";
      MemoryMax = "320M";
      Restart = "on-failure";
    };
  };
}
