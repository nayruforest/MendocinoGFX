// Équivalent du fichier que Xcode génère automatiquement pour un kext IOKit.
#include <mach/mach_types.h>
#include <mach/kmod.h>

#ifndef MGFX_BUNDLE_ID
#define MGFX_BUNDLE_ID "fr.mendocinogfx.MendocinoProbe"
#endif
#ifndef MGFX_VERSION
#define MGFX_VERSION "0.1.0"
#endif

extern kern_return_t _start(kmod_info_t *, void *);
extern kern_return_t _stop(kmod_info_t *, void *);

KMOD_EXPLICIT_DECL(MGFX_BUNDLE_ID, MGFX_VERSION, _start, _stop)
__private_extern__ kmod_start_func_t *_realmain = 0;
__private_extern__ kmod_stop_func_t *_antimain = 0;
__private_extern__ int _kext_apple_cc = __APPLE_CC__;
