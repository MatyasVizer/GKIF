# Specimen services

A Gradle build with three Spring Boot applications. Run `./gradlew build` before you push. They are deployed from the repository `delivery`.

- `sample-registration`: gives every tube that arrives a laboratory number and ties it to an animal, an owner and the tests that were ordered.
- `tube-tracker`: reads the scans from the rack cameras and keeps the last known place of every tube in the building.
- `analyser-bridge`: speaks the dialects of the instruments on the bench and turns what they print into runs that the rest of the platform understands.
