#pragma once

// Minimal test framework: no third-party dependency (see docs/TECHNICAL_DECISIONS.md, D14).
// Tests register themselves with FAX_TEST. FAX_CHECK records a failure and continues;
// FAX_REQUIRE records a failure and stops the test.

#include <vector>

namespace fax::test {

struct TestCase {
    const char* name;
    void (*function)();
};

std::vector<TestCase>& registry();

struct Registrar {
    Registrar(const char* name, void (*function)()) { registry().push_back(TestCase{name, function}); }
};

void report_failure(const char* file, int line, const char* expression);
int failure_count();

}  // namespace fax::test

#define FAX_TEST(test_name)                                                                 \
    static void test_name();                                                                \
    static const ::fax::test::Registrar test_name##_registrar(#test_name, &test_name);      \
    static void test_name()

#define FAX_CHECK(expression)                                                               \
    do {                                                                                    \
        if (!(expression)) ::fax::test::report_failure(__FILE__, __LINE__, #expression);    \
    } while (0)

// FAX_REQUIRE records a failure and ends the test (for setup steps that later checks need).
#define FAX_REQUIRE(expression)                                                             \
    do {                                                                                    \
        if (!(expression)) {                                                                \
            ::fax::test::report_failure(__FILE__, __LINE__, #expression);                   \
            return;                                                                         \
        }                                                                                   \
    } while (0)
