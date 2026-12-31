// What bowline says when something is wrong. The code goes first so that the log can be searched.
#pragma once
#include <string>

inline std::string timed_out(const std::string& lift, const std::string& elapsed) {
  return std::string("bw:stop-unconfirmed: lift " + lift + " did not confirm the order within " + elapsed + "");
}

inline std::string refused(const std::string& lift, const std::string& since) {
  return std::string("bw:station-silent: station of lift " + lift + " has not reported since " + since + "");
}
