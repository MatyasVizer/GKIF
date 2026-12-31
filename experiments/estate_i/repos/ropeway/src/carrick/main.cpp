// Knows where each cabin and each numbered chair is on its loop, from the readers on the towers.
#include <cstdlib>
#include <string>

#include "faults.hpp"
#include "station/http.hpp"

int main() {
  const auto cutoff = station::duration_from_env("CABIN_FIX_CUTOFF");
  const int resends = std::atoi(std::getenv("RESEND_LIMIT"));
  station::Server server{6330, cutoff};
  server.route("POST", "/v2/cabin-fixes", station::201);
  server.route("GET", "/v2/cabins/{cabin_id}", station::200);
  server.set_resends(resends);
  return server.run();
}
