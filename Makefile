# libazahar-py host. On macOS (HOST_OS Darwin): build/libazhost.dylib (the azh_* API) and build/azhost (the thin CLI over
# it). On Linux (HOST_OS Linux): build/libazhost.so and build/azhost, with gcc (the middle part of this file). On
# Windows, in an MSYS2 MINGW64 shell: build/libazhost.dll and build/azhost.exe (the last part).
# HOST_OS comes from uname; `make HOST_OS=Darwin ...` forces the macOS half.
HOST_OS ?= $(shell uname -s)

ifeq ($(HOST_OS),Darwin)

CC = clang
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Werror -Wshadow -Wstrict-prototypes -Wmissing-prototypes \
         -isystem vendor -isystem vendor/include -Ihost
LIB_SRC = $(filter-out host/azhost_main.c,$(wildcard host/*.c))
LIB_OBJ = $(patsubst host/%.c,build/obj/%.o,$(LIB_SRC))
HEADERS = $(wildcard host/*.h) Makefile

all: build/libazhost.dylib build/azhost

build/obj/%.o: host/%.c $(HEADERS)
	@mkdir -p build/obj
	$(CC) $(CFLAGS) -c -o $@ $<

build/libazhost.dylib: $(LIB_OBJ) host/libazhost.exports
	$(CC) -dynamiclib -install_name @rpath/libazhost.dylib -Wl,-exported_symbols_list,host/libazhost.exports \
	    -o $@ $(LIB_OBJ) -lz -lpthread

# azhost links sdcopy.o, profile.o, input.o and msg.o directly: azh__copy_tree, azh__profile_*, azh__script_line and
# azh__print_escaped are internal, not exported symbols of the library
build/azhost: build/obj/azhost_main.o build/obj/sdcopy.o build/obj/profile.o build/obj/input.o build/obj/msg.o build/libazhost.dylib
	$(CC) -o $@ build/obj/azhost_main.o build/obj/sdcopy.o build/obj/profile.o build/obj/input.o build/obj/msg.o -lm -Lbuild -lazhost -Wl,-rpath,@loader_path

# ABI 9 (laz-1114): the mic gate's driver over the library, run by tests/python/test_p12_mic_host.py
build/mic-gate: tests/mic_gate.c build/libazhost.dylib build/obj/profile.o $(HEADERS)
	$(CC) $(CFLAGS) -o $@ tests/mic_gate.c build/obj/profile.o -Lbuild -lazhost -Wl,-rpath,@loader_path

# static analysis: one pass per host source, no .plist output
check:
	tools/check-obinary.sh
	@for f in host/*.c; do \
	    echo "analyze $$f"; \
	    clang --analyze -Xclang -analyzer-werror -Xanalyzer -analyzer-output=text $(CFLAGS) -o /dev/null $$f || exit 1; \
	done

test-version: build/test-version
	build/test-version

build/test-version: tests/test_version.c host/version.c $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ tests/test_version.c host/version.c

# step B's test app lives in testapp/ with its own Makefile
testapp:
	$(MAKE) -C testapp

testapp-tone:
	$(MAKE) -C testapp-tone

testapp-probe:
	$(MAKE) -C testapp-probe

testapp-camnfc:
	$(MAKE) -C testapp-camnfc

testapp-uds:
	$(MAKE) -C testapp-uds

testapp-sdopen:
	$(MAKE) -C testapp-sdopen

testapp-connect:
	$(MAKE) -C testapp-connect

testapp-files:
	$(MAKE) -C testapp-files

# step C's pure-C unit tests: no core, no Vulkan. -ffp-contract=off keeps the float32 touch model exact.
TEST_SRC = host/plat/sha256.c host/input.c host/match.c host/msg.c host/rawcopy.c host/crop.c host/picdiff.c host/memtype.c host/png.c host/sdcopy.c host/statemeta.c host/rawstate.c host/watch.c host/guestev.c host/controlsev.c host/netframe.c host/profile.c host/mic.c \
           $(wildcard tests/host/*.c)

test-host: build/test-host build/test-savedrain build/test-guestbind build/test-netbind build/test-netrun build/test-controls build/test-crash build/test-logcap build/test-appstop
	build/test-host
	build/test-savedrain
	build/test-guestbind
	build/test-netbind
	build/test-netrun
	build/test-crash
	build/test-logcap
	build/test-appstop
	build/test-controls build/ctlcore-all.dylib build/ctlcore-some.dylib build/ctlcore-none.dylib

# host/state.c against a fake core (the drain count of a raw save and load); stubs stand in for the rest of the host
build/test-savedrain: host/state.c host/statemeta.c host/rawstate.c tests/hostfake/test_savedrain.c tests/hostfake/fake_compat.h $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ host/state.c host/statemeta.c host/rawstate.c tests/hostfake/test_savedrain.c -lz -lm

# host/guestdev.c against fake cores that export none, three of five and all five camera / NFC calls (ABI 11)
build/fakecore-%.dylib: tests/hostfake/fakecore_guest.c Makefile
	@mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror -Wno-missing-prototypes -dynamiclib -DFAKE_$(shell echo $* | tr a-z A-Z) -o $@ tests/hostfake/fakecore_guest.c

build/test-guestbind: host/guestdev.c host/guestev.c tests/hostfake/test_guestbind.c build/fakecore-all.dylib build/fakecore-three.dylib build/fakecore-none.dylib tests/hostfake/fake_compat.h $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ host/guestdev.c host/guestev.c tests/hostfake/test_guestbind.c

# host/net.c against fake cores that export none, three of four and all four local-wireless calls (ABI 11)
build/netcore-%.dylib: tests/hostfake/fakecore_net.c Makefile
	@mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror -Wno-missing-prototypes -dynamiclib -DFAKE_$(shell echo $* | tr a-z A-Z) -o $@ tests/hostfake/fakecore_net.c

build/test-netbind: host/net.c host/netframe.c host/state.c host/statemeta.c host/rawstate.c tests/hostfake/test_netbind.c build/netcore-all.dylib build/netcore-three.dylib build/netcore-none.dylib tests/hostfake/fake_compat.h $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ host/net.c host/netframe.c host/state.c host/statemeta.c host/rawstate.c tests/hostfake/test_netbind.c -lz -lm

# the whole library, no stubs, against the same all-four fake core: azh_run itself, with packets and events
build/test-netrun: $(LIB_SRC) tests/hostfake/test_netrun.c build/netcore-all.dylib tests/hostfake/fake_compat.h $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $(LIB_SRC) tests/hostfake/test_netrun.c -lz -lpthread

# the whole library again, against a fake lazpy_app_events: how azh_run stops at an app's end or crash (ABI 15)
build/test-appstop: $(LIB_SRC) tests/hostfake/test_appstop.c tests/hostfake/fake_compat.h $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $(LIB_SRC) tests/hostfake/test_appstop.c -lz -lpthread

# host/controls.c against fake cores with all the ABI 12 exports, all but one, and none
build/ctlcore-%.dylib: tests/hostfake/fakecore_controls.c Makefile
	@mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror -Wno-missing-prototypes -dynamiclib -DFAKE_$(shell echo $* | tr a-z A-Z) -o $@ tests/hostfake/fakecore_controls.c

build/test-controls: host/controls.c host/controlsev.c tests/hostfake/test_controls.c build/ctlcore-all.dylib build/ctlcore-some.dylib build/ctlcore-none.dylib tests/hostfake/fake_compat.h $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ host/controls.c host/controlsev.c tests/hostfake/test_controls.c

# the handler chain of host/crash.c against a stand-in for faulthandler; it crashes only in its own guarded children
build/test-crash: host/crash.c tests/hostfake/test_crash.c $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ host/crash.c tests/hostfake/test_crash.c

# the caps of host/log.c on the core's lines
build/test-logcap: host/log.c tests/hostfake/test_logcap.c $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ host/log.c tests/hostfake/test_logcap.c -lpthread

build/test-host: $(TEST_SRC) $(HEADERS) $(wildcard tests/host/*.h)
	@mkdir -p build
	$(CC) $(CFLAGS) -ffp-contract=off -Itests/host -o $@ $(TEST_SRC) -lz -lm

clean:
	rm -rf build/libazhost.dylib build/azhost build/test-version build/test-host build/test-savedrain build/test-guestbind build/test-netbind build/test-netrun build/test-controls build/test-crash build/test-logcap build/test-appstop build/ctlcore-all.dylib build/ctlcore-some.dylib build/ctlcore-none.dylib build/netcore-all.dylib build/netcore-three.dylib build/netcore-none.dylib build/fakecore-all.dylib build/fakecore-three.dylib build/fakecore-none.dylib build/obj

.PHONY: all check test-version test-host testapp testapp-tone testapp-probe testapp-camnfc testapp-uds testapp-sdopen testapp-connect testapp-files clean win64 test-version-win test-host-win check-obinary

else ifeq ($(HOST_OS),Linux)

# Linux (gcc, glibc): build/libazhost.so (the azh_* API, only the names of host/libazhost.exports visible, through a
# version script made from that list) and build/azhost (the thin CLI over it, found beside it by $ORIGIN). Its SHA-256
# is host/plat/sha256.c. Same targets as macOS: all, check, test-version, test-host, build/mic-gate, testapp*, clean.
# `make check` is check-obinary plus a gcc -fsyntax-only pass per host source (no static analyser). A new host/*.c file
# is picked up by the wildcard. Written without a Linux machine at hand: the CI container is its first real build.
CC = gcc
CFLAGS = -std=gnu11 -D_GNU_SOURCE -fPIC -O2 -g -Wall -Wextra -Werror -Wshadow -Wstrict-prototypes -Wmissing-prototypes \
         -isystem vendor -isystem vendor/include -Ihost
LIBS = -lz -lpthread -lm -ldl
LIB_SRC = $(filter-out host/azhost_main.c,$(wildcard host/*.c)) host/plat/sha256.c
LIB_OBJ = $(patsubst host/%.c,build/obj/%.o,$(LIB_SRC))
HEADERS = $(wildcard host/*.h) $(wildcard host/plat/*.h) Makefile

all: build/libazhost.so build/azhost

build/obj/%.o: host/%.c $(HEADERS)
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -c -o $@ $<

# the exports list holds the Mach-O names (leading underscore); the version script wants them bare
build/libazhost.map: host/libazhost.exports
	@mkdir -p build
	(echo '{ global:'; sed -e 's/^_//' -e 's/$$/;/' host/libazhost.exports; echo 'local: *; };') > $@

build/libazhost.so: $(LIB_OBJ) build/libazhost.map
	$(CC) -shared -Wl,--version-script=build/libazhost.map -o $@ $(LIB_OBJ) $(LIBS)

# azhost links sdcopy.o, profile.o, input.o and msg.o directly (internal symbols, not exported by the library)
build/azhost: build/obj/azhost_main.o build/obj/sdcopy.o build/obj/profile.o build/obj/input.o build/obj/msg.o build/libazhost.so
	$(CC) -o $@ build/obj/azhost_main.o build/obj/sdcopy.o build/obj/profile.o build/obj/input.o build/obj/msg.o \
	    -Lbuild -lazhost -lm -Wl,-rpath,'$$ORIGIN'

# the mic gate's driver over the library, run by tests/python/test_p12_mic_host.py
build/mic-gate: tests/mic_gate.c build/libazhost.so build/obj/profile.o $(HEADERS)
	$(CC) $(CFLAGS) -o $@ tests/mic_gate.c build/obj/profile.o -Lbuild -lazhost -lm -Wl,-rpath,'$$ORIGIN'

# a syntax and warning pass per host source (gcc has no analyser pass as clang does)
check:
	tools/check-obinary.sh
	@for f in host/*.c host/plat/sha256.c; do \
	    echo "syntax $$f"; \
	    $(CC) $(CFLAGS) -fsyntax-only $$f || exit 1; \
	done

test-version: build/test-version
	build/test-version

build/test-version: tests/test_version.c host/version.c $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ tests/test_version.c host/version.c

testapp:
	$(MAKE) -C testapp

testapp-tone:
	$(MAKE) -C testapp-tone

testapp-probe:
	$(MAKE) -C testapp-probe

testapp-camnfc:
	$(MAKE) -C testapp-camnfc

testapp-uds:
	$(MAKE) -C testapp-uds

testapp-sdopen:
	$(MAKE) -C testapp-sdopen

testapp-connect:
	$(MAKE) -C testapp-connect

testapp-files:
	$(MAKE) -C testapp-files

TEST_SRC = host/plat/sha256.c host/input.c host/match.c host/msg.c host/rawcopy.c host/crop.c host/picdiff.c host/memtype.c host/png.c host/sdcopy.c host/statemeta.c host/rawstate.c host/watch.c host/guestev.c host/controlsev.c host/netframe.c host/profile.c host/mic.c \
           $(wildcard tests/host/*.c)

test-host: build/test-host build/test-savedrain build/test-guestbind build/test-netbind build/test-netrun build/test-controls build/test-crash build/test-logcap build/test-appstop
	build/test-host
	build/test-savedrain
	build/test-guestbind
	build/test-netbind
	build/test-netrun
	build/test-crash
	build/test-logcap
	build/test-appstop
	build/test-controls build/ctlcore-all.so build/ctlcore-some.so build/ctlcore-none.so

# host/state.c against a fake core; its SHA-256 is ours
build/test-savedrain: host/state.c host/statemeta.c host/rawstate.c host/plat/sha256.c tests/hostfake/test_savedrain.c tests/hostfake/fake_compat.h $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ host/state.c host/statemeta.c host/rawstate.c host/plat/sha256.c tests/hostfake/test_savedrain.c -lz -lm

# the three fake-core tests of ABI 11, as in the macOS half (not yet run on a Linux machine)
build/fakecore-%.so: tests/hostfake/fakecore_guest.c Makefile
	@mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror -Wno-missing-prototypes -shared -fPIC -DFAKE_$(shell echo $* | tr a-z A-Z) -o $@ tests/hostfake/fakecore_guest.c

build/test-guestbind: host/guestdev.c host/guestev.c tests/hostfake/test_guestbind.c tests/hostfake/fake_compat.h build/fakecore-all.so build/fakecore-three.so build/fakecore-none.so $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -DFAKE_EXT='".so"' -o $@ host/guestdev.c host/guestev.c tests/hostfake/test_guestbind.c -ldl

build/netcore-%.so: tests/hostfake/fakecore_net.c Makefile
	@mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror -Wno-missing-prototypes -shared -fPIC -DFAKE_$(shell echo $* | tr a-z A-Z) -o $@ tests/hostfake/fakecore_net.c

build/test-netbind: host/net.c host/netframe.c host/state.c host/statemeta.c host/rawstate.c host/plat/sha256.c tests/hostfake/test_netbind.c tests/hostfake/fake_compat.h build/netcore-all.so build/netcore-three.so build/netcore-none.so $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -DFAKE_EXT='".so"' -o $@ host/net.c host/netframe.c host/state.c host/statemeta.c host/rawstate.c host/plat/sha256.c tests/hostfake/test_netbind.c -lz -lm -ldl

# -rdynamic: the test's own lazpy_* functions are found with dlopen(NULL)
build/test-netrun: $(LIB_SRC) tests/hostfake/test_netrun.c tests/hostfake/fake_compat.h build/netcore-all.so $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -DFAKE_EXT='".so"' -rdynamic -o $@ $(LIB_SRC) tests/hostfake/test_netrun.c $(LIBS)

# the whole library again, against a fake lazpy_app_events: how azh_run stops at an app's end or crash (ABI 15); -rdynamic as above
build/test-appstop: $(LIB_SRC) tests/hostfake/test_appstop.c tests/hostfake/fake_compat.h $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -rdynamic -o $@ $(LIB_SRC) tests/hostfake/test_appstop.c $(LIBS)

# host/controls.c against fake cores with all the ABI 12 exports, all but one, and none
build/ctlcore-%.so: tests/hostfake/fakecore_controls.c Makefile
	@mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror -Wno-missing-prototypes -shared -fPIC -DFAKE_$(shell echo $* | tr a-z A-Z) -o $@ tests/hostfake/fakecore_controls.c

build/test-controls: host/controls.c host/controlsev.c tests/hostfake/test_controls.c build/ctlcore-all.so build/ctlcore-some.so build/ctlcore-none.so tests/hostfake/fake_compat.h $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ host/controls.c host/controlsev.c tests/hostfake/test_controls.c -ldl

# the handler chain of host/crash.c against a stand-in for faulthandler; it crashes only in its own guarded children
build/test-crash: host/crash.c tests/hostfake/test_crash.c $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -rdynamic -o $@ host/crash.c tests/hostfake/test_crash.c

# the caps of host/log.c on the core's lines
build/test-logcap: host/log.c tests/hostfake/test_logcap.c $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ host/log.c tests/hostfake/test_logcap.c -lpthread

build/test-host: $(TEST_SRC) $(HEADERS) $(wildcard tests/host/*.h)
	@mkdir -p build
	$(CC) $(CFLAGS) -ffp-contract=off -Itests/host -o $@ $(TEST_SRC) -lz -lm

clean:
	rm -rf build/libazhost.so build/libazhost.map build/azhost build/mic-gate build/test-version build/test-host build/test-savedrain build/test-guestbind build/test-netbind build/test-netrun build/test-controls build/test-crash build/test-logcap build/test-appstop build/ctlcore-all.so build/ctlcore-some.so build/ctlcore-none.so build/netcore-all.so build/netcore-three.so build/netcore-none.so build/fakecore-all.so build/fakecore-three.so build/fakecore-none.so build/obj

.PHONY: all check test-version test-host testapp testapp-tone testapp-probe testapp-camnfc testapp-uds testapp-sdopen testapp-connect testapp-files clean

else

# Windows host (mingw-w64): build/libazhost.dll, build/azhost.exe, the two test programs build/test-host.exe and
# build/test-version.exe, and the four fake-core tests that test-host also runs. Objects are not kept; the export .def and the import library go to build/win64/.
#   make                   libazhost.dll and azhost.exe
#   make win64             those two plus test-host.exe and test-version.exe
#   make check             check-obinary, then the clang analysis of every host source (needs mingw-w64-x86_64-clang)
#   make test-host test-version   build and run the test programs
# Build in the MINGW64 shell of MSYS2 (gcc, make, zlib from the mingw-w64-x86_64 packages). The other MSYS2 shells link
# other runtimes and are refused. A cross build (WSL, Linux) sets WIN_CC and ZLIB_PREFIX on the command line.
ifneq ($(MSYSTEM),)
ifneq ($(MSYSTEM),MINGW64)
$(error this Makefile builds in the MSYS2 MINGW64 shell, not $(MSYSTEM): start "MSYS2 MINGW64" from the Start menu)
endif
endif
WIN_CC ?= gcc
ZLIB_PREFIX ?= /mingw64
WIN_DIR = build/win64
HEADERS = $(wildcard host/*.h) Makefile
WIN_PLAT = host/plat/win_compat.c host/plat/win_sdcopy.c
WIN_LIB_SRC = $(filter-out host/azhost_main.c host/sdcopy.c,$(wildcard host/*.c)) $(WIN_PLAT)
WIN_CFLAGS = -std=gnu11 -D__USE_MINGW_ANSI_STDIO=1 -D_FILE_OFFSET_BITS=64 -O2 -g -Wall -Wextra -Werror -Wshadow -Wstrict-prototypes -Wmissing-prototypes \
             -isystem vendor -isystem vendor/include -isystem $(ZLIB_PREFIX)/include -Ihost -Ihost/plat
WIN_LDFLAGS = -static -static-libgcc -L$(ZLIB_PREFIX)/lib
WIN_HEADERS = $(HEADERS) $(wildcard host/plat/*.h)

all: build/libazhost.dll build/azhost.exe

win64: all build/test-host.exe build/test-version.exe

# the DLL exports what host/libazhost.exports lists (the leading underscore of the Mach-O list dropped into a .def)
$(WIN_DIR)/libazhost.def: host/libazhost.exports
	@mkdir -p $(WIN_DIR)
	(echo EXPORTS; sed 's/^_//' host/libazhost.exports) > $@

build/libazhost.dll: $(WIN_LIB_SRC) $(WIN_HEADERS) $(WIN_DIR)/libazhost.def
	$(WIN_CC) $(WIN_CFLAGS) -shared -o $@ $(WIN_LIB_SRC) $(WIN_DIR)/libazhost.def -Wl,--out-implib,$(WIN_DIR)/libazhost.a \
	    $(WIN_LDFLAGS) -lz -lpsapi -lbcrypt -lm

# azhost.exe links the DLL, and links win_sdcopy.o, profile.o, input.o and msg.o directly, as azhost does on the Mac
build/azhost.exe: host/azhost_main.c host/profile.c host/input.c host/msg.c $(WIN_PLAT) build/libazhost.dll $(WIN_HEADERS)
	$(WIN_CC) $(WIN_CFLAGS) -o $@ host/azhost_main.c host/profile.c host/input.c host/msg.c $(WIN_PLAT) \
	    $(WIN_LDFLAGS) -L$(WIN_DIR) -lazhost -lpsapi -lbcrypt -lm

build/test-version.exe: tests/test_version.c host/version.c $(WIN_HEADERS)
	@mkdir -p build
	$(WIN_CC) $(WIN_CFLAGS) -o $@ tests/test_version.c host/version.c $(WIN_LDFLAGS)

WIN_TEST_SRC = host/plat/sha256.c host/input.c host/match.c host/msg.c host/rawcopy.c host/crop.c host/picdiff.c host/memtype.c host/png.c host/statemeta.c host/rawstate.c host/watch.c host/guestev.c host/controlsev.c host/netframe.c \
               host/profile.c host/mic.c $(WIN_PLAT) $(wildcard tests/host/*.c)

build/test-host.exe: $(WIN_TEST_SRC) $(WIN_HEADERS) $(wildcard tests/host/*.h)
	@mkdir -p build
	$(WIN_CC) $(WIN_CFLAGS) -ffp-contract=off -Itests/host -o $@ $(WIN_TEST_SRC) $(WIN_LDFLAGS) -lz -lpsapi -lbcrypt -lm

# ABI 9 (laz-1114): the mic gate's driver over the DLL, run by tests/python/test_p12_mic_host.py (it finds the DLL beside it)
build/mic-gate.exe: tests/mic_gate.c host/profile.c $(WIN_PLAT) build/libazhost.dll $(WIN_HEADERS)
	$(WIN_CC) $(WIN_CFLAGS) -o $@ tests/mic_gate.c host/profile.c $(WIN_PLAT) \
	    $(WIN_LDFLAGS) -L$(WIN_DIR) -lazhost -lpsapi -lbcrypt -lm

test-version: build/test-version.exe
	build/test-version.exe

test-host: build/test-host.exe build/test-savedrain.exe build/test-guestbind.exe build/test-netbind.exe build/test-netrun.exe build/test-controls.exe
	build/test-host.exe
	build/test-savedrain.exe
	build/test-guestbind.exe
	build/test-netbind.exe
	build/test-netrun.exe
	build/test-controls.exe build/ctlcore-all.dll build/ctlcore-some.dll build/ctlcore-none.dll

# the fake-core tests, as in the macOS half. host/plat/win_compat.c is what host/ needs on Windows.
WIN_FAKE_CFLAGS = $(WIN_CFLAGS) -DFAKE_EXT='".dll"'
WIN_FAKE_LIBS = -lpsapi -lbcrypt -lm
FAKE_DEPS = tests/hostfake/fake_compat.h $(WIN_HEADERS)

build/test-savedrain.exe: host/state.c host/statemeta.c host/rawstate.c host/plat/win_compat.c tests/hostfake/test_savedrain.c $(FAKE_DEPS)
	@mkdir -p build
	$(WIN_CC) $(WIN_FAKE_CFLAGS) -o $@ host/state.c host/statemeta.c host/rawstate.c host/plat/win_compat.c tests/hostfake/test_savedrain.c \
	    $(WIN_LDFLAGS) -lz $(WIN_FAKE_LIBS)

# the fake cores' functions are all exported, as a .dylib's are
# the whole library again, against a fake lazpy_app_events: how azh_run stops at an app's end or crash (ABI 15)
build/test-appstop: $(LIB_SRC) tests/hostfake/test_appstop.c tests/hostfake/fake_compat.h $(HEADERS)
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $(LIB_SRC) tests/hostfake/test_appstop.c -lz -lpthread

# host/controls.c against fake cores with all the ABI 12 exports, all but one, and none
build/ctlcore-%.dll: tests/hostfake/fakecore_controls.c Makefile
	@mkdir -p build
	$(WIN_CC) -std=c11 -Wall -Wextra -Werror -Wno-missing-prototypes -shared -static-libgcc -Wl,--export-all-symbols -DFAKE_$(shell echo $* | tr a-z A-Z) -o $@ tests/hostfake/fakecore_controls.c

build/test-controls.exe: host/controls.c host/controlsev.c host/plat/win_compat.c tests/hostfake/test_controls.c build/ctlcore-all.dll build/ctlcore-some.dll build/ctlcore-none.dll tests/hostfake/fake_compat.h $(WIN_HEADERS)
	@mkdir -p build
	$(WIN_CC) $(WIN_FAKE_CFLAGS) -o $@ host/controls.c host/controlsev.c host/plat/win_compat.c tests/hostfake/test_controls.c $(WIN_LDFLAGS) $(WIN_FAKE_LIBS)

build/fakecore-%.dll: tests/hostfake/fakecore_guest.c Makefile
	@mkdir -p build
	$(WIN_CC) -std=c11 -Wall -Wextra -Werror -Wno-missing-prototypes -shared -static-libgcc -Wl,--export-all-symbols \
	    -DFAKE_$(shell echo $* | tr a-z A-Z) -o $@ tests/hostfake/fakecore_guest.c

build/test-guestbind.exe: host/guestdev.c host/guestev.c host/plat/win_compat.c tests/hostfake/test_guestbind.c build/fakecore-all.dll build/fakecore-three.dll build/fakecore-none.dll $(FAKE_DEPS)
	@mkdir -p build
	$(WIN_CC) $(WIN_FAKE_CFLAGS) -o $@ host/guestdev.c host/guestev.c host/plat/win_compat.c tests/hostfake/test_guestbind.c \
	    $(WIN_LDFLAGS) $(WIN_FAKE_LIBS)

build/netcore-%.dll: tests/hostfake/fakecore_net.c Makefile
	@mkdir -p build
	$(WIN_CC) -std=c11 -Wall -Wextra -Werror -Wno-missing-prototypes -shared -static-libgcc -Wl,--export-all-symbols \
	    -DFAKE_$(shell echo $* | tr a-z A-Z) -o $@ tests/hostfake/fakecore_net.c

build/test-netbind.exe: host/net.c host/netframe.c host/state.c host/statemeta.c host/rawstate.c host/plat/win_compat.c tests/hostfake/test_netbind.c build/netcore-all.dll build/netcore-three.dll build/netcore-none.dll $(FAKE_DEPS)
	@mkdir -p build
	$(WIN_CC) $(WIN_FAKE_CFLAGS) -o $@ host/net.c host/netframe.c host/state.c host/statemeta.c host/rawstate.c host/plat/win_compat.c tests/hostfake/test_netbind.c \
	    $(WIN_LDFLAGS) -lz $(WIN_FAKE_LIBS)

# the whole library, no stubs; the program exports its own lazpy_* functions, found with dlopen(NULL)
build/test-netrun.exe: $(WIN_LIB_SRC) tests/hostfake/test_netrun.c build/netcore-all.dll $(FAKE_DEPS)
	@mkdir -p build
	$(WIN_CC) $(WIN_FAKE_CFLAGS) -Wl,--export-all-symbols -o $@ $(WIN_LIB_SRC) tests/hostfake/test_netrun.c \
	    $(WIN_LDFLAGS) -lz $(WIN_FAKE_LIBS)

# static analysis of the Windows sources: one clang pass per file, no .plist output. analyze_assert.h makes the CRT's
# _assert noreturn for the analyzer, as on macOS.
check:
	tools/check-obinary.sh
	@command -v clang >/dev/null || { echo "check: clang not found (pacman -S mingw-w64-x86_64-clang)"; exit 1; }
	@rc=0; for f in host/azhost_main.c $(WIN_LIB_SRC); do \
	    echo "analyze $$f"; \
	    clang --analyze -Xclang -analyzer-werror -Xanalyzer -analyzer-output=text $(WIN_CFLAGS) \
	        -include host/plat/analyze_assert.h -o /dev/null $$f || { echo "check: FAIL $$f"; rc=1; }; \
	done; exit $$rc

testapp:
	$(MAKE) -C testapp

testapp-tone:
	$(MAKE) -C testapp-tone

testapp-probe:
	$(MAKE) -C testapp-probe

testapp-camnfc:
	$(MAKE) -C testapp-camnfc

testapp-uds:
	$(MAKE) -C testapp-uds

testapp-sdopen:
	$(MAKE) -C testapp-sdopen

testapp-connect:
	$(MAKE) -C testapp-connect

testapp-files:
	$(MAKE) -C testapp-files

clean:
	rm -rf build/libazhost.dll build/azhost.exe build/test-version.exe build/test-host.exe build/test-savedrain.exe build/test-guestbind.exe build/test-netbind.exe build/test-netrun.exe build/test-controls.exe build/ctlcore-all.dll build/ctlcore-some.dll build/ctlcore-none.dll build/netcore-all.dll build/netcore-three.dll build/netcore-none.dll build/fakecore-all.dll build/fakecore-three.dll build/fakecore-none.dll $(WIN_DIR)

.PHONY: all win64 check test-version test-host testapp testapp-tone testapp-probe testapp-camnfc testapp-uds testapp-sdopen testapp-connect testapp-files clean

endif

# The sleep rule of core patch 0040 as a plain program. AZ_SRC is the unpacked, patched Azahar source (the folder that
# holds src/); not part of test-host, because a host build does not need the source.
test-sleep-rule: tests/host/lazpy_sleep_rule_test.cpp
	@mkdir -p build
	c++ -std=c++20 -Wall -Wextra -Werror -I"$(AZ_SRC)/src/citra_libretro/lazpy" $< -o build/lazpy-sleep-rule
	build/lazpy-sleep-rule
.PHONY: test-sleep-rule
