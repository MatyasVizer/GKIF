// What carrick says when something is wrong. The code goes first so that the log can be searched.
#pragma once
#include <string>

inline std::string timed_out(const std::string& cabin, const std::string& elapsed) {
  return std::string("ca:fix-overdue: no position for cabin " + cabin + " within " + elapsed + "");
}

inline std::string refused(const std::string& tower, const std::string& tag) {
  return std::string("ca:tag-unknown: tower " + tower + " read a tag that belongs to no cabin: " + tag + "");
}
