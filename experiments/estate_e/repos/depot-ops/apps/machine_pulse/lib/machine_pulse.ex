defmodule MachinePulse do
  @moduledoc """
  Collects engine hours, fuel and fault codes from the boxes in the machines and orders a repair when one is due.
  """

  use GenServer

  def start_link(_), do: GenServer.start_link(__MODULE__, nil, name: __MODULE__)

  @impl true
  def init(state), do: {:ok, state, {:continue, :next_batch}}

  @impl true
  def handle_continue(:next_batch, state), do: {:noreply, state, time_limit()}

  @impl true
  def handle_info(:timeout, state), do: {:noreply, state, {:continue, :next_batch}}

  def time_limit, do: Application.fetch_env!(:machine_pulse, :pulse_batch_timeout)
  def retries, do: Application.fetch_env!(:machine_pulse, :retries)

  def too_late(batch, elapsed) do
    {:error, "pulse_batch_timed_out: batch #{batch} was only half read, stopped after #{elapsed}"}
  end

  def refused(box) do
    {:error, "pulse_unknown_box: box #{box} is not fitted to any machine"}
  end
end
