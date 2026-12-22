/* SPDX-License-Identifier: GPL-3.0-or-later */
/* plat/sha256.h: SHA-256 (FIPS 180-4), our own code, no library. Used where the system has no SHA-256 call to lean
 * on (Linux). On macOS it is built only to be tested against CommonCrypto. Each function returns 1 on success, as
 * the CommonCrypto calls do, so host/state.c maps its CC_SHA256_* names onto these. */
#ifndef AZH_SHA256_H
#define AZH_SHA256_H

#include <stddef.h>
#include <stdint.h>

#define AZH_SHA256_DIGEST_LENGTH 32

typedef struct {
    uint32_t h[8];                /* the running hash */
    uint64_t bytes;               /* message bytes so far */
    unsigned char block[64];      /* the pending partial block */
} azh_sha256_ctx;

int azh_sha256_init(azh_sha256_ctx *c);
int azh_sha256_update(azh_sha256_ctx *c, const void *data, size_t len);
int azh_sha256_final(unsigned char *digest32, azh_sha256_ctx *c);

#endif
