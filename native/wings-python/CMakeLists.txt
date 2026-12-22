cmake_minimum_required(VERSION 3.26)
if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
    project(papilio_wings_native LANGUAGES C)
endif()

add_library(papilio_wings STATIC src/rows.c src/project.c src/keys.c src/map.c src/group.c src/stats.c src/order.c src/lookup.c src/join.c src/set.c)
target_include_directories(papilio_wings PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/src")
set_target_properties(papilio_wings PROPERTIES
    C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO POSITION_INDEPENDENT_CODE YES)
if(UNIX)
    target_link_libraries(papilio_wings PUBLIC m)
endif()

if(SKBUILD)
    find_package(Python3 3.11 REQUIRED COMPONENTS Interpreter Development.SABIModule)
    Python3_add_library(_papilio_wings_native MODULE USE_SABI 3.11 WITH_SOABI src/bind.c src/bind_buffer.c src/bind_rel.c src/bind_prepared.c)
    target_link_libraries(_papilio_wings_native PRIVATE papilio_wings)
    set_target_properties(_papilio_wings_native PROPERTIES
        C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
    install(TARGETS _papilio_wings_native DESTINATION .)
endif()
