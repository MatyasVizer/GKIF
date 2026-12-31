package example.tolvanes.crew_roster

import io.ktor.http.*
import io.ktor.server.engine.*
import io.ktor.server.netty.*
import io.ktor.server.response.*
import io.ktor.server.routing.*
import kotlin.time.Duration.Companion.seconds

// Plans who works on which ship and checks the plan against the rules on rest.

/** Fails at the start if the setting is missing. */
val timeLimit = System.getenv("ROSTER_CHECK_TIMEOUT_SECONDS").toInt().seconds
val httpRetries = System.getenv("HTTP_RETRIES").toInt()

class ServiceException(message: String) : RuntimeException(message)

fun outOfTime(week: String, elapsed: String) =
    ServiceException("ERR_ROSTER_CHECK_TIMEOUT: roster for week $week not checked in $elapsed")

fun turnedDown(sailor: String, sailing: String) =
    ServiceException("ERR_ROSTER_REST_TOO_SHORT: sailor $sailor has too little rest before sailing $sailing")

fun main() {
    embeddedServer(Netty, port = 10370) {
        routing {
            post("/v1/duty-rosters") { call.respond(HttpStatusCode.OK) }
            get("/v1/duty-rosters/{rosterWeek}") { call.respond(HttpStatusCode.OK) }
            get("/healthz") { call.respondText("ok") }
        }
    }.start(wait = true)
}
