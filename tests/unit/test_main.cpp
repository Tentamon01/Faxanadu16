#ifdef _MSC_VER
#include <crtdbg.h>
#include <stdlib.h>
#endif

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

    std::setvbuf(stdout, nullptr, _IONBF, 0);  // a crash must not lose the lines before it
#ifdef _MSC_VER
    // Report crashes in the console. A dialog box would stop an unattended run and appear on the desktop.
    _set_error_mode(_OUT_TO_STDERR);
    _set_abort_behavior(0, _WRITE_ABORT_MSG | _CALL_REPORTFAULT);
    _CrtSetReportMode(_CRT_ASSERT, _CRTDBG_MODE_FILE);
    _CrtSetReportFile(_CRT_ASSERT, _CRTDBG_FILE_STDERR);
    _CrtSetReportMode(_CRT_ERROR, _CRTDBG_MODE_FILE);
    _CrtSetReportFile(_CRT_ERROR, _CRTDBG_FILE_STDERR);
#endif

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
