cmake_minimum_required(VERSION 3.26)
project(papilio_numeric LANGUAGES C)

add_library(papilio_numeric STATIC
    src/numeric.c src/reduce.c src/scan.c src/cast.c src/blas.c src/quantile.c)
target_include_directories(papilio_numeric PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/include")
set_target_properties(papilio_numeric PROPERTIES
    C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO POSITION_INDEPENDENT_CODE YES)
if(openblas_library)
    target_compile_definitions(papilio_numeric PRIVATE NUM_USE_OPENBLAS)
    target_include_directories(papilio_numeric SYSTEM PRIVATE "${openblas_include}")
    target_link_libraries(papilio_numeric PUBLIC "${openblas_library}")
endif()
if(UNIX)
    target_link_libraries(papilio_numeric PUBLIC m)
endif()

if(PROJECT_IS_TOP_LEVEL)
    enable_testing()
    add_executable(numeric_kernels tests/test_kernels.c)
    target_link_libraries(numeric_kernels PRIVATE papilio_numeric)
    add_test(NAME numeric_kernels COMMAND numeric_kernels)
endif()
