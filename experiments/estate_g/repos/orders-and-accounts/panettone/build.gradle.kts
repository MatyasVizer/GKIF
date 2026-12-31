plugins {
    java
    id("io.quarkus") version "3.17.5"
}

group = "example.wrenbury"
version = "6.8.2"

dependencies {
    implementation(enforcedPlatform("io.quarkus.platform:quarkus-bom:3.17.5"))
    implementation("io.quarkus:quarkus-rest-jackson")
    implementation("io.quarkus:quarkus-rest-client")
}
