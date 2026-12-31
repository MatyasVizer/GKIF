# Station hosts, staging. Imported by flake.nix.
{
  imports = [
    ../modules/bowline.nix
    ../modules/sheetbend.nix
    ../modules/carrick.nix
  ];

  systemd.services.bowline.environment.LIFT_STOP_CUTOFF = "2500ms";
  systemd.services.sheetbend.environment.WIND_SAMPLE_CUTOFF = "9s";
  systemd.services.carrick.environment.CABIN_FIX_CUTOFF = "16s";

  # how many station hosts carry each program
  stavelund.instances.bowline = 1;
  stavelund.instances.sheetbend = 1;
  stavelund.instances.carrick = 1;
}
