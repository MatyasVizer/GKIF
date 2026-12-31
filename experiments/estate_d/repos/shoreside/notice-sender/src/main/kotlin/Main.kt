package example.tolvanes.notice_sender

import io.ktor.http.*
import io.ktor.server.engine.*
import io.ktor.server.netty.*
import io.ktor.server.response.*
import io.ktor.server.routing.*
import kotlin.time.Duration.Companion.seconds

// Tells passengers by text message or mail that their ship is late, early or not going.

/** Fails at the start if the setting is missing. */
val timeLimit = System.getenv("NOTICE_DELIVERY_TIMEOUT_SECONDS").toInt().seconds
val httpRetries = System.getenv("HTTP_RETRIES").toInt()

class ServiceException(message: String) : RuntimeException(message)

fun outOfTime(notice: String, provider: String, elapsed: String) =
    ServiceException("ERR_NOTICE_DELIVERY_TIMEOUT: notice $notice not taken over by $provider in $elapsed")

fun turnedDown(booking: String) =
    ServiceException("ERR_NOTICE_NO_CONTACT: booking $booking has neither a telephone number nor a mail address")

fun main() {
    embeddedServer(Netty, port = 10385) {
        routing {
            post("/v2/passenger-notices") { call.respond(HttpStatusCode.OK) }
            get("/v2/passenger-notices/{noticeId}") { call.respond(HttpStatusCode.OK) }
            get("/healthz") { call.respondText("ok") }
        }
    }.start(wait = true)
}
