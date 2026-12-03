#include <string>
#include <vector>

#include "core/config.h"
#include "core/scene.h"
#include "core/scene_stack.h"
#include "core/timing.h"
#include "input/input_state.h"
#include "test_framework.h"

using namespace fax;

// ---- Fixed-step timing -----------------------------------------------------

FAX_TEST(fixed_step_runs_one_update_per_sixtieth_second) {
    FixedStepClock clock(60, 5);
    int total = 0;
    for (int i = 0; i < 60; ++i) total += clock.advance(1.0 / 60.0);
    FAX_CHECK(total == 60);
}

FAX_TEST(fixed_step_handles_display_rates_faster_than_logic) {
    // 144 Hz display: about 2 frames per 5 logic updates. Total must still be exact.
    FixedStepClock clock(60, 5);
    int total = 0;
    for (int i = 0; i < 144; ++i) total += clock.advance(1.0 / 144.0);
    FAX_CHECK(total == 60);
}

FAX_TEST(fixed_step_caps_catch_up_and_drops_backlog) {
    FixedStepClock clock(60, 5);
    // A 2-second stall is clamped to 0.25 s (15 steps), then capped to 5, and the rest is dropped.
    FAX_CHECK(clock.advance(2.0) == 5);
    FAX_CHECK(clock.advance(0.0) == 0);
}

FAX_TEST(fixed_step_ignores_negative_time) {
    FixedStepClock clock(60, 5);
    FAX_CHECK(clock.advance(-1.0) == 0);
}

// ---- Input edges -----------------------------------------------------------

FAX_TEST(input_press_between_updates_is_not_lost) {
    InputTracker tracker;
    tracker.sample(0);
    tracker.sample(action_bit(Action::Jump));  // pressed and held over this frame
    tracker.sample(0);                         // released before any update ran
    const InputState state = tracker.consume_update();
    FAX_CHECK(state.just_pressed(Action::Jump));
    FAX_CHECK(!state.down(Action::Jump));
    // Consumed: the next update must not see the same press again.
    FAX_CHECK(!tracker.consume_update().just_pressed(Action::Jump));
}

FAX_TEST(input_held_state_is_reported_each_update) {
    InputTracker tracker;
    tracker.sample(action_bit(Action::Left));
    FAX_CHECK(tracker.consume_update().down(Action::Left));
    FAX_CHECK(tracker.consume_update().down(Action::Left));
    FAX_CHECK(!tracker.consume_update().just_pressed(Action::Left));
}

// ---- Config parsing --------------------------------------------------------

FAX_TEST(config_defaults_apply_for_empty_object) {
    EngineConfig cfg;
    std::string error;
    FAX_CHECK(parse_engine_config("{}", cfg, error));
    FAX_CHECK(cfg.render.internal_width == 384);
    FAX_CHECK(cfg.render.internal_height == 216);
    FAX_CHECK(cfg.timing.logic_hz == 60);
}

FAX_TEST(config_reads_values) {
    EngineConfig cfg;
    std::string error;
    const char* text = R"({"window":{"width":800,"title":"T","fullscreen":true},
                           "render":{"internal_width":256,"internal_height":224}})";
    FAX_CHECK(parse_engine_config(text, cfg, error));
    FAX_CHECK(cfg.window.width == 800);
    FAX_CHECK(cfg.window.title == "T");
    FAX_CHECK(cfg.window.fullscreen);
    FAX_CHECK(cfg.render.internal_height == 224);
}

FAX_TEST(config_reports_wrong_type_with_field_path) {
    EngineConfig cfg;
    std::string error;
    FAX_CHECK(!parse_engine_config(R"({"window":{"width":"wide"}})", cfg, error));
    FAX_CHECK(error == "window.width: expected an integer");
}

FAX_TEST(config_reports_out_of_range_value) {
    EngineConfig cfg;
    std::string error;
    FAX_CHECK(!parse_engine_config(R"({"timing":{"logic_hz":1000}})", cfg, error));
    FAX_CHECK(error.find("timing.logic_hz") == 0);
}

FAX_TEST(config_reports_syntax_error) {
    EngineConfig cfg;
    std::string error;
    FAX_CHECK(!parse_engine_config("{ nope", cfg, error));
    FAX_CHECK(error.find("invalid JSON") == 0);
}

FAX_TEST(config_missing_file_names_the_path) {
    EngineConfig cfg;
    std::string error;
    FAX_CHECK(!load_engine_config("no/such/engine.json", cfg, error));
    FAX_CHECK(error.find("no/such/engine.json") == 0);
}

// ---- Scene stack -----------------------------------------------------------

namespace {

std::vector<std::string>* g_events = nullptr;

class RecordingScene final : public Scene {
public:
    explicit RecordingScene(std::string id) : id_(std::move(id)) {}
    const char* name() const override { return id_.c_str(); }
    void on_enter() override { g_events->push_back("enter:" + id_); }
    void on_exit() override { g_events->push_back("exit:" + id_); }
    void update(const InputState&, SceneCommands&) override {}
    void render(Image&, const FrameInfo&) override {}

private:
    std::string id_;
};

}  // namespace

FAX_TEST(scene_stack_push_replace_pop_order) {
    std::vector<std::string> events;
    g_events = &events;
    SceneStack stack;
    stack.push(std::make_unique<RecordingScene>("a"));

    SceneCommands replace_b;
    replace_b.replace(std::make_unique<RecordingScene>("b"));
    FAX_CHECK(!stack.apply(replace_b));

    SceneCommands push_c;
    push_c.push(std::make_unique<RecordingScene>("c"));
    FAX_CHECK(!stack.apply(push_c));
    FAX_CHECK(stack.depth() == 2);

    SceneCommands pop;
    pop.pop();
    FAX_CHECK(!stack.apply(pop));

    const std::vector<std::string> expected = {"enter:a", "exit:a", "enter:b", "enter:c", "exit:c"};
    FAX_CHECK(events == expected);
    FAX_CHECK(stack.depth() == 1);
    g_events = nullptr;
}

FAX_TEST(scene_stack_reports_quit_request) {
    SceneStack stack;
    SceneCommands commands;
    commands.request_quit();
    FAX_CHECK(stack.apply(commands));
}

FAX_TEST(scene_stack_pop_on_empty_is_harmless) {
    SceneStack stack;
    SceneCommands commands;
    commands.pop();
    FAX_CHECK(!stack.apply(commands));
    FAX_CHECK(stack.empty());
}
