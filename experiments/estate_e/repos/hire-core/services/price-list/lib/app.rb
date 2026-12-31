require "sinatra/base"
require "yaml"
require_relative "version"

# Holds the day, week and month prices of all machines, and the special terms of large customers.
module PriceList
  SETTINGS = YAML.load_file("config/#{ENV.fetch("APP_ENV")}.yml")
  TIME_LIMIT = SETTINGS.fetch("price_answer_timeout_ms") / 1000.0

  Problem = Class.new(StandardError)

  def self.too_late(price:, elapsed:)
    Problem.new("price_lookup_timed_out: price #{price} was not worked out, stopped after #{elapsed}")
  end

  def self.refused(customer:, day:)
    Problem.new("price_terms_expired: terms of customer #{customer} ended on #{day}")
  end

  class App < Sinatra::Base
    set :port, SETTINGS.fetch("port")

    post "/v6/hire-prices" do
      halt 201
    end

    get "/v6/hire-prices/:priceCode" do
      halt 200
    end

    get "/up" do
      VERSION
    end
  end
end
