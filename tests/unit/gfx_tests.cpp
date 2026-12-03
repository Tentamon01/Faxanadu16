#include "gfx/draw.h"
#include "gfx/image.h"
#include "gfx/integer_scale.h"
#include "test_framework.h"

using namespace fax;

FAX_TEST(integer_viewport_picks_largest_whole_scale) {
    // 384x216 into 1920x1080 is exactly 5x: no bars.
    const Viewport full_hd = compute_integer_viewport(1920, 1080, 384, 216);
    FAX_CHECK(full_hd.scale == 5);
    FAX_CHECK(full_hd.w == 1920 && full_hd.h == 1080);
    FAX_CHECK(full_hd.x == 0 && full_hd.y == 0);
}

FAX_TEST(integer_viewport_centres_with_letterbox) {
    // 1280x720 fits 3x (1152x648), leaving 64 px left/right and 36 px top/bottom.
    const Viewport vp = compute_integer_viewport(1280, 720, 384, 216);
    FAX_CHECK(vp.scale == 3);
    FAX_CHECK(vp.w == 1152 && vp.h == 648);
    FAX_CHECK(vp.x == 64 && vp.y == 36);
}

FAX_TEST(integer_viewport_never_scales_fractionally) {
    // 1000x1000 would give 2.6x: must choose 2x.
    const Viewport vp = compute_integer_viewport(1000, 1000, 384, 216);
    FAX_CHECK(vp.scale == 2);
    FAX_CHECK(vp.w == 768 && vp.h == 432);
}

FAX_TEST(integer_viewport_small_window_falls_back_to_one) {
    const Viewport vp = compute_integer_viewport(200, 100, 384, 216);
    FAX_CHECK(vp.scale == 1);
    FAX_CHECK(vp.w == 384 && vp.h == 216);
}

FAX_TEST(integer_viewport_rejects_invalid_sizes) {
    FAX_CHECK(compute_integer_viewport(0, 720, 384, 216).w == 0);
    FAX_CHECK(compute_integer_viewport(1280, 720, 0, 216).w == 0);
}

FAX_TEST(image_set_and_get_round_trip) {
    Image image(4, 3);
    image.set(2, 1, Color{10, 20, 30, 40});
    FAX_CHECK((image.get(2, 1) == Color{10, 20, 30, 40}));
    FAX_CHECK((image.get(0, 0) == Color{0, 0, 0, 0}));
}

FAX_TEST(image_out_of_bounds_access_is_safe) {
    Image image(4, 3);
    image.set(-1, 0, Color{255, 255, 255, 255});
    image.set(4, 0, Color{255, 255, 255, 255});
    image.set(0, 3, Color{255, 255, 255, 255});
    FAX_CHECK((image.get(-1, 0) == Color{0, 0, 0, 0}));
    FAX_CHECK((image.get(4, 2) == Color{0, 0, 0, 0}));
    FAX_CHECK(image.byte_size() == 4u * 3u * 4u);
}

FAX_TEST(fill_rect_is_clipped_to_the_image) {
    Image image(8, 8);
    draw::fill_rect(image, math::Rect{6, 6, 10, 10}, Color{1, 2, 3, 255});
    FAX_CHECK((image.get(7, 7) == Color{1, 2, 3, 255}));
    FAX_CHECK((image.get(5, 5) == Color{0, 0, 0, 0}));
}

FAX_TEST(checkerboard_alternates_cells) {
    Image image(8, 8);
    draw::checkerboard(image, 4, Color{255, 0, 0, 255}, Color{0, 0, 255, 255});
    FAX_CHECK((image.get(0, 0) == Color{255, 0, 0, 255}));
    FAX_CHECK((image.get(4, 0) == Color{0, 0, 255, 255}));
    FAX_CHECK((image.get(0, 4) == Color{0, 0, 255, 255}));
    FAX_CHECK((image.get(4, 4) == Color{255, 0, 0, 255}));
}

FAX_TEST(blit_clips_at_destination_edges) {
    Image target(4, 4);
    Image source(2, 2);
    source.fill(Color{9, 9, 9, 255});
    draw::blit(target, source, 3, 3);  // only the top-left pixel lands on the target
    FAX_CHECK((target.get(3, 3) == Color{9, 9, 9, 255}));
    FAX_CHECK((target.get(2, 2) == Color{0, 0, 0, 0}));
}

FAX_TEST(outline_marks_only_the_border) {
    Image image(5, 5);
    draw::outline(image, Color{255, 255, 255, 255});
    FAX_CHECK((image.get(0, 2) == Color{255, 255, 255, 255}));
    FAX_CHECK((image.get(4, 4) == Color{255, 255, 255, 255}));
    FAX_CHECK((image.get(2, 2) == Color{0, 0, 0, 0}));
}
