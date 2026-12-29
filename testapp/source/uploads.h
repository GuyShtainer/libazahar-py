// SPDX-License-Identifier: GPL-3.0-or-later
// Key uploads=N: N textures of 512 x 512 RGBA8, rewritten and drawn every frame of the 3D scene, so that the GPU
// (or the emulator of it) has to take N MB of new texels each frame.
#ifndef LAZ_UPLOADS_H
#define LAZ_UPLOADS_H

#include <stdint.h>

// Make n textures (1..LAZ_UPLOADS_MAX). Returns 0 on success; call after citro2d is up.
int uploads_init(uint32_t n);
// Rewrite every texture for `frame` and draw each as a 64 x 64 image on the current citro2d target. No-op before
// uploads_init.
void uploads_draw(uint32_t frame);
// Free the textures. Safe when uploads_init was never called.
void uploads_exit(void);

#endif
