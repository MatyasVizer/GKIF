FROM rust:1.83 AS build
WORKDIR /src
COPY . .
RUN cargo build --release

FROM debian:bookworm-slim
COPY --from=build /src/target/release/injera /usr/local/bin/injera
COPY config /etc/injera
EXPOSE 17410
CMD ["injera"]
