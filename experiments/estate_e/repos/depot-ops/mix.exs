defmodule DepotOps.MixProject do
  use Mix.Project

  def project do
    [apps_path: "apps", start_permanent: Mix.env() == :production, deps: []]
  end
end
