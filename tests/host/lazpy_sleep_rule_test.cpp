// Row H5 of phase 25: no order of messages leaves a program asleep with the lid open. The rule under test is
// citra_libretro/lazpy/sleep_rule.h of the patched core source (patch 0040), so the build names that folder:
//
//   c++ -std=c++20 -Wall -Wextra -Werror -I<source>/src/citra_libretro/lazpy tests/host/lazpy_sleep_rule_test.cpp
//
// A small slot stands for the program's message slot. No emulator, no core.

#include <cstdint>
#include <cstdio>
#include <initializer_list>

#include "sleep_rule.h"

namespace {

using LazPy::NextMessage;
using LazPy::SleepEvent;
using namespace LazPy::SleepMsg;

constexpr std::uint32_t Home = 1;  // HomeButtonSingle
constexpr std::uint32_t Click = 8; // PowerButtonClick
constexpr std::uint32_t Close = 11; // OrderToClose

int failures = 0;

void Check(const char* what, std::uint32_t got, std::uint32_t want) {
    if (got != want) {
        std::printf("FAIL %s: got %u, want %u\n", what, static_cast<unsigned>(got), static_cast<unsigned>(want));
        ++failures;
    }
}

// One line per row of the table; the last arguments of each are the cases the row leaves alone.
void Table() {
    constexpr bool Open = true;
    constexpr bool Shut = false;
    const auto next = [](bool lid, std::uint32_t unread, SleepEvent event, std::uint32_t read = None) {
        std::uint32_t held = None;
        return NextMessage(lid, unread, event, read, held);
    };

    Check("lid closes", next(Shut, None, SleepEvent::Closed), Query);
    Check("sleep allowed again, lid closed", next(Shut, None, SleepEvent::Allow), Query);
    Check("lid closes on an unread message", next(Shut, Awake, SleepEvent::Closed), None);
    Check("sleep allowed, lid open", next(Open, None, SleepEvent::Allow), None);

    Check("lid opens", next(Open, None, SleepEvent::Opened), Awake);
    Check("lid opens, query unread", next(Open, Query, SleepEvent::Opened), Awake);
    Check("lid opens, accepted unread", next(Open, Accepted, SleepEvent::Opened), Awake);
    Check("lid opens, order to close unread", next(Open, Close, SleepEvent::Opened), None);

    Check("accept", next(Shut, None, SleepEvent::Accept), Accepted);
    Check("accept, query unread", next(Shut, Query, SleepEvent::Accept), Accepted);
    Check("accept, order to close unread", next(Shut, Close, SleepEvent::Accept), None);
    Check("accept with the lid open", next(Open, None, SleepEvent::Accept), None);

    Check("sleep completes, lid open", next(Open, None, SleepEvent::Complete), Awake);
    Check("sleep completes over an unread message", next(Open, Accepted, SleepEvent::Complete), Awake);
    Check("sleep completes, lid closed", next(Shut, None, SleepEvent::Complete), None);
    for (const std::uint32_t power : {Click, Close}) { // the wake-up goes first, then the power message again
        std::uint32_t held = None;
        Check("sleep completes over a power message", NextMessage(Open, power, SleepEvent::Complete, None, held),
              Awake);
        Check("wake-up read, the power message again", NextMessage(Open, None, SleepEvent::Read, Awake, held), power);
        Check("and only once", NextMessage(Open, None, SleepEvent::Read, Awake, held), None);
    }

    Check("HOME read with the lid closed", next(Shut, None, SleepEvent::Read, Home), Query);
    Check("wake-up read with the lid closed", next(Shut, None, SleepEvent::Read, Awake), Query);
    Check("query read", next(Shut, None, SleepEvent::Read, Query), None);
    Check("accepted read", next(Shut, None, SleepEvent::Read, Accepted), None);
    Check("nothing read", next(Shut, None, SleepEvent::Read, None), None);
    Check("read, a new message waits already", next(Shut, Close, SleepEvent::Read, Click), None);
    Check("HOME read with the lid open", next(Open, None, SleepEvent::Read, Home), None);
}

// The program's message slot and the lid, driven the way the core drives the rule.
struct Sim {
    bool lid_open = true;
    std::uint32_t unread = None;
    std::uint32_t last = None; // the last message that the rule put into the slot
    std::uint32_t held = None;

    void Event(SleepEvent event, std::uint32_t read = None) {
        const std::uint32_t message = NextMessage(lid_open, unread, event, read, held);
        if (message != None) {
            unread = message;
            last = message;
        }
    }
    void Lid(bool open) {
        lid_open = open;
        Event(open ? SleepEvent::Opened : SleepEvent::Closed);
    }
    void Read() {
        const std::uint32_t read = unread;
        unread = None;
        if (read != None) {
            Event(SleepEvent::Read, read);
        }
    }
    // HOME and POWER as the core lets them through: not over an unread message.
    bool Press(std::uint32_t button) {
        if (!lid_open || unread != None) {
            return false;
        }
        unread = button;
        return true;
    }
};

void OpenedBetweenQueryAndReply() {
    Sim sim;
    sim.Lid(false);
    Check("order 1: query after the close", sim.unread, Query);
    sim.Read();
    sim.Lid(true);
    sim.Read();                    // the wake-up is read before the reply to the query leaves the program
    sim.Event(SleepEvent::Accept); // the late reply
    Check("order 1: last message", sim.last, Awake);
    Check("order 1: nothing waits", sim.unread, None);
}

void TwoAcceptsInOneClosing() {
    Sim sim;
    sim.Lid(false);
    sim.Read();
    sim.Event(SleepEvent::Accept);
    sim.Event(SleepEvent::Accept); // before the program has read the first answer
    Check("order 2: one accepted waits", sim.unread, Accepted);
    sim.Read();
    sim.Event(SleepEvent::Complete);
    sim.Event(SleepEvent::Accept); // and once more, asleep already
    sim.Lid(true);
    Check("order 2: last message", sim.last, Awake);
    Check("order 2: waiting for the program", sim.unread, Awake);
}

void ButtonRightAfterTheLidOpens() {
    for (const std::uint32_t button : {Home, Click}) {
        Sim sim;
        sim.Lid(false);
        sim.Read();
        sim.Event(SleepEvent::Accept);
        sim.Read();
        sim.Event(SleepEvent::Complete);
        sim.Lid(true);
        Check("order 3: the press waits for the wake-up", sim.Press(button), false);
        sim.Read();
        Check("order 3: the press goes through", sim.Press(button), true);
        sim.Read();
        Check("order 3: last message", sim.last, Awake);
        Check("order 3: nothing waits", sim.unread, None);
    }
}

} // namespace

int main() {
    Table();
    OpenedBetweenQueryAndReply();
    TwoAcceptsInOneClosing();
    ButtonRightAfterTheLidOpens();
    if (failures != 0) {
        std::printf("lazpy sleep rule: %d checks failed\n", failures);
        return 1;
    }
    std::printf("lazpy sleep rule: all checks passed\n");
    return 0;
}
