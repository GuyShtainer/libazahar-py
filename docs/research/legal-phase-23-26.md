# Legal research for phases 23 and 26: patches, `.cia`, saves, textures

Date: 2026-12-24. This is research, not a lawyer's advice. It answers the six questions of the brief for a public
repo and its releases. Labels: **settled** (statute, licence text, binding ruling), **likely** (argued from those),
**pattern** (what enforcement has shown so far, no promise), **open** (nobody has ruled).

## The outcome, sorted

**Build as planned**
1. `patch=` for IPS and BPS, on a copy of the user's own app. The original file is never changed.
2. IPS and BPS readers of our own, in Python.
3. `mods=` for an unencrypted `.cxi` (replaced files and a code patch), with the words of section 6.
4. The texture viewer (`save_textures`, `depth_image`), with sample pictures from our own test app only.

**Build with this change**
5. `.cia`: read the header, the content flag in the title metadata, and the program's own flag. Step over the ticket
   by its length and never read its fields. Refuse unless both flags say "not encrypted" (section 2).
6. The same check in Python for `.cxi`, before the core sees the file. Today the core answers an encrypted file with
   its own text, which tells the user the file "must be decrypted". That sentence must not reach our users.
7. Title saves: show the running app's own save folder only (section 3).
8. Azahar's texture dump and custom textures: document with our own test app; ship and link no packs (section 4).
9. Help, examples and errors follow the word list in section 6.

**Leave out**
10. Encrypted files in any form; ticket or key fields; installing titles; downloads or lists of patches or texture
    packs; presets by title id; system saves, shared data and other titles' saves; import from or export to a console.
11. Code from ctrtool, pyctr, ninfs, custom-install or GodMode9 (section 5).

**The owner must decide**: nothing. `STATUS.md` lists `.cia` as out of scope and the roadmap lets it in if this
consult agrees. It does, under points 5 and 6; `STATUS.md` must change in the same commit.

## 1. Patching the user's own app

**Fine for the tool; what can go wrong is the wording, and any patch we would ship.**
- US, settled: the owner of a copy may adapt it as needed to use it on a machine, and may pass adaptations on only with
  permission ([17 USC 117](https://www.law.cornell.edu/uscode/text/17/117)). The GPL allows private changes without release ([GPL FAQ](https://www.gnu.org/licenses/gpl-faq.en.html#GPLRequireSourcePostedPublic)).
- US, settled: a provider answers for its users only if it meant the infringement, shown by encouraging it or by a
  service tailored to it ([Cox v. Sony, 2026](https://www.supremecourt.gov/opinions/25pdf/24-171_bq7d.pdf)). So **examples and help text are the evidence that counts**.
- US, persuasive: a device that changes how a program runs is not itself a derivative work (Galoob, 964 F.2d 965);
  distributed files that add content to another's game can be (Micro Star, 154 F.3d 1107). We ship a tool, no files.
- EU: a lawful acquirer may adapt a program for its intended use, error correction included, unless the contract says
  otherwise ([Directive 2009/24, Art. 5(1)](https://www.legislation.gov.uk/eudr/2009/24/article/5), settled). [Sony v Datel (2024)](https://curia.europa.eu/jcms/upload/docs/application/pdf/2024-10/cp240181en.pdf) frees changes to variables in
  memory, not to code. A code patch to someone else's app is **open**.
- Japan: the owner of a copy may adapt it as needed to run it ([Art. 47-3, 47-6](https://www.cric.or.jp/english/clj/cl2.html), settled). Sellers of ready-made
  alterations have lost in court, makers of user-run tools have won (persuasive). We ship no alterations.
- Israel: [Copyright Act 2007](https://www.wipo.int/wipolex/en/text/202010); no rule against circumvention found (text checked as of 2019 only).

**Conditions**
- The only patch in the repo, tests or release is one made from our own test app.
- A wrong checksum (BPS has them, IPS does not) is an error. Never look a checksum up or name what it would match.
- No fetching from an address, no patch sites, no patch picked by title id.
- Technical, not legal: the pinned core also picks up patches from the emulated SD folder and from beside the app file.
  The planned state hash would miss those; count them or switch them off.

## 2. Unencrypted homebrew `.cia`

**Does unpacking one raise a circumvention question? Likely no, on the plain text.**
- US: to circumvent is to descramble, decrypt or otherwise get past a protection measure without authority
  ([17 USC 1201(a)(3)](https://www.law.cornell.edu/uscode/text/17/1201)). An unencrypted file has none, and reading a flag and stopping gets past nothing.
- EU: the software directive aims at means whose *sole* intended purpose is to get round a protection device
  ([Art. 7(1)(c)](https://www.legislation.gov.uk/eudr/2009/24/article/7)); for games the court looks at purpose and at real use ([PC Box, C-355/12](https://www.kth.se/social/upload/534ce6f4f276544c2334beb2/Nintendo.pdf)).
- Japan: the ban needs a program "with a function that circumvents" ([Art. 120-2](https://www.cric.or.jp/english/clj/cl8.html)). This one has none.

**Must we refuse an encrypted one?** No law found orders it (17 USC 1201(c)(3): no duty to respond to a measure).
Refuse anyway: it is our house rule, it matches the core build (key loading removed), and it shows what the tool is for.

**May our code read ticket or title-metadata fields to tell?**
- Title metadata: yes. The content type has a public "encrypted" flag, and the pinned Azahar decides the same way.
- Ticket: not needed, so do not. It holds key material. Step over it by its length; keep, print and parse none of it.
- Then the program's own flags: accept only the plain "no encryption" flag. **Every other mode counts as encrypted**, a
  fixed-key mode included. Do not claim to verify signatures.

**The words**, the same for `.cia` and `.cxi`:
> `<file>` is encrypted. libazahar runs unencrypted homebrew only.

- Stop there: no "decrypt it first", no "needs keys", no "not supported yet", no tool, site or link.
- Reword the core's own message with the next core build. Until then Python must not pass it on.
- The help of `run` and `live start` already lists `.cia`, which the core refuses today. Make it true or remove it.

## 3. Title saves

**Showing a user their own app's save is low risk**: their app made it, in their folder, and nothing is protected. In the
pinned core that save, and the app's normal extra data, lie **inside** the emulated SD folder, not outside it. Only
system saves and shared data live in the other folder. So this is a path to show, not a new store to open.
- Show the folder for the running app's own id only. Ship no save made with anyone else's app.

## 4. Texture viewer and dump

**The viewer is low risk**: a debugging view of what the app itself loaded, as in any graphics debugger. The pictures
belong to whoever made the art. Docs line: "The pictures belong to the app's author. Save them from your own app."
- **Samples from our own test app are enough, and are the only ones allowed**: another party's art as a sample would be
  plain copying. The test app's icon is libctru's default (zlib licence): credit it if shown. If a sample ever shows
  the system font, the glyphs come from the open replacement font, so its notice must go along.
- Azahar's texture dump and custom textures: describe the option and folder, prove it with a texture we drew.
- No packs, no pack links, no "all textures of an app" command. Per frame is debugging; bulk export reads as extraction.

## 5. Readers written from descriptions

**Yes, we may write all three.** A format, a layout of fields and an algorithm are not protected; the text and code
that describe them are. US: 17 USC 102(b) (settled). EU: SAS Institute, C-406/10 (settled). Japan: Art. 10(3) leaves
language, conventions and algorithms outside program copyright ([Ch. 2](https://www.cric.or.jp/english/clj/cl2.html), settled).

| Source | Licence found | Use it how |
|---|---|---|
| [BPS specification](https://github.com/Sir-Walrus/Flips/blob/master/bps_spec.md) (byuu) | public domain, stated in it | read, quote, copy |
| IPS descriptions | no official licensed text found | take the facts, write our own words |
| Azahar, pinned source | GPLv2 or any later version | may be read and ported into GPLv3; keep its notice |
| [Flips](https://github.com/Sir-Walrus/Flips) | GPLv3 or later | may be read; copied code keeps its notice. Running it to make test patches is fine |
| [RomPatcher.js](https://github.com/marcrobledo/RomPatcher.js), rombp | MIT | may be read; copied code keeps its notice |
| [3dbrew](https://www.3dbrew.org/wiki/3dbrew:Copyrights) pages | none stated | facts yes; no copied text or tables. Name the wiki, do not link its key passages |
| makerom | MIT | run it to make test files; do not copy its key files |
| ctrtool | **no licence file found**, handles keys | do not read or copy |
| pyctr, ninfs, custom-install (MIT), GodMode9 (GPLv3) | all built around decryption | licences allow it; do not read for this work |
| Leaked SDK or confidential papers | none | never |

- Write the readers fresh. Azahar's IPS code checks bounds loosely and its BPS code refuses metadata, so a port gains
  little. In each file's head, name the description used and the date. Say "written from public format descriptions";
  never "clean room", because we have read the Azahar source.

## 6. Names and words in public text

| Feature | Say | Avoid |
|---|---|---|
| `patch=` | "applies a patch file to your own app"; "IPS or BPS patch" | ROM, ROM hack, game, crack, cheat, translation, region free |
| `mods=` | "replaced files", "file overrides", "for an app you built or may change" | game mods, mod packs, mod sites |
| `.cia` | "boots an unencrypted homebrew `.cia`" | decrypt, decrypted, title key, ticket, install, "any .cia" |
| saves | "where your app's save data lies" | NAND saves, save dump, save editor, extract |
| textures | "texture viewer", "save the frame's textures" | rip, asset extractor, texture pack; "dump" only when quoting Azahar's option |

- `mods=` may stay as the argument name, since Azahar's folder has that name; the text around it says "replaced files".
- A wrong patch: "This patch was made for a different file (the checksum does not match)." Never "find the right version".
- Help for `patch=`: "Applies the patch to a copy. Use it on an app you built or are allowed to change."
- Examples use `app.3dsx`, `app.cxi`, `fix.bps`; never the name, id or checksum of a published title.
- Nintendo's names only to say what the tool works with, next to the existing "not affiliated" line. Claim no more
  than is true: not "legal", "safe" or "approved".

## 7. What stays uncertain

- **Open:** no court found has ruled on a patcher, a texture viewer or a `.cia` reader for homebrew. The answers above
  apply general rules.
- **Open:** code patches to someone else's app in the EU, beyond error correction.
- **Pattern only:** on 2026-12-24 a code search of [GitHub's public notices](https://github.com/github/dmca) gave no hit for IPS, BPS, ROM-hack or
  texture-pack terms with "Nintendo"; such a search is not complete. One 2017 notice hit a translation patch that
  carried a game's script: the content was the target, not the format. Nintendo's reported 2026 notices hit
  [Switch emulators](https://videogameschronicle.com/news/nintendo-wipes-out-400-more-switch-emulator-repositories-on-github-as-it-continues-its-fight-on-piracy) and [modchip firmware](https://torrentfreak.com/nintendo-targets-picofly-switch-modchip-firmware-in-github-dmca-takedown/); none found on 3DS tools.
- Not read in full: the Datel judgment (press release only), the InfoSoc directive's Art. 6, Israeli law after 2019,
  and Galoob, Micro Star, SAS and the Japanese rulings (from earlier notes). The EU directive: UK archive copy.
- **Ask a lawyer first** if any of these ever comes up: keys or encrypted files, money, patches or textures for other
  people's titles, or an answer to a takedown notice.
