/// Messages of prusik. The code comes first.
module Prusik.Faults

let timedOut (gun: string) (elapsed: string) =
    sprintf "pr:valve-not-open: gun %s did not open within %s" gun elapsed

let refused (pond: string) (run: string) =
    sprintf "pr:pond-low: pond %s is below the level for run %s" pond run
