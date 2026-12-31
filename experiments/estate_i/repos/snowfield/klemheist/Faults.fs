/// Messages of klemheist. The code comes first.
module Klemheist.Faults

let timedOut (note: string) (patrol: string) (elapsed: string) =
    sprintf "kl:note-not-stored: note %s from patrol %s was not stored within %s" note patrol elapsed

let refused (shot: string) (sector: string) =
    sprintf "kl:shot-without-clearance: control shot %s has no sweep clearance for sector %s" shot sector
