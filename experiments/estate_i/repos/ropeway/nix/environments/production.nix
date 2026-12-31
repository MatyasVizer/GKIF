# Station hosts, production. Imported by flake.nix.
{
  imports = [
    ../modules/bowline.nix
    ../modules/sheetbend.nix
    ../modules/carrick.nix
  ];

  systemd.services.bowline.environment.LIFT_STOP_CUTOFF = "1200ms";
  systemd.services.sheetbend.environment.WIND_SAMPLE_CUTOFF = "4s";
  systemd.services.carrick.environment.CABIN_FIX_CUTOFF = "6s";

  # how many station hosts carry each program
  stavelund.instances.bowline = 2;
  stavelund.instances.sheetbend = 3;
  stavelund.instances.carrick = 4;
}
