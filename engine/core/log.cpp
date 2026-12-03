#include "core/log.h"

#include <cstdio>

namespace fax::log {

namespace {

Level g_min_level = Level::Info;

const char* label(Level level) {
    switch (level) {
        case Level::Debug: return "DEBUG";
        case Level::Info: return "INFO";
        case Level::Warn: return "WARN";
        case Level::Error: return "ERROR";
    }
    return "?";
}

}  // namespace

void set_min_level(Level level) {
    g_min_level = level;
}

Level min_level() {
    return g_min_level;
}

void write(Level level, std::string_view message) {
    if (level < g_min_level) return;
    std::fprintf(stderr, "[%s] %.*s\n", label(level), static_cast<int>(message.size()), message.data());
}

}  // namespace fax::log
