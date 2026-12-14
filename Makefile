# MendocinoGFX — compilation sans projet Xcode (macOS + MacKernelSDK)
#
#   make SDK=/chemin/vers/MacKernelSDK
#
# Le kext produit : build/MendocinoProbe.kext

SDK      ?= ../MacKernelSDK
CXX      := clang++
CC       := clang
VERSION  ?= 0.1.0
BUNDLE   := MendocinoProbe
OUT      := build/$(BUNDLE).kext

ARCH     := -target x86_64-apple-macos10.15
COMMON   := $(ARCH) -mkernel -nostdlib -fno-builtin -fno-common -fno-stack-protector \
            -DKERNEL -DKERNEL_PRIVATE -DDRIVER_PRIVATE -DAPPLE -DNeXT \
            -DMGFX_VERSION=\"$(VERSION)\" \
            -I$(SDK)/Headers -Wall -Wno-unused-parameter -O2 -g
CXXFLAGS := $(COMMON) -std=c++17 -fapple-kext -fno-rtti -fno-exceptions
CFLAGS   := $(COMMON) -std=c11

# libclang_rt.cc_kext.a est fournie par le clang de Xcode
CC_KEXT  := $(shell $(CC) -print-resource-dir 2>/dev/null)/lib/darwin/libclang_rt.cc_kext.a
LDFLAGS  := $(ARCH) -nostdlib -Xlinker -kext -Xlinker -export_dynamic \
            $(SDK)/Library/x86_64/libkmod.a $(wildcard $(CC_KEXT))

OBJS := build/obj/MendocinoProbe.o build/obj/kmod_info.o

.PHONY: all clean syntax

all: $(OUT)

build/obj/%.o: MendocinoProbe/%.cpp MendocinoProbe/*.hpp
	@mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -c $< -o $@

build/obj/%.o: MendocinoProbe/%.c
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -c $< -o $@

$(OUT): $(OBJS) MendocinoProbe/Info.plist
	@mkdir -p $(OUT)/Contents/MacOS
	$(CXX) $(OBJS) $(LDFLAGS) -o $(OUT)/Contents/MacOS/$(BUNDLE)
	sed 's/0\.1\.0/$(VERSION)/g' MendocinoProbe/Info.plist > $(OUT)/Contents/Info.plist
	@echo "OK : $(OUT)"

# Vérification de syntaxe seule (fonctionne aussi sous Linux avec clang)
syntax:
	$(CXX) $(CXXFLAGS) -fsyntax-only MendocinoProbe/MendocinoProbe.cpp
	$(CC) $(CFLAGS) -fsyntax-only MendocinoProbe/kmod_info.c

clean:
	rm -rf build
