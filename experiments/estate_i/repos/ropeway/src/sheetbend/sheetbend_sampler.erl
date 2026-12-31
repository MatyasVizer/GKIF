-module(sheetbend_sampler).
-export([start/0]).

start() ->
    Cutoff = os:getenv("WIND_SAMPLE_CUTOFF"),
    loop(Cutoff).

loop(Cutoff) ->
    Gust = read_masts(Cutoff),
    maybe_slow(Gust),
    timer:sleep(2000),
    loop(Cutoff).

maybe_slow(Gust) when Gust < 14 -> ok;
maybe_slow(_) ->
    ask_slowdown(os:getenv("BOWLINE_URL")),
    ok.

read_masts(_Cutoff) -> 0.
ask_slowdown(_Url) -> ok.
