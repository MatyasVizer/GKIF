//! Opens the gate for people and cars that have a reservation and prints their boarding pass.

use axum::{routing::{get, post}, Router};
use std::{env, time::Duration};

/// Number of a setting. The program stops if it is missing.
fn setting(key: &str) -> u64 {
    env::var(key).expect(key).parse().expect(key)
}

pub fn out_of_time(gate: &str, ticket: &str, elapsed: &str) -> String {
    format!("ERR_GATE_SCAN_TIMEOUT: gate {gate} got no answer for ticket {ticket} within {elapsed}")
}

pub fn turned_down(ticket: &str, gate: &str) -> String {
    format!("ERR_GATE_TICKET_USED: ticket {ticket} was already used at gate {gate}")
}

async fn done() -> &'static str {
    "ok"
}

#[tokio::main]
async fn main() {
    let limit = Duration::from_secs(setting("GATE_SCAN_TIMEOUT_SECONDS"));
    let retries = setting("HTTP_RETRIES");
    println!("starting, limit {limit:?}, retries {retries}");

    let app = Router::new()
        .route("/v5/boarding-passes", post(done))
        .route("/v5/boarding-passes/{passNo}", get(done))
        .route("/healthz", get(done));
    let listener = tokio::net::TcpListener::bind("0.0.0.0:15410").await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
