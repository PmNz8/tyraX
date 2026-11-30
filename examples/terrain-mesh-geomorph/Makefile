TARGET := geomorph-full.elf
ENGINEDIR ?= /tyra/engine
TYRA_MAKEFILE ?= /tyra/Makefile.base
SRCDIR := src
INCDIR := inc
BUILDDIR := obj
TARGETDIR := bin
RESDIR := res
SRCEXT := cpp
VSMEXT := vsm
VCLEXT := vcl
VCLPPEXT := vclpp
DEPEXT := d
OBJEXT := o
CFLAGS := -std=gnu++20
KEEPSYM := 0
LIB := -ltyra -leedebug
LIBDIRS := -L$(ENGINEDIR)/bin
INC := -I$(INCDIR) -I$(ENGINEDIR)/inc
INCDEP := $(INC)
include $(TYRA_MAKEFILE)

resources: $(TARGETDIR)/terrain.bin $(TARGETDIR)/morph.bin

$(TARGETDIR)/%.bin: authoring/%.bin | directories
	cp $< $@
