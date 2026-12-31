import Config

config :logger, level: :info

config :yard_board,
  port: 4716,
  slot_update_timeout: :timer.seconds(8),
  retries: 2,
  machine_register_url: "http://machine-register.service.consul:4620"

config :workshop_queue,
  port: 4720,
  job_booking_timeout: :timer.seconds(30),
  retries: 0,
  machine_register_url: "http://machine-register.service.consul:4620",
  yard_board_url: "http://yard-board.service.consul:4716"

config :haulage_planner,
  port: 4730,
  trip_plan_timeout: :timer.seconds(85),
  retries: 3,
  hire_desk_url: "http://hire-desk.service.consul:4610",
  yard_board_url: "http://yard-board.service.consul:4716"

config :machine_pulse,
  port: 4740,
  pulse_batch_timeout: :timer.seconds(140),
  retries: 5,
  machine_register_url: "http://machine-register.service.consul:4620",
  workshop_queue_url: "http://workshop-queue.service.consul:4720"
