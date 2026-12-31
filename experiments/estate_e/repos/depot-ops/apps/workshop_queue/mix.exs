defmodule WorkshopQueue.MixProject do
  use Mix.Project

  def project do
    [
      app: :workshop_queue,
      version: "1.9.11",
      build_path: "../../_build",
      config_path: "../../config/config.exs",
      deps_path: "../../deps",
      lockfile: "../../mix.lock",
      elixir: "~> 1.17",
      deps: deps()
    ]
  end

  def application do
    [extra_applications: [:logger], mod: {WorkshopQueue.Application, []}]
  end

  defp deps do
    [{:bandit, "~> 1.5"}, {:plug, "~> 1.16"}, {:req, "~> 0.5"}]
  end
end
