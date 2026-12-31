//! What injera writes to the log when it cannot do its work.

pub fn out_of_time(round: &str, elapsed: &str) -> String {
    format!("ROUND-504: round {round} was not planned, stopped after {elapsed}")
}

pub fn not_accepted(round: &str, van: &str) -> String {
    format!("ROUND-409: round {round} has more crates than van {van} can carry")
}
