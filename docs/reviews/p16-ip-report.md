# Phase 16 IP consult: NFC tags, local wireless, Linux core (ip-legal, 2026-12-22)

Not a lawyer; these are risk grades under the house policy. Labels: settled / persuasive / pattern (what enforcement
shows, not a safe harbour) / house rule / unresolved. "Source" = the pinned Azahar 2126.2 tree. Nothing was built or run.

| Addition | Verdict |
|---|---|
| 1a. Synthetic tag we generate; plain tag file from the user | Fine with conditions |
| 1b. Any route that takes the user's key file | Don't |
| 2. Local wireless on one machine | Fine with conditions |
| 3. Linux core as a release file | Fine with conditions, incl. Guy's go-ahead and the release audit |
| Found on the way: a missing MIT notice in the shipped cores | Fix in the next release |

## 1. NFC tags

### Why no key file (RED)
- Rule 7 says no key handling, ever. The v1.0.0 consult graded the core GREEN on the condition that no key input path is
  restored: no file, blob, option or environment variable. A key route ends that grade and becomes a counsel question.
- The user bringing the key does not help. Nintendo's 2025 notice hit LibHac, which ships no keys, as "primarily designed"
  to decrypt with keys the user supplies (pattern). A 1201 notice has no counter-notice restore path.
- An "NFC keys only" loader is the same thing. NFC secrets come through the stream patch 0008 empties; leave 0008 alone.
- README Legal says the core "loads no keys". That must stay true.

### What works without keys (source, nfc_device.cpp)
- A plain-layout file loads, reads and writes back with no key.
- An encrypted dump also loads today: the core decrypts nothing, reads the unencrypted model block, invents the rest,
  and reports success for writes it drops. Turn this fallback off (condition 3).

### Conditions
1. Lead with a synthetic tag: a small generator written by us, run at test time. Commit the generator, not tag files;
   ignore `*.bin` and `*.nfc`.
2. The generator writes our own test serial number, zeroed signature, salt and password fields, and an owner block that
   is zero or the core's own default. Copy nothing from a real tag or console. No encrypting or signing step, no
   writing to physical tags.
3. A core patch makes the load fail with a clear error when a file is not in the plain layout. This is house posture and
   correctness, not a legal duty: it keeps the tool from being a loader for retail dumps. Refuse a wrong file size too;
   the facts report found that short files are accepted and longer dumps are cut to fit.
4. Load a private copy, since the core writes back to the file it was given. Saved states also store the tag data and the
   file path, so the copy's path must hold no user name.
5. Character id: the caller may pass any number. A short id is a fact, not protectable expression (settled in the US:
   Feist, 102(b)). We ship none: the default is a made-up test value, with no table, named preset, example or ready-made
   file for a real figure, in docs, tests, issues or release notes. Unresolved: whether a made tag with a real id that
   unlocks content in a commercial game could be called a bypass. I found no case.
6. Docs never say how to dump, decrypt or download a tag, and never name or link tools or key files that do.
7. No figure images, logos or character names. Tests use our own test app only.

Enforcement (pattern): a search of github/dmca on 2026-12-22 found no Nintendo notice about amiibo, TagMo or amiitool, and
both of those repos are online (code search can miss files). The actions I found were against sellers of physical fakes.

### Name
amiibo is a registered Nintendo mark (class 9 included, per trademark aggregators; TSDR not checked). Mentioning it to say
what something is compatible with is allowed (persuasive: nominative use); naming the feature after it is avoidable.
- API, CLI, file, patch and branch names: `nfc`, e.g. `nfc_place(path)`, `nfc_remove()`, `make_test_tag()`.
- "amiibo" appears once in USING and once in the README trademark line, lower case, as an adjective. Not in headings,
  release titles or repo topics.
- Status item 1640 is tracked and its `page:` title says "Amiibo (NFC) tags from a file". Change it to "NFC tags from a
  file"; same for item 1600's `page:` line and title.

- `docs/reviews/p16-nfc-report.md` (untracked today) names the key file's entries and how the keyed route works. Cut those
  parts before it is committed. The plain-layout constants are format facts and may stay in the generator's code.

### Wording
USING: "`nfc_place(path)` puts a tag file on the emulated NFC reader; `nfc_remove()` takes it off. The file must be in the
plain (unencrypted) layout; anything else is refused. This project has no keys and cannot decrypt or sign a tag.
`make_test_tag()` makes a synthetic tag for testing your own homebrew. It is not a copy of any product, and it is not
signed, so it is not meant for a real console. No tag files are included, and we do not help obtain them."
README Legal, add: "amiibo is a trademark of Nintendo, named here only to describe the tag format the emulated reader
expects."

## 2. Local wireless between copies

No key is needed. The source uses an all-zero stand-in for the beacon key, and the data-frame encryption is unused, so
copies talk to each other and not to consoles. I see no circumvention surface and no recorded notice about this feature
(pattern). Patents were not researched.

### Conditions
1. "Loopback only" is not true of the source by default. The room server listens on every interface when given no
   address, and each client opens its socket on every interface too. Bind both to 127.0.0.1, refuse any other address,
   and offer no address option. Test it by listing the sockets. This also avoids a Windows firewall prompt.
2. Keep the beacon key at zero and the data-frame encryption unused. A source comment says what the real key would allow;
   never act on it, and do not repeat it in our docs.
3. No Download Play: it moves programs between consoles and has its own key slot. Needs a new consult.
4. Web service stays off: no public room list, no account, no announce.
5. MAC addresses are generated, never copied from a console. The room shares the running program's name and id among
   members, so keep those out of published logs.
6. Prove it with our own test app, not a commercial game.

### Name and wording
"Local wireless" is descriptive and fine; "UDS" is fine as the service name. Do not use StreetPass, SpotPass, Download
Play or Nintendo Network as feature names.
USING: "Copies running on the same computer can see each other over the emulated local wireless (UDS). Traffic stays on the
loopback interface. It does not reach other computers, real consoles or any online service."
Use the second and third sentences only after condition 1 is tested.

## 3. Linux core

### GPL source: little is new
- Build from `core/PIN-nokeys` with the key blob off. The Azahar nokeys, OpenSSL and system-archives assets then serve
  Linux unchanged. Never build from or attach Azahar's own tarball.
- Add the Linux build script, workflow, any toolchain file and new patches to `tools/build-files.txt`, so they are in the
  build tarball. GPLv3 section 1 includes the scripts that control compilation (settled).
- `build.inputs` records the container digest, compiler packages, cmake line, OpenSSL Configure line, archive hashes and
  commit. SOURCE.md (page and zip) gets a Linux entry.
- Convey under GPLv3 only, as now.

### Runtime libraries
- Link glibc, libm, libstdc++ and libgcc dynamically and ship none of them. They then need no source or notice from us
  (GPLv3 System Libraries; persuasive reading).
- Static libstdc++ and libgcc are also allowed (GCC Runtime Library Exception, settled text). Then add the notice line
  and, as on Windows, attach the source package.
- Never link glibc statically and never bundle distro libraries: LGPL duties start there.
- Never ship the Vulkan loader, a driver or Mesa. Software Vulkan is for CI only and stays out of uploaded artifacts.

### OpenSSL
- Same static 3.6.5, built by us from the same tarball, not the distro's package. Same Apache-2.0 duties: licence text and
  "The OpenSSL Project Authors" inside the zip.
- Add a Linux section to `core/OPENSSL.md`. Set the compiled-in folders to neutral system paths, not the build folder.

### Notices
- Generate `NOTICES-linux-x64.md` from the actual link map. Expect the Windows x86-64 list (glad, xbyak, zycore, zydis
  added, oaknut gone) minus the mingw-w64 block. Do not reuse the macOS file.
- Its last section must not mention MoltenVK or `vulkan-1.dll`. Say: "The Vulkan loader and driver come from your system
  and are not included."
- The zip holds the core, LICENSE, COPYING-azahar.txt, NOTICES, SOURCE.md and build.inputs.

### Gates
- `release_check.py` and the gate_f2 key search must run on the exact `.so` in the zip and find nothing. Also check: no
  RPATH, no home or runner path, and only the expected libraries in the dynamic section.
- Standing condition in item 500: no Linux release asset without Guy and the legal audit. A public CI artifact counts as
  distribution, so upload the core only as a complete zip that passed the gates.

### Wording
README: "Linux x86-64: built and tested in CI on <distro and version>, with software Vulkan. Other distributions and real
GPUs are not tested." Trademark line, add: "Linux is a registered trademark of Linus Torvalds." Add Ubuntu (Canonical) if
named.

## 4. Found on the way: missing MIT notice (existing releases)

`src/core/hle/service/nfc/amiibo_crypto.cpp` is part of the core and carries a second header: "Copyright 2017
socram8888/amiitool, Licensed under MIT". NOTICES.md lists the file only under yuzu (GPL). The staged v1.0.0 macOS zip and
both v1.5.0 core zips have no mention of amiitool. MIT asks for its notice in all copies, so this is a real but small gap
(settled text), not a Nintendo issue.
- Fix: add an amiitool group to `tools/mknotices.py` with the file's header line plus the full text of amiitool's LICENSE
  (Marcos Del Sol Vives 2015-2017, javiMaD 2016, Michael Armbruster 2016), and regenerate all NOTICES.
- Suggested: ship it in the next release and say so in its notes. No need to pull v1.5.0; the header is already in the
  source asset on the same page.
- This is the only place the tool's name belongs. It is a credit, not a pointer.

## Order for the builder
1. The notice fix. 2. Rename the status items. 3. NFC: refuse non-plain files, then the generator. 4. Wireless: bind to
loopback before any test. 5. Linux: gates and notices before any artifact upload. 6. `release-legal-audit` before the push
and the release, with this file as its checklist.

## Come back to ip-legal if
anyone asks for key input, encrypted or signed tags, real-figure presets, writing physical tags, wireless beyond loopback,
Download Play, or bundled libraries in the Linux zip.

## Sources
- Source files: `core/hle/service/nfc/{nfc_device,amiibo_crypto}.cpp`, `core/hle/service/nwm/{uds_beacon,uds_data}.cpp`,
  `network/{room,room_member}.cpp`, `core/hw/aes/key.cpp`; our patches 0007 and 0008.
- `docs/reviews/release-ip-legal.md` sections 1-3; `docs/reviews/phase-7-ip-legal.md` sections 1-4;
  `runs/reviews/release-legal-audit-v1.5.0{,-source}.md`; `~/.claude/ip-publishing-policy.md` rules 5 and 7.
- GPLv3 section 1 (repo `LICENSE`).
- LibHac notice: https://github.com/github/dmca/blob/master/2025/05/2025-05-15-nintendo.md (via the toolkit KB)
- amiitool licence: https://github.com/socram8888/amiitool/blob/master/LICENSE
- amiibo mark: https://trademarks.justia.com/863/05/amiibo-86305114.html , https://markinton.com/trademark/amiibo-86305111
- Fake-goods case: https://nintendowire.com/news/2025/03/05/nintendo-and-amazon-win-lawsuit-against-counterfeit-amiibo-sellers/

## Candidate entry for the toolkit's ip-law-and-publishing.md (not added; for the main loop)
2026-12-22, libazahar-py: NFC in a key-free emulator core is GREEN with a synthetic or plain tag and RED with any key input
(LibHac pattern). No Nintendo notice naming amiibo, TagMo or amiitool found in github/dmca (code search). Upstream Citra
rooms listen on all interfaces by default, so "loopback only" needs a patch. Compiled-in files can carry a second licence
header; a notices generator that matches one owner per file misses it.
