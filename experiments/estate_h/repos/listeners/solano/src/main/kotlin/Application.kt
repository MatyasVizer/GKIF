package example.calderwick.solano

import io.ktor.http.HttpStatusCode
import io.ktor.server.application.Application
import io.ktor.server.application.createApplicationPlugin
import io.ktor.server.application.install
import io.ktor.server.netty.EngineMain
import io.ktor.server.response.respond
import io.ktor.server.routing.get
import io.ktor.server.routing.post
import io.ktor.server.routing.routing
import kotlin.time.Duration
import kotlinx.coroutines.withTimeout

fun main(args: Array<String>) = EngineMain.main(args)

/** Serves the app on listeners' phones and takes the songs they wish for. */
fun Application.module() {
    val maxWait = Duration.parse(environment.config.property("solano.screenLoadMaxWait").getString())
    install(createApplicationPlugin("MaxWait") { onCall { withTimeout(maxWait) { } } })
    routing {
        post("/v6/song-requests") { call.respond(HttpStatusCode.Created) }
        get("/v6/song-requests/{request_id}") { call.respond(HttpStatusCode.OK) }
    }
}
