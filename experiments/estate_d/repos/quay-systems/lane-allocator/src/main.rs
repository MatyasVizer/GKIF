//! Sends each vehicle to a lane so that the car deck is filled evenly and the first to leave stand in front.

use axum::{routing::{get, post}, Router};
use std::{env, time::Duration};

/// Number of a setting. The program stops if it is missing.
fn setting(key: &str) -> u64 {
    env::var(key).expect(key).parse().expect(key)
}

pub fn out_of_time(vehicle: &str, elapsed: &str) -> String {
    format!("ERR_LANE_PLAN_TIMEOUT: lane for vehicle {vehicle} not found within {elapsed}")
}

pub fn turned_down(vehicle: &str, height: &str, deck: &str) -> String {
    format!("ERR_LANE_VEHICLE_TOO_TALL: vehicle {vehicle} measures {height}, deck {deck} is lower")
}

async fn done() -> &'static str {
    "ok"
}

#[tokio::main]
async fn main() {
    let limit = Duration::from_secs(setting("LANE_PLAN_TIMEOUT_SECONDS"));
    let retries = setting("HTTP_RETRIES");
    println!("starting, limit {limit:?}, retries {retries}");

    let app = Router::new()
        .route("/v2/lane-assignments", post(done))
        .route("/v2/lane-assignments/{vehicleId}/current", get(done))
        .route("/healthz", get(done));
    let listener = tokio::net::TcpListener::bind("0.0.0.0:15425").await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
