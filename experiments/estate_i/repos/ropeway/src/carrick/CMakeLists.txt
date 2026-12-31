cmake_minimum_required(VERSION 3.22)
project(carrick VERSION 4.12.1 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
add_executable(carrick main.cpp)
target_link_libraries(carrick PRIVATE station_common)
