package example.tolvanes.berth_planner

import io.ktor.http.*
import io.ktor.server.engine.*
import io.ktor.server.netty.*
import io.ktor.server.response.*
import io.ktor.server.routing.*
import kotlin.time.Duration.Companion.seconds

// Decides which ship moors where, given the tide, the length of the ship and what is broken that day.

/** Fails at the start if the setting is missing. */
val timeLimit = System.getenv("BERTH_PLAN_TIMEOUT_SECONDS").toInt().seconds

class ServiceException(message: String) : RuntimeException(message)

fun outOfTime(plan: String, elapsed: String, ships: String) =
    ServiceException("ERR_BERTH_PLAN_TIMEOUT: plan $plan given up after $elapsed, $ships ships without a place")

fun turnedDown(plan: String, harbour: String) =
    ServiceException("ERR_BERTH_TIDE_UNKNOWN: plan $plan refused, no tide table for $harbour")

fun main() {
    embeddedServer(Netty, port = 10125) {
        routing {
            post("/v1/berth-plans") { call.respond(HttpStatusCode.OK) }
            get("/v1/berth-plans/{planId}") { call.respond(HttpStatusCode.OK) }
            get("/healthz") { call.respondText("ok") }
        }
    }.start(wait = true)
}
