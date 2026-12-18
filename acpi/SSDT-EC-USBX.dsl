/*
 * MendocinoGFX - SSDT-EC-USBX (ASUS Vivobook Go E1504FA)
 *
 * EC   : macOS (depuis Catalina) attend un périphérique nommé "EC". Le vrai contrôleur
 *        s'appelle \_SB.PCI0.SBRG.EC0 et ne doit PAS être renommé sur un portable
 *        (batterie, touches, couvercle en dépendent) : on ajoute un EC factice, visible
 *        uniquement sous macOS.
 * USBX : valeurs d'alimentation USB standard (Dortania).
 *
 * Réf. : DSDT ASUS E1504FA.320, EC0 en \_SB.PCI0.SBRG (ligne ~6672 de captures/acpi-windows-20261218/DSDT.dsl)
 */
DefinitionBlock ("", "SSDT", 2, "MGFX", "ECUSBX", 0x00001000)
{
    Scope (\_SB)
    {
        Device (EC)
        {
            Name (_HID, "ACID0001")  // identifiant sans pilote : périphérique factice
            Method (_STA, 0, NotSerialized)
            {
                If (_OSI ("Darwin"))
                {
                    Return (0x0F)
                }

                Return (Zero)
            }
        }

        Device (USBX)
        {
            Name (_ADR, Zero)
            Method (_DSM, 4, NotSerialized)
            {
                If ((Arg2 == Zero))
                {
                    Return (Buffer (One)
                    {
                         0x03
                    })
                }

                Return (Package ()
                {
                    "kUSBSleepPowerSupply",
                    0x13EC,
                    "kUSBSleepPortCurrentLimit",
                    0x0834,
                    "kUSBWakePowerSupply",
                    0x13EC,
                    "kUSBWakePortCurrentLimit",
                    0x0834
                })
            }

            Method (_STA, 0, NotSerialized)
            {
                If (_OSI ("Darwin"))
                {
                    Return (0x0F)
                }

                Return (Zero)
            }
        }
    }
}
