package dev.neonchassis;

public enum PartType {
    CASE,
    BOARD,
    CPU,
    COOLER,
    RAM,
    RAM2,
    GPU,
    STORAGE,
    PSU,
    /** Removable microSD/TF card; appended last so existing ordinal/NBT indexes stay stable. */
    TF
}
