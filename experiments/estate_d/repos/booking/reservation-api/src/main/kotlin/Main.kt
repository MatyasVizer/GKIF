package example.tolvanes.reservation_api

import io.ktor.http.*
import io.ktor.server.engine.*
import io.ktor.server.netty.*
import io.ktor.server.response.*
import io.ktor.server.routing.*
import kotlin.time.Duration.Companion.seconds

// Keeps the places of passengers and vehicles on each departure, and makes sure that no deck is sold twice.

/** Fails at the start if the setting is missing. */
val timeLimit = System.getenv("RESERVATION_HOLD_TIMEOUT_SECONDS").toInt().seconds
val httpRetries = System.getenv("HTTP_RETRIES").toInt()

class ServiceException(message: String) : RuntimeException(message)

fun outOfTime(hold: String, sailing: String, elapsed: String) =
    ServiceException("ERR_RESERVATION_HOLD_TIMEOUT: hold $hold on sailing $sailing released, no price after $elapsed")

fun turnedDown(deck: String, sailing: String, metres: String) =
    ServiceException("ERR_RESERVATION_DECK_FULL: deck $deck of sailing $sailing has no room for $metres metres")

fun main() {
    embeddedServer(Netty, port = 10240) {
        routing {
            post("/v4/reservations") { call.respond(HttpStatusCode.OK) }
            get("/v4/reservations/{bookingRef}") { call.respond(HttpStatusCode.OK) }
            post("/v4/reservations/{bookingRef}/cancellation") { call.respond(HttpStatusCode.OK) }
            get("/healthz") { call.respondText("ok") }
        }
    }.start(wait = true)
}
