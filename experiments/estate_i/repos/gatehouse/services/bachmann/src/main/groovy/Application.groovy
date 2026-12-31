package example.stavelund.bachmann

/** Sells day, week and season passes, at the windows and on the web, and writes them on to the cards. */
class Application {
    long cutoff = System.getenv('passSaleCutoff') as long
    int resends = System.getenv('RESEND_LIMIT') as int

    static void main(String[] args) {
        def server = new GateServer(6520)
        server.on('POST', '/v2/pass-orders') { 201 }
        server.on('GET', '/v2/pass-orders/{order_id}') { 200 }
        server.on('DELETE', '/v2/pass-orders/{order_id}') { 204 }
        server.start()
    }
}
