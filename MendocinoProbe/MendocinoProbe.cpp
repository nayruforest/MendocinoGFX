//
//  MendocinoProbe.cpp
//  MendocinoGFX — phase 1
//
//  Références (pilote Linux amdgpu) :
//   - amdgpu_discovery.c : lecture de la table IP discovery en fin de VRAM
//   - amdgpu_device.c    : accès VRAM indirect via MM_INDEX / MM_INDEX_HI / MM_DATA
//   - discovery.h        : format binaire de la table
//
//  Sécurité : les seules écritures sont sur le couple d'index MM_INDEX/MM_INDEX_HI
//  (registres de fenêtre d'accès mémoire), comme le fait amdgpu. Aucune écriture
//  dans la mémoire, le SMU, le PSP ou l'affichage.
//

#include "MendocinoProbe.hpp"
#include <IOKit/IOLib.h>
#include <libkern/c++/OSData.h>
#include <libkern/c++/OSNumber.h>
#include <libkern/c++/OSString.h>
#include <pexpert/pexpert.h>

#define LOG(fmt, ...) IOLog("MendocinoProbe: " fmt "\n", ##__VA_ARGS__)

OSDefineMetaClassAndStructors(MendocinoProbe, IOService)

// --- Registres (offsets en dwords, depuis amdgpu) ---------------------------
static constexpr UInt32 mmMM_INDEX           = 0x0;
static constexpr UInt32 mmMM_DATA            = 0x1;
static constexpr UInt32 mmMM_INDEX_HI        = 0x6;
static constexpr UInt32 mmRCC_CONFIG_MEMSIZE = 0xde3;   // taille de la VRAM / carveout, en Mo

// --- Table IP discovery ------------------------------------------------------
static constexpr UInt64 kDiscoveryTmrOffset  = 64 * 1024;   // DISCOVERY_TMR_OFFSET
static constexpr UInt32 kDiscoveryMaxSize    = 64 * 1024;   // borne de sécurité
static constexpr UInt32 kBinarySignature     = 0x28211407;  // BINARY_SIGNATURE

static constexpr UInt16 kAmdVendor  = 0x1002;
static constexpr UInt16 kMendocino  = 0x1506;

IOService *MendocinoProbe::probe(IOService *provider, SInt32 *score) {
	char dummy[8];
	if (PE_parse_boot_argn("-mgfxoff", dummy, sizeof(dummy))) {
		LOG("désactivé par -mgfxoff");
		return nullptr;
	}
	auto dev = OSDynamicCast(IOPCIDevice, provider);
	if (!dev) return nullptr;
	UInt16 ven = dev->configRead16(kIOPCIConfigVendorID);
	UInt16 did = dev->configRead16(kIOPCIConfigDeviceID);
	if (ven != kAmdVendor || did != kMendocino) {
		LOG("périphérique inattendu %04x:%04x, ignoré", ven, did);
		return nullptr;
	}
	return IOService::probe(provider, score);
}

bool MendocinoProbe::start(IOService *provider) {
	if (!IOService::start(provider)) return false;

	pci = OSDynamicCast(IOPCIDevice, provider);
	if (!pci) return false;
	pci->retain();

	publishPciInfo();

	pci->setMemoryEnable(true);

	// Sur les GPU AMD (>= GCN), les registres MMIO sont exposés par la BAR5.
	mmioMap = pci->mapDeviceMemoryWithRegister(kIOPCIConfigBaseAddress5);
	if (!mmioMap) {
		LOG("impossible de mapper la BAR5 (MMIO)");
		setProperty("MGFX-Status", "bar5-map-failed");
		registerService();
		return true;   // on reste chargé pour que les infos PCI restent visibles
	}
	mmio = reinterpret_cast<volatile UInt32 *>(mmioMap->getVirtualAddress());
	mmioLength = mmioMap->getLength();
	setProperty("MGFX-MMIO-Length", static_cast<unsigned long long>(mmioLength), 64);
	LOG("BAR5 mappée, %llu octets", static_cast<unsigned long long>(mmioLength));

	bool ok = dumpIpDiscovery();
	setProperty("MGFX-Status", ok ? "ok" : "discovery-failed");

	registerService();
	return true;
}

void MendocinoProbe::stop(IOService *provider) {
	OSSafeReleaseNULL(mmioMap);
	mmio = nullptr;
	OSSafeReleaseNULL(pci);
	IOService::stop(provider);
}

UInt32 MendocinoProbe::readReg(UInt32 dwordOffset) {
	if (!mmio || (static_cast<IOByteCount>(dwordOffset) + 1) * 4 > mmioLength) return 0xFFFFFFFF;
	return mmio[dwordOffset];
}

void MendocinoProbe::writeReg(UInt32 dwordOffset, UInt32 value) {
	if (!mmio || (static_cast<IOByteCount>(dwordOffset) + 1) * 4 > mmioLength) return;
	mmio[dwordOffset] = value;
}

// Équivalent de amdgpu_device_mm_access() : lecture d'un dword de VRAM via la fenêtre d'index.
UInt32 MendocinoProbe::readVramDword(UInt64 byteOffset) {
	writeReg(mmMM_INDEX, static_cast<UInt32>(byteOffset) | 0x80000000);
	writeReg(mmMM_INDEX_HI, static_cast<UInt32>(byteOffset >> 31));
	return readReg(mmMM_DATA);
}

void MendocinoProbe::publishPciInfo() {
	setProperty("MGFX-VendorID",    pci->configRead16(kIOPCIConfigVendorID), 16);
	setProperty("MGFX-DeviceID",    pci->configRead16(kIOPCIConfigDeviceID), 16);
	setProperty("MGFX-RevisionID",  pci->configRead8(kIOPCIConfigRevisionID), 8);
	setProperty("MGFX-SubsystemVendorID", pci->configRead16(kIOPCIConfigSubSystemVendorID), 16);
	setProperty("MGFX-SubsystemID", pci->configRead16(kIOPCIConfigSubSystemID), 16);
	for (UInt8 bar = 0; bar < 6; bar++) {
		char key[16];
		snprintf(key, sizeof(key), "MGFX-BAR%u", bar);
		setProperty(key, pci->configRead32(kIOPCIConfigBaseAddress0 + bar * 4), 32);
	}
}

bool MendocinoProbe::dumpIpDiscovery() {
	UInt32 memsizeMb = readReg(mmRCC_CONFIG_MEMSIZE);
	setProperty("MGFX-RCC_CONFIG_MEMSIZE-MB", memsizeMb, 32);
	LOG("RCC_CONFIG_MEMSIZE = %u Mo", memsizeMb);

	if (memsizeMb == 0 || memsizeMb == 0xFFFFFFFF) {
		LOG("taille VRAM invalide, abandon");
		return false;
	}

	UInt64 pos = (static_cast<UInt64>(memsizeMb) << 20) - kDiscoveryTmrOffset;
	setProperty("MGFX-Discovery-Offset", pos, 64);

	// En-tête binaire : signature (u32), version_major (u16), version_minor (u16),
	// binary_checksum (u16), binary_size (u16)
	UInt32 sig = readVramDword(pos);
	setProperty("MGFX-Discovery-Signature", sig, 32);
	if (sig != kBinarySignature) {
		LOG("signature inattendue 0x%08x (attendu 0x%08x)", sig, kBinarySignature);
		// On copie quand même les 256 premiers octets pour diagnostic.
	}

	UInt32 w2 = readVramDword(pos + 8);     // checksum (bas) | binary_size (haut)
	UInt32 size = (sig == kBinarySignature) ? (w2 >> 16) : 256;
	if (size < 16 || size > kDiscoveryMaxSize) size = 256;
	size = (size + 3) & ~3u;

	auto buf = static_cast<UInt32 *>(IOMalloc(size));
	if (!buf) return false;
	for (UInt32 i = 0; i < size / 4; i++)
		buf[i] = readVramDword(pos + i * 4);

	auto data = OSData::withBytes(buf, size);
	IOFree(buf, size);
	if (!data) return false;
	setProperty("MGFX-IPDiscovery", data);
	data->release();

	LOG("table IP discovery copiée (%u octets) dans l'IORegistry", size);
	return sig == kBinarySignature;
}
