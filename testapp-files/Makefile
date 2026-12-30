# SPDX-License-Identifier: GPL-3.0-or-later
# libazahar-py files test app: a .cxi and a .cia with a RomFS, built with devkitARM (devkitARM must be first in PATH) and
# packed with makerom: the file LAZ_MAKEROM names, else makerom on the PATH.
.SUFFIXES:

ifeq ($(strip $(DEVKITARM)),)
$(error "Set DEVKITARM, and put devkitARM first in PATH")
endif

TOPDIR ?= $(CURDIR)
include $(DEVKITARM)/3ds_rules

TARGET      := testapp-files
BUILD       := build
SOURCES     := source
INCLUDES    := source
APP_TITLE   := lazpy files app
APP_DESCRIPTION := libazahar-py files test app
APP_AUTHOR  := libazahar-py
OUTDIR      := $(CURDIR)/../build

ARCH    := -march=armv6k -mtune=mpcore -mfloat-abi=hard -mtp=soft
CFLAGS  := -g -std=gnu11 -Wall -Wextra -Werror -O2 -mword-relocations -ffunction-sections $(ARCH)
CFLAGS  += $(INCLUDE) -D__3DS__
ASFLAGS := -g $(ARCH)
LDFLAGS  = -specs=3dsx.specs -g $(ARCH) -Wl,-Map,$(notdir $*.map)
LIBS    := -lctru -lm
LIBDIRS := $(PORTLIBS) $(CTRULIB)

ifneq ($(BUILD),$(notdir $(CURDIR)))

export OUTPUT := $(OUTDIR)/$(TARGET)
export TOPDIR := $(CURDIR)
export VPATH  := $(foreach dir,$(SOURCES),$(CURDIR)/$(dir))
export DEPSDIR := $(CURDIR)/$(BUILD)

CFILES    := $(foreach dir,$(SOURCES),$(notdir $(wildcard $(dir)/*.c)))
export LD := $(CC)
export OFILES_SOURCES := $(CFILES:.c=.o)
export OFILES := $(OFILES_SOURCES)

# libctru headers by -isystem so their own warnings cannot fail our build
export INCLUDE := $(foreach dir,$(INCLUDES),-I$(CURDIR)/$(dir)) \
                  $(foreach dir,$(LIBDIRS),-isystem $(dir)/include) \
                  -I$(CURDIR)/$(BUILD)
export LIBPATHS := $(foreach dir,$(LIBDIRS),-L$(dir)/lib)

.PHONY: all clean

all: $(BUILD)
	@mkdir -p $(OUTDIR)
	@$(MAKE) --no-print-directory -C $(BUILD) -f $(CURDIR)/Makefile

$(BUILD):
	@mkdir -p $@

clean:
	@echo clean ...
	@rm -fr $(BUILD) $(OUTPUT).elf $(OUTPUT).smdh $(OUTPUT).cxi $(OUTPUT).cia

else

MAKEROM := $(or $(LAZ_MAKEROM),$(shell command -v makerom))
ifeq ($(strip $(MAKEROM)),)
$(error makerom not found: set LAZ_MAKEROM to it, or put makerom on the PATH)
endif

# big.bin is made here (64 KiB of zeros) and never committed
ROMFS_FILES := $(sort $(wildcard $(TOPDIR)/romfs/*) $(TOPDIR)/romfs/big.bin)
# -exefslogo and no banner; EnableCompress in app.rsf compresses the code, EnableCrypt: false leaves it readable
PACK = "$(MAKEROM)" -o $@ -elf $(OUTPUT).elf -rsf $(TOPDIR)/app.rsf -target t -exefslogo -icon $(OUTPUT).smdh \
       -DAPP_ROMFS="$(TOPDIR)/romfs"

.PHONY: all

all: $(OUTPUT).cxi $(OUTPUT).cia

$(TOPDIR)/romfs/big.bin:
	head -c 65536 /dev/zero > $@

$(OUTPUT).cxi : $(OUTPUT).elf $(OUTPUT).smdh $(TOPDIR)/app.rsf $(ROMFS_FILES)
	$(PACK) -f ncch

$(OUTPUT).cia : $(OUTPUT).elf $(OUTPUT).smdh $(TOPDIR)/app.rsf $(ROMFS_FILES)
	$(PACK) -f cia

# libctru's default icon (zlib licence)
$(OUTPUT).smdh : $(TOPDIR)/Makefile
	smdhtool --create "$(APP_TITLE)" "$(APP_DESCRIPTION)" "$(APP_AUTHOR)" $(CTRULIB)/default_icon.png $@

$(OUTPUT).elf : $(OFILES)

-include $(DEPSDIR)/*.d

endif
