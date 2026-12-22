cmake_minimum_required(VERSION 3.26)
project(wings_kernel_tests LANGUAGES C)

enable_testing()
add_subdirectory("../../src/papilio_tools/wings/_internal" wings)

foreach(target IN ITEMS kernels query)
    add_executable(wings_${target} test_${target}.c)
    target_link_libraries(wings_${target} PRIVATE papilio_wings)
    add_test(NAME wings_${target} COMMAND wings_${target})
    set_target_properties(wings_${target} PROPERTIES
        C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
endforeach()

foreach(target IN ITEMS papilio_wings wings_kernels wings_query)
    if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(${target} PRIVATE
            -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror)
    endif()
endforeach()
