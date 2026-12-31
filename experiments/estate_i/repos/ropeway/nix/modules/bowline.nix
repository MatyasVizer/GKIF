# lift supervisor: one systemd service on each station host that runs it.
{ config, pkgs, ... }:
{
  systemd.services.bowline = {
    wantedBy = [ "multi-user.target" ];
    environment = {
      LISTEN_PORT = "6310";
      RESEND_LIMIT = "2";
      CARRICK_URL = "http://carrick.stavelund.internal:6330";
    };
    serviceConfig = {
      ExecStart = "${pkgs.stavelund.bowline}/bin/bowline";
      MemoryMax = "704M";
      Restart = "on-failure";
    };
  };
}
