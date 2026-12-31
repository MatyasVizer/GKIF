/// Keeps the patrol's record of rockfall, avalanche control shots, closed runs and injuries on the hill.
module Klemheist.Program

open Giraffe
open Microsoft.AspNetCore.Builder

let cutoff = Pillar.duration "hazardEntryCutoff"
let listenPort = 6420

let routes : HttpHandler =
    choose
        [
            POST >=> routef "/v1/hazard-notes" (fun _ -> setStatusCode 201)
            GET >=> routef "/v1/hazard-notes/{note_id}" (fun _ -> setStatusCode 200)
        ]

let app = WebApplication.CreateBuilder().Build()
app.UseGiraffe routes
app.Run(sprintf "http://0.0.0.0:%d" listenPort)
