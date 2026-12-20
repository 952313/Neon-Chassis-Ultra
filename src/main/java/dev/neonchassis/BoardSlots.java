package dev.neonchassis;

import java.util.EnumSet;
import java.util.Set;

/**
 * Per-mainboard slot availability researched from official specifications.
 *
 * The mod models two RAM bays even when a retail board has four physical DIMM
 * slots; both modelled bays are available on every supported desktop board.
 * STORAGE is the M.2 NVMe bay. TF is a physically separate microSD card slot,
 * not an alternative item for the NVMe bay. PSU and COOLER are kept as generic
 * system bays for every supported board.
 *
 * Model-name caveat: the item names omit retail suffixes, so the reference
 * model used for each lookup is recorded here and in docs/BOARD_SLOTS.md.
 */
public record BoardSlots(String referenceModel, Set<PartType> supportedBays) {
    public BoardSlots {
        supportedBays = Set.copyOf(supportedBays);
    }

    private static Set<PartType> desktopBays() {
        return EnumSet.of(
                PartType.CPU, PartType.COOLER, PartType.RAM, PartType.RAM2,
                PartType.GPU, PartType.STORAGE, PartType.PSU);
    }

    /** ASUS ROG MAXIMUS Z890 HERO: LGA1851, 4 DIMM DDR5, PCIe x16, M.2; no microSD/TF slot. */
    public static final BoardSlots ROG_MAXIMUS_Z890_HERO =
            new BoardSlots("ASUS ROG MAXIMUS Z890 HERO", desktopBays());

    /** ASUS ROG CROSSHAIR X870E HERO: AM5, 4 DIMM DDR5, PCIe x16, M.2; no microSD/TF slot. */
    public static final BoardSlots ROG_CROSSHAIR_X870E_HERO =
            new BoardSlots("ASUS ROG CROSSHAIR X870E HERO", desktopBays());

    /** MSI MEG Z890 ACE: LGA1851, 4 DIMM DDR5, PCIe x16, 5 M.2; no microSD/TF slot. */
    public static final BoardSlots MSI_MEG_Z890_ACE =
            new BoardSlots("MSI MEG Z890 ACE", desktopBays());

    /** MSI MAG B650 TOMAHAWK WIFI: AM5, 4 DIMM DDR5, PCIe x16, 3 M.2; no microSD/TF slot. */
    public static final BoardSlots MSI_MAG_B650_TOMAHAWK_WIFI =
            new BoardSlots("MSI MAG B650 TOMAHAWK WIFI", desktopBays());

    /** MSI MPG Z790 CARBON WIFI: LGA1700, 4 DIMM DDR5, PCIe x16, 5 M.2; no microSD/TF slot. */
    public static final BoardSlots MSI_MPG_Z790_CARBON_WIFI =
            new BoardSlots("MSI MPG Z790 CARBON WIFI", desktopBays());

    /**
     * Orange Pi 4 Pro: soldered Allwinner A733 (no CPU socket), soldered LPDDR5
     * (no DIMM slots), no discrete GPU slot. It has an M.2 M-Key PCIe NVMe slot,
     * a microSD/TF slot (officially rated up to 128 GB; the mod accepts the
     * requested 8..2048 GB item line in this physical slot), cooling and power.
     */
    public static final BoardSlots ORANGE_PI_4_PRO = new BoardSlots(
            "Orange Pi 4 Pro",
            EnumSet.of(PartType.COOLER, PartType.STORAGE, PartType.PSU, PartType.TF));

    public boolean supports(PartType bay) {
        return this.supportedBays.contains(bay);
    }

    /** Short server-side reason shown in the console status line when a bay is absent. */
    public String denialFor(PartType bay) {
        return switch (bay) {
            case CPU -> "该主板没有可更换的 CPU 插槽（处理器已集成）";
            case RAM, RAM2 -> "该主板没有内存插槽";
            case GPU -> "该主板没有独立显卡插槽";
            case TF -> "该主板没有 TF 卡插槽";
            case STORAGE -> "该主板没有 NVMe 固态硬盘插槽";
            case COOLER -> "该主板不支持此散热方案";
            case PSU -> "该主板不支持此电源";
            default -> "该主板不支持此插槽：" + bay.name();
        };
    }
}
