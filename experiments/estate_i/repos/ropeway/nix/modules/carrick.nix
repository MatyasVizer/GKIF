# cabin tracker: one systemd service on each station host that runs it.
{ config, pkgs, ... }:
{
  systemd.services.carrick = {
    wantedBy = [ "multi-user.target" ];
    environment = {
      LISTEN_PORT = "6330";
      RESEND_LIMIT = "3";
      MAX_MESSAGE_BYTES = "7340032";
      BOWLINE_URL = "http://bowline.stavelund.internal:6310";
      MUNTER_URL = "http://munter.stavelund.internal:6510";
    };
    serviceConfig = {
      ExecStart = "${pkgs.stavelund.carrick}/bin/carrick";
      MemoryMax = "960M";
      Restart = "on-failure";
    };
  };
}
