/*
 * MendocinoGFX - SSDT-CPUR (ASUS Vivobook Go E1504FA, Ryzen 5 7520U : 4 cœurs / 8 threads)
 *
 * Le firmware déclare les processeurs comme périphériques ACPI0007 (\_SB.PLTF.P000..P007,
 * SSDT « CPUSSDT »). macOS attend des objets « Processor » : on en déclare 8, visibles
 * uniquement sous macOS, avec les identifiants de la table MADT (Processor ID 0x01..0x08,
 * Local APIC 0x00..0x07, seuls les 8 premiers activés).
 *
 * Même principe que la SSDT-CPUR de Dortania (cartes AMD B550/A520).
 */
DefinitionBlock ("", "SSDT", 2, "MGFX", "CPUR", 0x00001000)
{
    Scope (\_SB)
    {
        Processor (CP00, 0x01, 0x00000000, 0x00)
        {
            Method (_STA, 0, NotSerialized)
            {
                If (_OSI ("Darwin"))
                {
                    Return (0x0F)
                }

                Return (Zero)
            }
        }

        Processor (CP01, 0x02, 0x00000000, 0x00)
        {
            Method (_STA, 0, NotSerialized)
            {
                If (_OSI ("Darwin"))
                {
                    Return (0x0F)
                }

                Return (Zero)
            }
        }

        Processor (CP02, 0x03, 0x00000000, 0x00)
        {
            Method (_STA, 0, NotSerialized)
            {
                If (_OSI ("Darwin"))
                {
                    Return (0x0F)
                }

                Return (Zero)
            }
        }

        Processor (CP03, 0x04, 0x00000000, 0x00)
        {
            Method (_STA, 0, NotSerialized)
            {
                If (_OSI ("Darwin"))
                {
                    Return (0x0F)
                }

                Return (Zero)
            }
        }

        Processor (CP04, 0x05, 0x00000000, 0x00)
        {
            Method (_STA, 0, NotSerialized)
            {
                If (_OSI ("Darwin"))
                {
                    Return (0x0F)
                }

                Return (Zero)
            }
        }

        Processor (CP05, 0x06, 0x00000000, 0x00)
        {
            Method (_STA, 0, NotSerialized)
            {
                If (_OSI ("Darwin"))
                {
                    Return (0x0F)
                }

                Return (Zero)
            }
        }

        Processor (CP06, 0x07, 0x00000000, 0x00)
        {
            Method (_STA, 0, NotSerialized)
            {
                If (_OSI ("Darwin"))
                {
                    Return (0x0F)
                }

                Return (Zero)
            }
        }

        Processor (CP07, 0x08, 0x00000000, 0x00)
        {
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
