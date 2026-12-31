/// Opens and closes the snow guns and lances according to wet-bulb temperature and the water in the pond.
module Prusik.Program

open Giraffe
open Microsoft.AspNetCore.Builder

let cutoff = Pillar.duration "gunStartCutoff"
let listenPort = 6410

let routes : HttpHandler =
    choose
        [
            POST >=> routef "/v3/snow-runs" (fun _ -> setStatusCode 201)
            GET >=> routef "/v3/gun-runs/{run_id}" (fun _ -> setStatusCode 200)
        ]

let app = WebApplication.CreateBuilder().Build()
app.UseGiraffe routes
app.Run(sprintf "http://0.0.0.0:%d" listenPort)
