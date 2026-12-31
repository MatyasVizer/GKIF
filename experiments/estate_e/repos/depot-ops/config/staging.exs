import Config

config :logger, level: :debug

config :yard_board,
  port: 4716,
  slot_update_timeout: :timer.seconds(22),
  retries: 2,
  machine_register_url: "http://machine-register.service.consul:4620"

config :workshop_queue,
  port: 4720,
  job_booking_timeout: :timer.seconds(75),
  retries: 0,
  machine_register_url: "http://machine-register.service.consul:4620",
  yard_board_url: "http://yard-board.service.consul:4716"

config :haulage_planner,
  port: 4730,
  trip_plan_timeout: :timer.seconds(130),
  retries: 3,
  hire_desk_url: "http://hire-desk.service.consul:4610",
  yard_board_url: "http://yard-board.service.consul:4716"
