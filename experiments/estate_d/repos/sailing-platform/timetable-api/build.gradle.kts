plugins {
    kotlin("jvm") version "2.1.0"
    id("io.ktor.plugin") version "3.0.2"
}

group = "example.tolvanes"
version = "3.12.0"

application {
    mainClass.set("example.tolvanes.timetable_api.MainKt")
}

dependencies {
    implementation("io.ktor:ktor-server-netty")
    implementation("io.ktor:ktor-client-cio")
}
