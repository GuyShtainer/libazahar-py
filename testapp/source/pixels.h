// SPDX-License-Identifier: GPL-3.0-or-later
// The keys pixels=1 and bigdraw=N (phase 56): scenes of known covered area for the pixel count, and two heavy frames.
#ifndef LAZ_PIXELS_H
#define LAZ_PIXELS_H

#include <stdint.h>

// pixels=1, at boot and before citro3d is up: one frame per scene (PixelScene in pixels.c). Leaves citro3d down.
void pixels_run(void);
// bigdraw=N (1 to 8): citro3d up, the mesh of 20,000 triangles made. Returns 0 on success.
int bigdraw_init(uint32_t kind);
// One frame: kind 1 draws the 20,000 triangles at once; kind 2 draws 1,000 of them 100 times, through the long shader.
void bigdraw_frame(void);
void bigdraw_exit(void);

#endif
