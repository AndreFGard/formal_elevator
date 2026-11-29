MACHINE
    main
INCLUDES
    controller, visors
PROMOTES
    press_level, press_up,         press_down,ToggleMaintenanceKey,BlockDoor,AddPassenger,RemovePassenger,
    release_level, release_up, release_down,
    button_open, button_close, UnblockDoor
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

    state /= kWaitingBoarding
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

// Mirrors of controller's definitions (DEFINITIONS are not exported by INCLUDES).
ALL_MAIN == (requests \/ up_requests \/ down_requests);

GET_UP_MAIN == (
    {lv | lv : requests  & lv >= level}  \/ {lv | lv : up_requests  & lv >= level}
     \/ {lv | lv : down_requests & lv > level & !gg .(gg : ALL_MAIN => gg <= lv)}
);

GET_DOWN_MAIN == (
    {lv | lv : requests  & lv <= level}  \/ {lv | lv : down_requests  & lv <= level}
    \/ {lv | lv : up_requests & lv < level & !gg .(gg : ALL_MAIN => gg >= lv)}
);

HAS_UP_ABOVE_MAIN == ({lv | lv : GET_UP_MAIN & lv > level} /= {});
HAS_DOWN_BELOW_MAIN == ({lv | lv : GET_DOWN_MAIN & lv < level} /= {});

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
        tick_visors ||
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
