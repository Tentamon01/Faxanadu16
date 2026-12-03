#include "core/config.h"

#include <filesystem>
#include <format>
#include <fstream>
#include <sstream>

#include <nlohmann/json.hpp>

namespace fax {

namespace {

using nlohmann::json;

// Reads optional fields from one JSON object section. Missing fields keep their defaults.
class SectionReader {
public:
    SectionReader(const json& root, const char* name, std::string& error)
        : error_(error), name_(name) {
        auto it = root.find(name);
        if (it == root.end()) {
            object_ = nullptr;  // whole section missing: all defaults apply
        } else if (!it->is_object()) {
            fail("expected an object");
        } else {
            object_ = &*it;
        }
    }

    bool ok() const { return ok_; }

    void read_int(const char* key, int& out, int min, int max) {
        const json* value = find(key);
        if (!value) return;
        if (!value->is_number_integer()) return fail_field(key, "expected an integer");
        const auto v = value->get<long long>();
        if (v < min || v > max) {
            return fail_field(key, std::format("must be between {} and {}, got {}", min, max, v));
        }
        out = static_cast<int>(v);
    }

    void read_bool(const char* key, bool& out) {
        const json* value = find(key);
        if (!value) return;
        if (!value->is_boolean()) return fail_field(key, "expected true or false");
        out = value->get<bool>();
    }

    void read_string(const char* key, std::string& out) {
        const json* value = find(key);
        if (!value) return;
        if (!value->is_string()) return fail_field(key, "expected a string");
        out = value->get<std::string>();
    }

private:
    const json* find(const char* key) {
        if (!ok_ || !object_) return nullptr;
        auto it = object_->find(key);
        return it == object_->end() ? nullptr : &*it;
    }

    void fail(const char* message) {
        if (ok_) error_ = std::format("{}: {}", name_, message);
        ok_ = false;
    }

    void fail_field(const char* key, const char* message) {
        if (ok_) error_ = std::format("{}.{}: {}", name_, key, message);
        ok_ = false;
    }

    void fail_field(const char* key, const std::string& message) {
        if (ok_) error_ = std::format("{}.{}: {}", name_, key, message);
        ok_ = false;
    }

    std::string& error_;
    const char* name_;
    const json* object_ = nullptr;
    bool ok_ = true;
};

}  // namespace

bool parse_engine_config(std::string_view json_text, EngineConfig& out, std::string& error) {
    json root;
    try {
        root = json::parse(json_text);
    } catch (const json::exception& e) {
        error = std::format("invalid JSON: {}", e.what());
        return false;
    }
    if (!root.is_object()) {
        error = "top level must be a JSON object";
        return false;
    }

    EngineConfig cfg;

    SectionReader window(root, "window", error);
    if (!window.ok()) return false;
    window.read_int("width", cfg.window.width, 320, 16384);
    window.read_int("height", cfg.window.height, 180, 16384);
    window.read_string("title", cfg.window.title);
    window.read_bool("fullscreen", cfg.window.fullscreen);
    window.read_bool("resizable", cfg.window.resizable);
    if (!window.ok()) return false;

    SectionReader render(root, "render", error);
    if (!render.ok()) return false;
    render.read_int("internal_width", cfg.render.internal_width, 64, 1024);
    render.read_int("internal_height", cfg.render.internal_height, 64, 1024);
    if (!render.ok()) return false;

    SectionReader timing(root, "timing", error);
    if (!timing.ok()) return false;
    timing.read_int("logic_hz", cfg.timing.logic_hz, 30, 240);
    timing.read_int("max_catchup_steps", cfg.timing.max_catchup_steps, 1, 20);
    if (!timing.ok()) return false;

    SectionReader debug(root, "debug", error);
    if (!debug.ok()) return false;
    debug.read_bool("show_fps", cfg.debug.show_fps);
    if (!debug.ok()) return false;

    out = cfg;
    return true;
}

bool load_engine_config(const std::string& path, EngineConfig& out, std::string& error) {
    std::ifstream file{std::filesystem::path(path), std::ios::binary};
    if (!file) {
        error = std::format("{}: cannot open file", path);
        return false;
    }
    std::ostringstream buffer;
    buffer << file.rdbuf();
    std::string inner_error;
    if (!parse_engine_config(buffer.str(), out, inner_error)) {
        error = std::format("{}: {}", path, inner_error);
        return false;
    }
    return true;
}

}  // namespace fax
