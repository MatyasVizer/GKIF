require "sinatra/base"
require "yaml"
require_relative "version"

# Lists every machine the firm has ever bought, with its papers, its inspections and its present state.
module MachineRegister
  SETTINGS = YAML.load_file("config/#{ENV.fetch("APP_ENV")}.yml")
  TIME_LIMIT = SETTINGS.fetch("register_lookup_timeout_sec")

  Problem = Class.new(StandardError)

  def self.too_late(machine:, elapsed:)
    Problem.new("register_lookup_timed_out: machine #{machine} was not found in time, stopped after #{elapsed}")
  end

  def self.refused(machine:, day:)
    Problem.new("register_inspection_overdue: machine #{machine} missed its inspection on #{day}")
  end

  class App < Sinatra::Base
    set :port, SETTINGS.fetch("port")

    post "/v1/machines" do
      halt 201
    end

    get "/v1/machines/:fleetNo" do
      halt 200
    end

    get "/up" do
      VERSION
    end
  end
end
