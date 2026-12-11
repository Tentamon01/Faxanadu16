cmake_minimum_required(VERSION 3.28)
project(Faxanadu LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(MSVC)
    # Warnings are errors in project code. Third-party code is compiled with
    # its warnings suppressed per file (see below).
    add_compile_options(/W4 /WX /permissive- /utf-8)
endif()

set(FAX_THIRD_PARTY ${CMAKE_CURRENT_SOURCE_DIR}/third_party)
set(FAX_SDL3_DIR ${FAX_THIRD_PARTY}/SDL3)

# ---------------------------------------------------------------------------
# Engine core: platform-independent. Must not include SDL headers.
# ---------------------------------------------------------------------------
add_library(faxanadu_engine STATIC
    engine/anim/animation.cpp
    engine/combat/battle.cpp
    engine/combat/combat.cpp
    engine/core/application.cpp
    engine/core/config.cpp
    engine/core/log.cpp
    engine/core/scene_stack.cpp
    engine/core/timing.cpp
    engine/debug/debug_text.cpp
    engine/gameplay/enemy.cpp
    engine/gameplay/player_controller.cpp
    engine/gfx/camera.cpp
    engine/gfx/draw.cpp
    engine/gfx/image.cpp
    engine/gfx/integer_scale.cpp
    engine/gfx/lighting.cpp
    engine/gfx/palette.cpp
    engine/gfx/particles.cpp
    engine/gfx/spritesheet.cpp
    engine/gfx/tileset.cpp
    engine/gfx/ui.cpp
    engine/input/key_bindings.cpp
    engine/resources/content_loader.cpp
    engine/rpg/rpg.cpp
    engine/rpg/hero_edit.cpp
    engine/rpg/save_game.cpp
    engine/resources/image_cache.cpp
    engine/resources/image_io.cpp
    engine/resources/stb_impl.cpp
    engine/physics/tile_move.cpp
    engine/world/area_walker.cpp
    engine/world/background.cpp
    engine/world/tilemap.cpp
    engine/world/world_state.cpp
)
target_include_directories(faxanadu_engine
    PUBLIC
        ${CMAKE_CURRENT_SOURCE_DIR}/engine
        ${FAX_THIRD_PARTY}/json
        ${FAX_THIRD_PARTY}/stb
)
# stb is third-party C code: silence its warnings only in the files that include it.
if(MSVC)
    set_source_files_properties(
        engine/resources/stb_impl.cpp
        engine/resources/image_io.cpp
        PROPERTIES COMPILE_OPTIONS "/W0"
    )
endif()

# ---------------------------------------------------------------------------
# PC platform: SDL3 window, input and presentation.
# ---------------------------------------------------------------------------
add_library(faxanadu_platform_pc STATIC
    engine/platform/pc/sdl_platform.cpp
)
if(EMSCRIPTEN)
    # Web build: SDL3 comes from Emscripten's own port, not the vendored Windows files.
    target_compile_options(faxanadu_platform_pc PUBLIC --use-port=sdl3)
    target_link_libraries(faxanadu_platform_pc PUBLIC faxanadu_engine)
else()
    target_include_directories(faxanadu_platform_pc PUBLIC ${FAX_SDL3_DIR}/include)
    target_link_libraries(faxanadu_platform_pc
        PUBLIC faxanadu_engine
        PRIVATE ${FAX_SDL3_DIR}/lib/x64/SDL3.lib
    )
endif()

# ---------------------------------------------------------------------------
# Game executable (Milestone 1: rendering and loop test scenes).
# ---------------------------------------------------------------------------
add_executable(faxanadu
    game/src/main.cpp
    game/src/scenes/editor_scene.cpp
    game/src/scenes/bestiary_scene.cpp
    game/src/scenes/box_scene.cpp
    game/src/scenes/combat_scene.cpp
    game/src/scenes/menu_scenes.cpp
    game/src/scenes/pattern_scene.cpp
    game/src/scenes/platformer_scene.cpp
    game/src/scenes/scroll_scene.cpp
    game/src/scenes/showcase_scene.cpp
    game/src/scenes/world_scene.cpp
)
target_include_directories(faxanadu PRIVATE game/src)
# Where the editor writes, besides the copy of content beside the program.
target_compile_definitions(faxanadu PRIVATE FAX_SOURCE_DIR="${CMAKE_SOURCE_DIR}")
target_link_libraries(faxanadu PRIVATE faxanadu_platform_pc)

if(EMSCRIPTEN)
    # Browser build: one HTML page with the game's data bundled in. Only the engine
    # configuration and the content folder are packed; nothing else from config/
    # (it holds local-only files such as the Discord webhook).
    set_target_properties(faxanadu PROPERTIES SUFFIX ".html")
    # Relink (and repack the data file) when any bundled file changes.
    file(GLOB_RECURSE FAX_WEB_DATA CONFIGURE_DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/content/* ${CMAKE_CURRENT_SOURCE_DIR}/web/shell.html)
    set_target_properties(faxanadu PROPERTIES LINK_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/config/engine.json;${FAX_WEB_DATA}")
    target_link_options(faxanadu PRIVATE
        --use-port=sdl3
        -sASYNCIFY
        -sALLOW_MEMORY_GROWTH=1
        -sINITIAL_MEMORY=64MB
        -sEXIT_RUNTIME=0
        -sFORCE_FILESYSTEM=1
        -lidbfs.js
        "SHELL:--preload-file ${CMAKE_CURRENT_SOURCE_DIR}/config/engine.json@config/engine.json"
        "SHELL:--preload-file ${CMAKE_CURRENT_SOURCE_DIR}/content@content"
        "SHELL:--shell-file ${CMAKE_CURRENT_SOURCE_DIR}/web/shell.html"
    )
else()
    # Runtime files next to the executable: SDL3.dll, engine configuration and test content.
    add_custom_command(TARGET faxanadu POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            ${FAX_SDL3_DIR}/lib/x64/SDL3.dll $<TARGET_FILE_DIR:faxanadu>/SDL3.dll
        COMMAND ${CMAKE_COMMAND} -E copy_directory
            ${CMAKE_CURRENT_SOURCE_DIR}/config $<TARGET_FILE_DIR:faxanadu>/config
        COMMAND ${CMAKE_COMMAND} -E copy_directory
            ${CMAKE_CURRENT_SOURCE_DIR}/content $<TARGET_FILE_DIR:faxanadu>/content
        VERBATIM
    )
endif()

if(EMSCRIPTEN)
    return()   # the screenshot tool and unit tests are desktop-only
endif()

# ---------------------------------------------------------------------------
# Screenshot tool: plays a script of key presses on the world scene, no window.
# ---------------------------------------------------------------------------
add_executable(faxanadu_shots
    tools/shots/shots.cpp
    game/src/scenes/editor_scene.cpp
    game/src/scenes/menu_scenes.cpp
    game/src/scenes/world_scene.cpp
)
target_include_directories(faxanadu_shots PRIVATE game/src)
target_link_libraries(faxanadu_shots PRIVATE faxanadu_engine)
add_dependencies(faxanadu_shots faxanadu)   # uses the content copied next to the game

# ---------------------------------------------------------------------------
# Unit tests: engine only, no SDL. Run: faxanadu_tests
# ---------------------------------------------------------------------------
add_executable(faxanadu_tests
    tests/unit/test_main.cpp
    tests/unit/ambience_tests.cpp
    tests/unit/combat_tests.cpp
    tests/unit/core_tests.cpp
    tests/unit/content_tests.cpp
    tests/unit/enemy_tests.cpp
    tests/unit/gameplay_tests.cpp
    tests/unit/hero_edit_tests.cpp
    tests/unit/save_game_tests.cpp
    tests/unit/key_binding_tests.cpp
    tests/unit/gfx_tests.cpp
    tests/unit/graphics2_tests.cpp
    tests/unit/math_tests.cpp
    tests/unit/physics_tests.cpp
    tests/unit/resource_tests.cpp
    tests/unit/rpg_tests.cpp
    tests/unit/showcase_tests.cpp
    tests/unit/ui_tests.cpp
    tests/unit/world_tests.cpp
    tests/unit/battle_tests.cpp
)
target_include_directories(faxanadu_tests PRIVATE tests/unit)
target_link_libraries(faxanadu_tests PRIVATE faxanadu_engine)

# Content-loading tests read content/test, so the content folder sits next to the test executable.
add_custom_command(TARGET faxanadu_tests POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E copy_directory
        ${CMAKE_CURRENT_SOURCE_DIR}/content $<TARGET_FILE_DIR:faxanadu_tests>/content
    VERBATIM
)

enable_testing()
add_test(NAME faxanadu_unit_tests COMMAND faxanadu_tests)
