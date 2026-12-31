defmodule WorkshopQueue do
  @moduledoc """
  Sorts the repairs by urgency and tells the fitters which machine is next.
  """

  use Plug.Router

  plug :match
  plug :dispatch

  post "/v1/repair-jobs", do: send_resp(conn, 201, "")
  get "/v1/repair-jobs/:jobNo/progress", do: send_resp(conn, 200, "")
  get "/up", do: send_resp(conn, 200, "")

  def time_limit, do: Application.fetch_env!(:workshop_queue, :job_booking_timeout)
  def retries, do: Application.fetch_env!(:workshop_queue, :retries)

  def too_late(job, elapsed) do
    {:error, "job_booking_timed_out: job #{job} was not booked, stopped after #{elapsed}"}
  end

  def refused(job, part) do
    {:error, "job_part_missing: job #{job} waits for part #{part}"}
  end
end
