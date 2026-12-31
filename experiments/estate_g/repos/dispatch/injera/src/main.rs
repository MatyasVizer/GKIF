//! Works out which van visits which shops, in which order, and prints the sheet for the driver.

mod problem;

use axum::{extract::DefaultBodyLimit, http::StatusCode, routing::{delete, get, post}, Router};
use serde::Deserialize;
use std::time::Duration;

#[derive(Deserialize)]
struct Settings {
    listen: String,
    #[serde(rename = "round-plan-timeout", with = "humantime_serde")]
    time_limit: Duration,
    #[serde(rename = "body-limit")]
    body_limit: bytesize::ByteSize,
    #[serde(rename = "max-retries")]
    max_retries: u32,
    services: std::collections::HashMap<String, String>,
}

async fn create() -> StatusCode {
    StatusCode::CREATED
}

async fn read() -> StatusCode {
    StatusCode::OK
}

async fn cancel() -> StatusCode {
    StatusCode::NO_CONTENT
}

#[tokio::main]
async fn main() {
    let stage = std::env::var("STAGE").expect("STAGE is set by the task");
    let text = std::fs::read_to_string(format!("/etc/injera/{stage}.toml")).expect("settings");
    let settings: Settings = toml::from_str(&text).expect("settings");
    let app = Router::new()
        .route("/v1/round-drafts", post(create))
        .route("/v1/delivery-rounds/{round_no}", get(read).delete(cancel))
        .layer(DefaultBodyLimit::max(settings.body_limit.as_u64() as usize));
    let listener = tokio::net::TcpListener::bind(&settings.listen).await.expect("port");
    axum::serve(listener, app).await.expect("server");
}
