//! Reads the scales that lorries drive over and passes the weight on.

use axum::{routing::{get}, Router};
use std::{env, time::Duration};

/// Number of a setting. The program stops if it is missing.
fn setting(key: &str) -> u64 {
    env::var(key).expect(key).parse().expect(key)
}

pub fn out_of_time(scale: &str, elapsed: &str) -> String {
    format!("ERR_SCALE_READ_TIMEOUT: scale {scale} did not settle in {elapsed}")
}

pub fn turned_down(scale: &str, day: &str) -> String {
    format!("ERR_SCALE_NOT_CALIBRATED: scale {scale} was last calibrated on {day}")
}

async fn done() -> &'static str {
    "ok"
}

#[tokio::main]
async fn main() {
    let limit = Duration::from_secs(setting("SCALE_READ_TIMEOUT_SECONDS"));
    let retries = setting("HTTP_RETRIES");
    println!("starting, limit {limit:?}, retries {retries}");

    let app = Router::new()
        .route("/healthz", get(done));
    let listener = tokio::net::TcpListener::bind("0.0.0.0:15440").await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
