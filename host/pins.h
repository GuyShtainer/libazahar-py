/* pins.h: the core versions this host accepts (docs/PLAN.md 2.4). Change only together with tools/fetch.sh. */
#ifndef AZH_PINS_H
#define AZH_PINS_H

#define AZH_STOCK_VERSION "2126.2"
/* Azahar's own CI builds of that tag (the official Windows libretro core) name themselves by the pinned commit's
   short hash (core/PIN AZAHAR_COMMIT), so the stock core may also report this; no suffixes ever follow it */
#define AZH_STOCK_COMMIT "219d743"
/* our core's suffixes: lazpy.1 (the first core, never released) and lazpy.2 (adds lazpy_threads) and lazpy.3 (exact inputs,
   fault hook, svc 0x11) and lazpy.4 (HOME option, gyro pin, mic read 1024, stereo touch) and lazpy.5 (camera and NFC tag
   exports) and lazpy.6 (system controls) and lazpy.7 (call log, draw list) and lazpy.8
   (lighter states), lazpy.9 (which code ran, busy ticks, fast mode),
   lazpy.10 (the practice console: crashes, HOME, network off, an Old 3DS), lazpy.11 (a console's limits, SD card times) and
   lazpy.12 (call times, processor waits), lazpy.13 (going backwards), lazpy.14 (drawing times), lazpy.15 (keyboard,
   SD card failures, time by function) and lazpy.16 (badly aligned atomics, call stops, which instructions ran) and lazpy.17 (card work, when threads last ran); the text is for messages */
#define AZH_LAZPY_SUFFIXES { "-lazpy.1", "-lazpy.2", "-lazpy.3", "-lazpy.4", "-lazpy.5", "-lazpy.6", "-lazpy.7", "-lazpy.8", "-lazpy.9", "-lazpy.10", "-lazpy.11", "-lazpy.12", "-lazpy.13", "-lazpy.14", "-lazpy.15", "-lazpy.16", "-lazpy.17" }
#define AZH_LAZPY_SUFFIX_TEXT "-lazpy.1, -lazpy.2, -lazpy.3, -lazpy.4, -lazpy.5, -lazpy.6, -lazpy.7, -lazpy.8, -lazpy.9, -lazpy.10, -lazpy.11, -lazpy.12, -lazpy.13, -lazpy.14, -lazpy.15, -lazpy.16 or -lazpy.17"

#endif
