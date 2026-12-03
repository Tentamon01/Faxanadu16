#include "math/fixed.h"
#include "math/rect.h"
#include "math/rng.h"
#include "test_framework.h"

using namespace fax::math;

FAX_TEST(fixed_point_round_trips_whole_pixels) {
    FAX_CHECK(pixels_to_coord(0) == 0);
    FAX_CHECK(pixels_to_coord(5) == 80);
    FAX_CHECK(coord_to_pixels(pixels_to_coord(123)) == 123);
    FAX_CHECK(coord_to_pixels(pixels_to_coord(-7)) == -7);
}

FAX_TEST(fixed_point_floors_fractions_toward_negative_infinity) {
    FAX_CHECK(coord_to_pixels(15) == 0);    // 15/16 px -> 0
    FAX_CHECK(coord_to_pixels(16) == 1);
    FAX_CHECK(coord_to_pixels(-1) == -1);   // -1/16 px -> -1 (floor, not truncate)
    FAX_CHECK(coord_to_pixels(-16) == -1);
    FAX_CHECK(coord_to_pixels(-17) == -2);
}

FAX_TEST(rect_contains_uses_exclusive_far_edges) {
    const Rect r{10, 20, 4, 3};
    FAX_CHECK(r.contains(10, 20));
    FAX_CHECK(r.contains(13, 22));
    FAX_CHECK(!r.contains(14, 22));  // right edge is exclusive
    FAX_CHECK(!r.contains(13, 23));  // bottom edge is exclusive
    FAX_CHECK(!r.contains(9, 20));
}

FAX_TEST(rect_intersection_clips_and_detects_no_overlap) {
    const Rect a{0, 0, 10, 10};
    const Rect b{5, 5, 10, 10};
    const Rect overlap = a.intersection(b);
    FAX_CHECK(overlap.x == 5 && overlap.y == 5 && overlap.w == 5 && overlap.h == 5);

    const Rect apart{20, 20, 5, 5};
    FAX_CHECK(!a.intersects(apart));
    FAX_CHECK(a.intersection(apart).empty());
    // Touching edges do not overlap.
    FAX_CHECK(!a.intersects(Rect{10, 0, 5, 5}));
}

FAX_TEST(rng_is_deterministic_for_a_seed) {
    Rng first(12345);
    Rng second(12345);
    for (int i = 0; i < 100; ++i) {
        FAX_CHECK(first.next() == second.next());
    }
}

FAX_TEST(rng_range_stays_inside_bounds) {
    Rng rng(99);
    bool saw_min = false;
    bool saw_max = false;
    for (int i = 0; i < 2000; ++i) {
        const int value = rng.range(3, 7);
        FAX_CHECK(value >= 3 && value <= 7);
        saw_min = saw_min || value == 3;
        saw_max = saw_max || value == 7;
    }
    FAX_CHECK(saw_min && saw_max);
}
