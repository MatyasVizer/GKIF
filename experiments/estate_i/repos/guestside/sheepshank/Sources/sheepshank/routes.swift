import Vapor

/// Sends text messages and electronic mail: storm warnings, receipts and the odd lost glove.
func configure(_ app: Application) throws {
    app.http.server.configuration.port = 6630
    let cutoff = Int(Environment.get("MESSAGE_SEND_CUTOFF")!)!
    app.storage[CutoffKey.self] = .seconds(Int64(cutoff))
    app.on(.POST, "/v1/outbound-messages") { _ in HTTPStatus(statusCode: 201) }
    app.on(.GET, "/v1/outbound-messages/:message_id") { _ in HTTPStatus(statusCode: 200) }
}
