defmodule HaulagePlanner do
  @moduledoc """
  Plans which low-loader takes which machine to which building site, and in what order.
  """

  use Plug.Router

  plug :match
  plug :dispatch

  post "/v2/haulage-trips", do: send_resp(conn, 201, "")
  get "/v2/haulage-trips/:tripId", do: send_resp(conn, 200, "")
  get "/up", do: send_resp(conn, 200, "")

  def time_limit, do: Application.fetch_env!(:haulage_planner, :trip_plan_timeout)
  def retries, do: Application.fetch_env!(:haulage_planner, :retries)

  def too_late(trip, elapsed) do
    {:error, "trip_plan_timed_out: trip #{trip} has no route yet, stopped after #{elapsed}"}
  end

  def refused(trip, road) do
    {:error, "trip_load_too_wide: load of trip #{trip} needs an escort on road #{road}"}
  end
end
