//! What farinata writes to the log when it cannot do its work.

pub fn out_of_time(scan: &str, elapsed: &str) -> String {
    format!("CRATE-504: scan {scan} was not written, stopped after {elapsed}")
}

pub fn not_accepted(scan: &str, crate: &str) -> String {
    format!("CRATE-404: scan {scan} shows crate {crate}, which is not one of ours")
}
