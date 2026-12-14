//
//  MendocinoProbe.hpp
//  MendocinoGFX — phase 1 : sonde en lecture seule pour l'iGPU AMD Radeon 610M (Mendocino, 1002:1506)
//
//  Ce kext ne pilote PAS la carte graphique. Il s'attache au périphérique PCI,
//  lit quelques registres d'identification et copie la table « IP discovery »
//  d'AMD dans l'IORegistry, pour qu'on puisse l'analyser depuis l'espace utilisateur.
//

#ifndef MendocinoProbe_hpp
#define MendocinoProbe_hpp

#include <IOKit/IOService.h>
#include <IOKit/pci/IOPCIDevice.h>
#include <IOKit/IOMemoryDescriptor.h>

class MendocinoProbe : public IOService {
	OSDeclareDefaultStructors(MendocinoProbe)

public:
	IOService *probe(IOService *provider, SInt32 *score) override;
	bool start(IOService *provider) override;
	void stop(IOService *provider) override;

private:
	IOPCIDevice *pci {nullptr};
	IOMemoryMap *mmioMap {nullptr};
	volatile UInt32 *mmio {nullptr};
	IOByteCount mmioLength {0};

	UInt32 readReg(UInt32 dwordOffset);
	void writeReg(UInt32 dwordOffset, UInt32 value);
	UInt32 readVramDword(UInt64 byteOffset);

	void publishPciInfo();
	bool dumpIpDiscovery();
};

#endif /* MendocinoProbe_hpp */
