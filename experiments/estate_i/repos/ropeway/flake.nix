{
  description = "Programs of the lift stations";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-24.11";

  outputs = { self, nixpkgs }: {
    nixosConfigurations.station-production = nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = [ ./nix/environments/production.nix ];
    };
    nixosConfigurations.station-staging = nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = [ ./nix/environments/staging.nix ];
    };
  };
}
