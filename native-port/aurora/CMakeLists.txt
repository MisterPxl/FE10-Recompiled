cmake_minimum_required(VERSION 3.25)
project(fe10_aurora LANGUAGES C CXX)
set(CMAKE_C_STANDARD 11)

set(FE10_AURORA_SOURCE "" CACHE PATH "Aurora source checkout")
if(NOT EXISTS "${FE10_AURORA_SOURCE}/CMakeLists.txt")
    message(FATAL_ERROR "Set FE10_AURORA_SOURCE to the Aurora checkout")
endif()

set(AURORA_RVL ON CACHE BOOL "")
set(AURORA_ENABLE_EXAMPLES OFF CACHE BOOL "")
set(AURORA_ENABLE_TESTS OFF CACHE BOOL "")
set(AURORA_ENABLE_THP ON CACHE BOOL "" FORCE)
set(AURORA_ENABLE_CARD ON CACHE BOOL "")
if(MINGW)
    # Dawn's prebuilt Windows package uses the MSVC C++ ABI.
    set(TRACY_ENABLE OFF CACHE BOOL "Disable the C++ platform callbacks into Dawn" FORCE)
    set(FE10_NOD_ROOT "" CACHE PATH "Extracted nod Windows package (nod.dll and nod.lib)")
    if(FE10_NOD_ROOT)
        add_library(nod::nod SHARED IMPORTED)
        set_target_properties(nod::nod PROPERTIES
            IMPORTED_LOCATION "${FE10_NOD_ROOT}/bin/nod.dll"
            IMPORTED_IMPLIB "${FE10_NOD_ROOT}/lib/nod.lib"
            INTERFACE_INCLUDE_DIRECTORIES "${FE10_NOD_ROOT}/include")
        # Aurora's Windows package lookup otherwise expects MinGW filenames.
        set(AURORA_NOD_PROVIDER system)
        set(nod_FOUND TRUE)
    endif()
endif()
add_subdirectory("${FE10_AURORA_SOURCE}" aurora)

# Release the last GX references before Dawn shuts down its compiler runtime.
set(aurora_gx_source "${FE10_AURORA_SOURCE}/lib/gx/gx.cpp")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${aurora_gx_source}")
file(READ "${aurora_gx_source}" aurora_gx_code)
set(gx_release "  sTextureBindGroupLayout = {};")
string(FIND "${aurora_gx_code}" "${gx_release}" gx_release_pos)
if(gx_release_pos EQUAL -1)
    message(FATAL_ERROR "Aurora's GX shutdown needs to be rechecked")
endif()
string(REPLACE "${gx_release}"
    "  g_emptyTextureBindGroup = {};\n  sPipelineLayout = {};\n  sEmptyTextureView = {};\n  sEmptyTexture = {};\n  sEmptySampler = {};\n${gx_release}"
    aurora_gx_code "${aurora_gx_code}")
set(gx_shutdown_source "${CMAKE_CURRENT_BINARY_DIR}/gx.cpp")
file(WRITE "${gx_shutdown_source}" "${aurora_gx_code}")
get_target_property(aurora_gx_sources aurora_gx SOURCES)
list(REMOVE_ITEM aurora_gx_sources lib/gx/gx.cpp)
set_property(TARGET aurora_gx PROPERTY SOURCES "${aurora_gx_sources};${gx_shutdown_source}")
target_include_directories(aurora_gx PRIVATE "${FE10_AURORA_SOURCE}/lib/gx")

# FE10's movies were made for the console decoder, whose quarter IDCT swaps columns 3 and 4 of rows holding only
# their first two coefficients.
set(aurora_thp_source "${FE10_AURORA_SOURCE}/lib/dolphin/thp/THPDec.cpp")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${aurora_thp_source}")
file(READ "${aurora_thp_source}" aurora_thp_code)
set(thp_idct "constexpr bool kBuggyQuarterIdct = false;")
string(FIND "${aurora_thp_code}" "${thp_idct}" thp_idct_pos)
if(thp_idct_pos EQUAL -1)
    message(FATAL_ERROR "Aurora's THP quarter IDCT needs to be rechecked")
endif()
string(REPLACE "${thp_idct}" "constexpr bool kBuggyQuarterIdct = true;" aurora_thp_code "${aurora_thp_code}")
set(thp_console_source "${CMAKE_CURRENT_BINARY_DIR}/aurora_thp/THPDec.cpp")
file(WRITE "${thp_console_source}" "${aurora_thp_code}")
get_target_property(aurora_thp_sources aurora_thp SOURCES)
list(REMOVE_ITEM aurora_thp_sources lib/dolphin/thp/THPDec.cpp)
set_property(TARGET aurora_thp PROPERTY SOURCES "${aurora_thp_sources};${thp_console_source}")
target_include_directories(aurora_thp PRIVATE "${FE10_AURORA_SOURCE}/lib/dolphin/thp")

if(MINGW)
    # MinGW provides these shell declarations through shlobj.h.
    set(card_compat "${CMAKE_CURRENT_BINARY_DIR}/card-compat")
    file(WRITE "${card_compat}/shlobj_core.h" "#include <shlobj.h>\n")
    target_include_directories(aurora_card PRIVATE "${card_compat}")
    target_link_libraries(aurora_card PRIVATE shell32 ole32)
    # MinGW's COM wrappers use the Windows OLE imports directly.
    get_target_property(aurora_core_libraries aurora_core LINK_LIBRARIES)
    list(REMOVE_ITEM aurora_core_libraries comsuppw.lib)
    set_property(TARGET aurora_core PROPERTY LINK_LIBRARIES "${aurora_core_libraries}")
    get_target_property(aurora_core_interface aurora_core INTERFACE_LINK_LIBRARIES)
    list(REMOVE_ITEM aurora_core_interface "$<LINK_ONLY:comsuppw.lib>")
    set_property(TARGET aurora_core PROPERTY INTERFACE_LINK_LIBRARIES "${aurora_core_interface}")
    target_link_libraries(aurora_core PRIVATE ole32 oleaut32)
endif()

add_library(fe10_aurora SHARED display.c input.c texture.c capture.c pipe.c mtx44.c exports.def)
target_link_libraries(fe10_aurora PRIVATE aurora::gx aurora::vi aurora::dvd aurora::card aurora::pad aurora::wpad aurora::kpad
    aurora::mtx aurora::thp)
set_target_properties(fe10_aurora PROPERTIES PREFIX "")
if(MINGW AND AURORA_DAWN_PROVIDER STREQUAL "package")
    # Clang's GNU ABI reuses the tail of ChainedStruct, unlike the MSVC DLL.
    get_filename_component(dawn_package "${Dawn_DIR}/../../.." ABSOLUTE)
    set(dawn_header "${dawn_package}/include/dawn/native/DawnNative.h")
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${dawn_header}")
    file(READ "${dawn_header}" dawn_native)
    set(dawn_field "    uint32_t additionalRuntimeSearchPathsCount = 0;")
    if(NOT dawn_native MATCHES "${dawn_field}")
        message(FATAL_ERROR "The prebuilt Dawn descriptor layout needs to be rechecked")
    endif()
    string(REPLACE "${dawn_field}"
        "    uint32_t msvcChainedStructPadding = 0;\n${dawn_field}" dawn_native "${dawn_native}")
    set(dawn_compat "${CMAKE_CURRENT_BINARY_DIR}/dawn-compat")
    file(WRITE "${dawn_compat}/dawn/native/DawnNative.h" "${dawn_native}")
    target_include_directories(aurora_core BEFORE PRIVATE "${dawn_compat}")
    target_include_directories(fe10_aurora BEFORE PRIVATE "${dawn_compat}")
    target_sources(fe10_aurora PRIVATE dawn_descriptor.cpp)
    target_compile_features(fe10_aurora PRIVATE cxx_std_20)
endif()
