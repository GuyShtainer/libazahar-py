// SPDX-License-Identifier: GPL-3.0-or-later
// Key view=1: 14 textured quads, one per texture format, and two plain quads at two depths, drawn every frame of the
// 3D scene.
#ifndef LAZ_TEXTURES_H
#define LAZ_TEXTURES_H

#include <citro3d.h>

// Make the textures, the shader and the quads. Returns 0 on success.
int textures_init(void);
// Draw the 16 quads with the given projection into the current target; unbinds the texture afterwards.
void textures_draw(const C3D_Mtx *projection);
// Free what textures_init made. Safe when it was never called.
void textures_exit(void);

#endif
