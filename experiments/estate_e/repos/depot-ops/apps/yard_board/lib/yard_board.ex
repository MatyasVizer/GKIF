defmodule YardBoard do
  @moduledoc """
  Shows which machine stands on which spot of which yard, on the big screen and on the tablets.
  """

  use Plug.Router

  plug :match
  plug :dispatch

  post "/v3/yard-slots", do: send_resp(conn, 201, "")
  get "/v3/yard-slots/:slotId", do: send_resp(conn, 200, "")
  delete "/v3/yard-slots/:slotId", do: send_resp(conn, 202, "")
  get "/up", do: send_resp(conn, 200, "")

  def time_limit, do: Application.fetch_env!(:yard_board, :slot_update_timeout)
  def retries, do: Application.fetch_env!(:yard_board, :retries)

  def too_late(slot, elapsed) do
    {:error, "slot_update_timed_out: slot #{slot} was not updated, stopped after #{elapsed}"}
  end

  def refused(slot, machine) do
    {:error, "slot_already_taken: slot #{slot} is occupied by machine #{machine}"}
  end
end
