cmake_minimum_required(VERSION 3.26)
project(papilio_numeric_python LANGUAGES C)

find_package(Python3 3.11 REQUIRED COMPONENTS Interpreter Development.SABIModule)

execute_process(
    COMMAND "${Python3_EXECUTABLE}" -c [=[
from importlib.metadata import distribution
from pathlib import Path

import scipy_openblas32 as blas

package = distribution("scipy-openblas32")
license_path = next(p for p in package.files if p.as_posix().endswith("licenses/LICENSE.txt"))
print(Path(blas.get_include_dir()).as_posix())
print((Path(blas.get_lib_dir()) / blas.get_library(fullname=True)).as_posix())
print(Path(package.locate_file(license_path)).as_posix())
]=]
    OUTPUT_VARIABLE openblas_paths
    OUTPUT_STRIP_TRAILING_WHITESPACE
    COMMAND_ERROR_IS_FATAL ANY
)
string(REPLACE "\n" ";" openblas_paths "${openblas_paths}")
list(GET openblas_paths 0 openblas_include)
list(GET openblas_paths 1 openblas_library)
list(GET openblas_paths 2 openblas_license)

# The sdist bundles the sibling C project inside the build root.
if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/numeric/CMakeLists.txt")
    add_subdirectory(numeric)
else()
    add_subdirectory(../numeric numeric)
endif()

Python3_add_library(_core MODULE USE_SABI 3.11 WITH_SOABI
    src/buffer.c src/core.c src/numeric.c src/reduce.c src/scan.c src/cast.c src/blas.c src/quantile.c)
target_compile_features(_core PRIVATE c_std_11)
target_link_libraries(_core PRIVATE papilio_numeric)
set_target_properties(_core PROPERTIES SKIP_BUILD_RPATH TRUE)

install(TARGETS _core DESTINATION _papilio_tools_native)
install(FILES "${openblas_license}" DESTINATION _papilio_tools_native/licenses
        RENAME OpenBLAS.txt)
