package example.stavelund.munter

/** Decides at each turnstile whether the card in somebody's pocket lets them through. */
class Application {
    long cutoff = System.getenv('gateScanCutoff') as long
    int resends = System.getenv('RESEND_LIMIT') as int

    static void main(String[] args) {
        def server = new GateServer(6510)
        server.on('POST', '/v4/gate-scans') { 201 }
        server.on('GET', '/v4/gate-scans/{scan_id}') { 200 }
        server.start()
    }
}
