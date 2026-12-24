// SPDX-License-Identifier: GPL-3.0-or-later
// Key cube=1: one quad with a cube map of six 8x8 faces, one plain colour each, drawn every frame of the 3D scene.
#ifndef LAZ_CUBE_H
#define LAZ_CUBE_H

#include <citro3d.h>

// Make the texture, the shader and the quad. Returns 0 on success.
int cube_init(void);
// Draw the quad with the given projection into the current target; unbinds the texture afterwards.
void cube_draw(const C3D_Mtx *projection);
// Free what cube_init made. Safe when it was never called.
void cube_exit(void);

#endif
