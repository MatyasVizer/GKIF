// Watches the drive of every lift and passes stop and start orders from the control room to the stations.
#include <cstdlib>
#include <string>

#include "faults.hpp"
#include "station/http.hpp"

int main() {
  const auto cutoff = station::duration_from_env("LIFT_STOP_CUTOFF");
  const int resends = std::atoi(std::getenv("RESEND_LIMIT"));
  station::Server server{6310, cutoff};
  server.route("POST", "/v1/stop-orders", station::201);
  server.route("GET", "/v1/stop-orders/{order_id}", station::200);
  server.route("DELETE", "/v1/stop-orders/{order_id}", station::204);
  server.set_resends(resends);
  return server.run();
}
