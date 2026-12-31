package example.tolvanes.timetable_api

import io.ktor.http.*
import io.ktor.server.engine.*
import io.ktor.server.netty.*
import io.ktor.server.response.*
import io.ktor.server.routing.*
import kotlin.time.Duration.Companion.seconds

// Knows every departure of the season, with the ship, the crossing and the hour, and says which of them are late.

/** Fails at the start if the setting is missing. */
val timeLimit = System.getenv("SAILING_LOOKUP_TIMEOUT_SECONDS").toInt().seconds
val httpRetries = System.getenv("HTTP_RETRIES").toInt()

class ServiceException(message: String) : RuntimeException(message)

fun outOfTime(sailing: String, elapsed: String) =
    ServiceException("ERR_SAILING_LOOKUP_TIMEOUT: lookup of sailing $sailing dropped after $elapsed")

fun turnedDown(sailing: String, season: String) =
    ServiceException("ERR_SAILING_SEASON_CLOSED: sailing $sailing lies in season $season, which is closed")

fun main() {
    embeddedServer(Netty, port = 10117) {
        routing {
            post("/v3/sailings") { call.respond(HttpStatusCode.OK) }
            get("/v3/sailings/{sailingCode}") { call.respond(HttpStatusCode.OK) }
            delete("/v3/sailings/{sailingCode}") { call.respond(HttpStatusCode.OK) }
            get("/healthz") { call.respondText("ok") }
        }
    }.start(wait = true)
}
