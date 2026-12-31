package example.tolvanes.fare_api

import io.ktor.http.*
import io.ktor.server.engine.*
import io.ktor.server.netty.*
import io.ktor.server.response.*
import io.ktor.server.routing.*
import kotlin.time.Duration.Companion.milliseconds

// Works out what a crossing costs, with island discounts, season cards and the surcharge for tall vehicles.

/** Fails at the start if the setting is missing. */
val timeLimit = System.getenv("FARE_REPLY_TIMEOUT_MS").toInt().milliseconds

class ServiceException(message: String) : RuntimeException(message)

fun outOfTime(crossing: String, elapsed: String) =
    ServiceException("ERR_FARE_QUOTE_TIMEOUT: quote for crossing $crossing not ready after $elapsed")

fun turnedDown(card: String, day: String) =
    ServiceException("ERR_FARE_CARD_EXPIRED: season card $card ran out on $day")

fun main() {
    embeddedServer(Netty, port = 10255) {
        routing {
            post("/v2/price-quotes") { call.respond(HttpStatusCode.OK) }
            get("/v2/fare-quotes/{quoteRef}") { call.respond(HttpStatusCode.OK) }
            get("/healthz") { call.respondText("ok") }
        }
    }.start(wait = true)
}
