%% Messages of sheetbend.
-module(sheetbend_faults).
-export([timed_out/2, refused/2]).

timed_out(Mast, Elapsed) ->
    io_lib:format("sb:mast-mute: mast ~s gave no reading within ~s", [Mast, Elapsed]).

refused(Mast, Speed) ->
    io_lib:format("sb:gust-implausible: mast ~s reported a gust of ~s, which was ignored", [Mast, Speed]).
