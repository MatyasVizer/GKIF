//! Knows where our crates are, from the loading bay to the back door of the shop and home again.

mod problem;

use axum::{extract::DefaultBodyLimit, http::StatusCode, routing::{get, post}, Router};
use serde::Deserialize;
use std::time::Duration;

#[derive(Deserialize)]
struct Settings {
    listen: String,
    #[serde(rename = "crate-scan-timeout", with = "humantime_serde")]
    time_limit: Duration,
    #[serde(rename = "body-limit")]
    body_limit: bytesize::ByteSize,
}

async fn create() -> StatusCode {
    StatusCode::CREATED
}

async fn read() -> StatusCode {
    StatusCode::OK
}

#[tokio::main]
async fn main() {
    let stage = std::env::var("STAGE").expect("STAGE is set by the task");
    let text = std::fs::read_to_string(format!("/etc/farinata/{stage}.toml")).expect("settings");
    let settings: Settings = toml::from_str(&text).expect("settings");
    let app = Router::new()
        .route("/v3/crate-scans", post(create))
        .route("/v3/crate-scans/{scan_no}", get(read))
        .layer(DefaultBodyLimit::max(settings.body_limit.as_u64() as usize));
    let listener = tokio::net::TcpListener::bind(&settings.listen).await.expect("port");
    axum::serve(listener, app).await.expect("server");
}
