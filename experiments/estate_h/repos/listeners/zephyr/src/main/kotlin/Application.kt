package example.calderwick.zephyr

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

/** Knows who has signed up, which stations they like and whether they want our letter. */
fun Application.module() {
    val maxWait = Duration.parse(environment.config.property("zephyr.signInMaxWait").getString())
    install(createApplicationPlugin("MaxWait") { onCall { withTimeout(maxWait) { } } })
    routing {
        post("/v1/listeners") { call.respond(HttpStatusCode.Created) }
        get("/v1/listeners/{listener_id}") { call.respond(HttpStatusCode.OK) }
    }
}
