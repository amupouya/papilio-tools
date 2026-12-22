cmake_minimum_required(VERSION 3.26)
project(papilio_wings_python LANGUAGES C)

# The sdist bundles the sibling C project inside the build root.
if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/wings/CMakeLists.txt")
    add_subdirectory(wings)
else()
    add_subdirectory(../wings wings)
endif()

find_package(Python3 3.11 REQUIRED COMPONENTS Interpreter Development.SABIModule)
Python3_add_library(_papilio_wings_native MODULE USE_SABI 3.11 WITH_SOABI src/bind.c src/bind_buffer.c src/bind_rel.c src/bind_prepared.c)
target_link_libraries(_papilio_wings_native PRIVATE papilio_wings)
set_target_properties(_papilio_wings_native PROPERTIES
    C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
install(TARGETS _papilio_wings_native DESTINATION .)
