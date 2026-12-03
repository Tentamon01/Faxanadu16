#pragma once

#include <string_view>

namespace fax::log {

enum class Level { Debug = 0, Info = 1, Warn = 2, Error = 3 };

// Messages below this level are discarded. Default: Info.
void set_min_level(Level level);
Level min_level();

// Writes one line to stderr: "[LEVEL] message".
void write(Level level, std::string_view message);

inline void debug(std::string_view message) { write(Level::Debug, message); }
inline void info(std::string_view message) { write(Level::Info, message); }
inline void warn(std::string_view message) { write(Level::Warn, message); }
inline void error(std::string_view message) { write(Level::Error, message); }

}  // namespace fax::log
