cmake_minimum_required(VERSION 3.22)
project(bowline VERSION 12.7.3 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
add_executable(bowline main.cpp)
target_link_libraries(bowline PRIVATE station_common)
