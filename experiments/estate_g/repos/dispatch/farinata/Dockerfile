FROM rust:1.83 AS build
WORKDIR /src
COPY . .
RUN cargo build --release

FROM debian:bookworm-slim
COPY --from=build /src/target/release/farinata /usr/local/bin/farinata
COPY config /etc/farinata
EXPOSE 17460
CMD ["farinata"]
