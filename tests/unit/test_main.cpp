#include <cstdio>

#include "test_framework.h"

namespace fax::test {

namespace {
int g_failures = 0;
}

std::vector<TestCase>& registry() {
    static std::vector<TestCase> tests;
    return tests;
}

void report_failure(const char* file, int line, const char* expression) {
    ++g_failures;
    std::printf("    %s:%d: check failed: %s\n", file, line, expression);
}

int failure_count() {
    return g_failures;
}

}  // namespace fax::test

int main() {
    using fax::test::registry;

    int failed_tests = 0;
    for (const auto& test : registry()) {
        const int failures_before = fax::test::failure_count();
        test.function();
        const bool passed = fax::test::failure_count() == failures_before;
        std::printf("%s %s\n", passed ? "[PASS]" : "[FAIL]", test.name);
        if (!passed) ++failed_tests;
    }

    std::printf("\n%zu tests, %d failed\n", registry().size(), failed_tests);
    return failed_tests == 0 ? 0 : 1;
}
