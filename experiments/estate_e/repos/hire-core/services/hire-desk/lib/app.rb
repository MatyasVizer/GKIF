require "sinatra/base"
require "yaml"
require_relative "version"

# Draws up the contract when a customer takes a machine and closes it when the machine comes home.
module HireDesk
  SETTINGS = YAML.load_file("config/#{ENV.fetch("APP_ENV")}.yml")
  TIME_LIMIT = SETTINGS.fetch("contract_save_timeout_sec")
  RETRIES = SETTINGS.fetch("retries")

  Problem = Class.new(StandardError)

  def self.too_late(contract:, elapsed:)
    Problem.new("contract_save_timed_out: contract #{contract} was not saved, stopped after #{elapsed}")
  end

  def self.refused(machine:, contract:)
    Problem.new("contract_machine_on_hire: machine #{machine} is already out on contract #{contract}")
  end

  class App < Sinatra::Base
    set :port, SETTINGS.fetch("port")

    post "/v2/hire-contracts" do
      halt 201
    end

    get "/v2/hire-contracts/:contractNo" do
      halt 200
    end

    post "/v2/hire-contracts/:contractNo/off-hire" do
      halt 202
    end

    get "/up" do
      VERSION
    end
  end
end
