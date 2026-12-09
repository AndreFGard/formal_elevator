MACHINE
    visors
SETS
    DisplayMode = {
        kDisplayNormal,
        kDisplayBroken,
        kDisplayMaintenance,
        kDisplayOverweight
    }
VARIABLES
    ext_mode,
    int_mode,
    visor_level,
    visor_dir
INVARIANT
    ext_mode : DisplayMode &
    int_mode : DisplayMode &
    visor_level : NAT &
    visor_dir : -1..1
INITIALISATION
    ext_mode := kDisplayNormal ||
    int_mode := kDisplayNormal ||
    visor_level := 1 ||
    visor_dir := 0
OPERATIONS
    tick_visors(level_v, going_up, going_down, is_maintenance_v, door_broken, overweight) =
    PRE
        level_v : NAT & 
        going_up : BOOL & 
        going_down : BOOL &
        is_maintenance_v : BOOL & 
        door_broken : BOOL & 
        overweight : BOOL
    THEN
        visor_level := level_v ||
        IF is_maintenance_v = TRUE or door_broken = TRUE THEN
            visor_dir := 0
        ELSIF going_up = TRUE THEN
            visor_dir := 1
        ELSIF going_down = TRUE THEN
            visor_dir := -1
        ELSE
            visor_dir := 0
        END ||
        IF is_maintenance_v = TRUE THEN
            ext_mode := kDisplayMaintenance
        ELSIF door_broken = TRUE THEN
            ext_mode := kDisplayBroken
        ELSE
            ext_mode := kDisplayNormal
        END ||
        IF is_maintenance_v = TRUE THEN
            int_mode := kDisplayMaintenance
        ELSIF overweight = TRUE THEN
            int_mode := kDisplayOverweight
        ELSE
            int_mode := kDisplayNormal
        END
    END
END
