package example.stavelund.turkshead

/** Compares at night what the windows, the web shop and the hire counter say they took with what the bank says. */
class Application {
    long cutoff = System.getenv('takingsCloseCutoff') as long
    int resends = System.getenv('RESEND_LIMIT') as int

    static void main(String[] args) {
        new HealthEndpoint(6530).start()
        new NightClose().run()
    }
}
