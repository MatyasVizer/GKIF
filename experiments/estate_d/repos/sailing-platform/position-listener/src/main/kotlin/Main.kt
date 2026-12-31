package example.tolvanes.position_listener

import io.ktor.http.*
import io.ktor.server.engine.*
import io.ktor.server.netty.*
import io.ktor.server.response.*
import io.ktor.server.routing.*
import kotlin.time.Duration.Companion.seconds

// Listens to the radio beacons of the ships and works out when each one will arrive.

/** Fails at the start if the setting is missing. */
val timeLimit = System.getenv("POSITION_FEED_TIMEOUT_SECONDS").toInt().seconds
val httpRetries = System.getenv("HTTP_RETRIES").toInt()

class ServiceException(message: String) : RuntimeException(message)

fun outOfTime(ship: String, elapsed: String, place: String) =
    ServiceException("ERR_POSITION_FEED_SILENT: ship $ship not heard for $elapsed, last seen near $place")

fun turnedDown(ship: String, place: String) =
    ServiceException("ERR_POSITION_ON_LAND: ship $ship reports a place on land near $place")

fun main() {
    embeddedServer(Netty, port = 10138) {
        routing {
            get("/healthz") { call.respondText("ok") }
        }
    }.start(wait = true)
}
