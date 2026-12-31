-module(sheetbend_health).
-export([start/0]).

%% Only says that the program is alive.
start() ->
    {ok, Socket} = gen_tcp:listen(6320, [binary, {active, false}]),
    accept(Socket).

accept(Socket) ->
    {ok, Client} = gen_tcp:accept(Socket),
    ok = gen_tcp:send(Client, <<"alive">>),
    gen_tcp:close(Client),
    accept(Socket).
