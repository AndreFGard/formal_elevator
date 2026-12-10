MACHINE
    main
SEES
    core
INCLUDES
    controller, visors
PROMOTES
    press_level, press_up,         press_down,ToggleMaintenanceKey,BlockDoor,AddPassenger,RemovePassenger,
    release_level, release_up, release_down,
    button_open, button_close, UnblockDoor, GetState
SETS
    CyclePhase = {MAIN, VISORS, BUTTONS}
VARIABLES
    exception,
    phase
INVARIANT
    exception : BOOL & 
    exception = FALSE &
    phase : CyclePhase &

    // the preconditions to each state after we transition to it
    (state = kNoObjective => direction = kStopped & door = kClosed & is_maintenance = FALSE) &
    (state = kOpening     => direction = kStopped & door = kClosed & is_maintenance = FALSE) &
    (state = kClosing     => direction = kStopped & door = kOpen) &
    (state = kMaintenance => direction = kStopped & door = kOpen) &
    (state = kWorking     => door = kClosed & is_maintenance = FALSE & broader_direction /= kStopped &
                             (direction = kUp => broader_direction = kUp) & (direction = kDown => broader_direction = kDown)) &
    (door = kClosed => weight <= kMaxWeight & n_passengers <= kMaxPassengers) &
    (state = kWorking & door = kClosed & NEEDS_MOVE_UP_MAIN   => CAN_MOVE_CONT_MAIN(kUp)) &
    (state = kWorking & door = kClosed & NEEDS_MOVE_DOWN_MAIN => CAN_MOVE_CONT_MAIN(kDown)) &


    // links visor to equipments.
    visor_level : 1..kNLevels &
    visor_dir : Direction &
    (phase = BUTTONS => visor_level = level)
INITIALISATION
    exception := FALSE ||
    phase := MAIN
DEFINITIONS
CAN_MOVE_CONT_MAIN(new_dir) == (
    new_dir: Direction & 
    weight <= kMaxWeight &
    n_passengers <= kMaxPassengers &
    (new_dir = direction or direction = kStopped) &
    door = kClosed &
    is_maintenance = FALSE &
    (new_dir = kUp or new_dir = kDown) &
    (new_dir = kUp => level /= kNLevels) &
    (new_dir = kDown => level /= 1)
);

ALL_MAIN == (requests \/ up_requests \/ down_requests);

GET_UP_MAIN == (
    {lvr | lvr : requests  & lvr >= level}  \/ {lvu | lvu : up_requests  & lvu >= level}
     \/ {lvd | lvd : down_requests & lvd > level & !gg .(gg : ALL_MAIN => gg <= lvd)}
);

GET_DOWN_MAIN == (
    {lvr | lvr : requests  & lvr <= level}  \/ {lvd | lvd : down_requests  & lvd <= level}
    \/ {lvu | lvu : up_requests & lvu < level & !gg .(gg : ALL_MAIN => gg >= lvu)}
);

HAS_UP_ABOVE_MAIN == ({lva | lva : GET_UP_MAIN & lva > level} /= {});
HAS_DOWN_BELOW_MAIN == ({lvb | lvb : GET_DOWN_MAIN & lvb < level} /= {});

NEEDS_MOVE_UP_MAIN == (broader_direction = kUp & level < kNLevels & HAS_UP_ABOVE_MAIN);
NEEDS_MOVE_DOWN_MAIN == (broader_direction = kDown & level > 1 & HAS_DOWN_BELOW_MAIN)

OPERATIONS
    TickMain =
    PRE
        phase = MAIN
    THEN
        IF state = kNoObjective THEN
            NoObjective
        ELSIF state = kWorking THEN
            Working
        ELSIF state = kOpening THEN
            Opening
        ELSIF state = kClosing THEN
            Closing
        ELSIF state = kMaintenance THEN
            Maintenance
        ELSE
            exception := TRUE
        END ||
        phase := VISORS
    END;
    
    TickVisors =
    PRE
        phase = VISORS
    THEN
        tick_visors(level,
                    bool(broader_direction = kUp),
                    bool(broader_direction = kDown),
                    is_maintenance,
                    bool(door_open_time >= kMaxDoorOpenTime),
                    bool(weight > kMaxWeight or n_passengers > kMaxPassengers)) ||
        phase := BUTTONS
    END;
    
    TickButtons =
    PRE
        phase = BUTTONS
    THEN
        tick_buttons ||
        phase := MAIN
    END
    
END
