/// Messages of sheepshank.
enum Faults {
    static func timedOut(_ message: String, _ elapsed: String) -> String {
        "sh:carrier-slow: message \(message) was not handed to the carrier within \(elapsed)"
    }
    static func refused(_ message: String, _ reason: String) -> String {
        "sh:number-refused: carrier refused the number for message \(message): \(reason)"
    }
}
