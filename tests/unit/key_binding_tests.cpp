#include "input/key_bindings.h"
#include "test_framework.h"

using namespace fax;

namespace {

KeyBindings sample() {
    KeyBindings bindings;
    for (int a = 0; a < KeyBindings::kRebindable; ++a) {
        bindings.set_default(static_cast<Action>(a), 10 + a, a == 0 ? 50 : 0);
    }
    bindings.set_default(Action::Debug, 90, 0);
    return bindings;
}

}  // namespace

FAX_TEST(a_key_in_use_changes_places_with_the_one_it_replaces) {
    KeyBindings bindings = sample();
    const int jump = bindings.key(Action::Jump, 0);
    const int attack = bindings.key(Action::Attack, 0);
    FAX_CHECK(bindings.assign(Action::Jump, 0, attack));
    FAX_CHECK(bindings.key(Action::Jump, 0) == attack && bindings.key(Action::Attack, 0) == jump);
    FAX_CHECK(bindings.assign(Action::Jump, 1, 70));
    FAX_CHECK(bindings.key(Action::Jump, 1) == 70);
}

FAX_TEST(no_action_is_left_without_a_key_and_fixed_keys_stay) {
    KeyBindings bindings = sample();
    const std::string before = bindings.to_text();
    // Attack's only key, put in Jump's empty slot, would leave Attack with none.
    FAX_CHECK(!bindings.assign(Action::Jump, 1, bindings.key(Action::Attack, 0)));
    FAX_CHECK(!bindings.assign(Action::Jump, 0, 90));  // the debug key
    FAX_CHECK(!bindings.assign(Action::Debug, 0, 70));
    FAX_CHECK(!bindings.assign(Action::Jump, 0, 0));
    FAX_CHECK(bindings.to_text() == before);
}

FAX_TEST(key_bindings_survive_being_saved_and_bad_files_are_refused) {
    KeyBindings changed = sample();
    FAX_CHECK(changed.assign(Action::Magic, 0, 71));
    KeyBindings loaded = sample();
    FAX_CHECK(loaded.from_text(changed.to_text()));
    FAX_CHECK(loaded.to_text() == changed.to_text());
    for (const char* bad : {"jump x 0", "fly 1 0", "jump 0 0", "jump 11 0\nattack 11 0", "jump 9999 0", "jump 90 0"}) {
        FAX_CHECK(!loaded.from_text(bad));
        FAX_CHECK(loaded.to_text() == changed.to_text());
    }
}
