MACHINE
    buttons
SEES
    equipments
SETS
    ButtonType = {INTERNAL, UP, DOWN}
ABSTRACT_CONSTANTS
    valid_buttons
PROPERTIES
    valid_buttons = ({INTERNAL} * (1..kNLevels)) \/ 
                    ({UP} * (1..kNLevels-1)) \/ 
                    ({DOWN} * (2..kNLevels))
// concrete to reduce boilerplate in  the implementation.
VARIABLES
    requests,
    up_requests,
    down_requests,
    press_time,
    leds,
    pressed_buttons,
    blink_time
INVARIANT
    requests : POW(1..kNLevels) &
    up_requests : POW(1..kNLevels-1) &
    down_requests : POW(2..kNLevels) &
    press_time : valid_buttons --> NATURAL &
    leds : valid_buttons --> LedState &
    pressed_buttons : POW(valid_buttons) &
    blink_time : valid_buttons --> NATURAL &
    
    // helps controller
    (up_requests \/ down_requests \/ requests) <: 1..(kNLevels)
INITIALISATION
    requests := {} ||
    up_requests := {} ||
    down_requests := {} ||
    press_time := valid_buttons * {0} ||
    leds := valid_buttons * {OFF} ||
    pressed_buttons := {} ||
    blink_time := valid_buttons * {0}
DEFINITIONS
    ALL_OBJECTIVES == (requests \/ up_requests \/ down_requests);

    GET_OBJECTIVES_UP == (
        {lvr | lvr : requests  & lvr >= level}  \/ {lvu | lvu : up_requests  & lvu >= level}
        // A down request above everything else is only reachable on the way up.
         \/ {lvd | lvd : down_requests & lvd > level & !gg .(gg : ALL_OBJECTIVES => gg <= lvd)}
    );

    GET_OBJECTIVES_DOWN == (
        {lvr | lvr : requests  & lvr <= level}  \/ {lvd | lvd : down_requests  & lvd <= level}
        \/ {lvu | lvu : up_requests & lvu < level & !gg .(gg : ALL_OBJECTIVES => gg >= lvu)}
    );

    HAS_OBJECTIVE_UP == (GET_OBJECTIVES_UP /= {});
    HAS_OBJECTIVE_DOWN == (GET_OBJECTIVES_DOWN /= {});
    HAS_OBJECTIVE_AT_LEVEL_UP == (level : GET_OBJECTIVES_UP);
    HAS_OBJECTIVE_AT_LEVEL_DOWN == (level : GET_OBJECTIVES_DOWN);
    HAS_OBJECTIVE_ABOVE_UP == ({lva | lva : GET_OBJECTIVES_UP & lva > level} /= {});
    HAS_OBJECTIVE_BELOW_DOWN == ({lvb | lvb : GET_OBJECTIVES_DOWN & lvb < level} /= {});

    CLOSEST_UP == (min(GET_OBJECTIVES_UP) - level);
    CLOSEST_DOWN == (level - max(GET_OBJECTIVES_DOWN))

OPERATIONS
    res <-- has_objective_up = BEGIN
        res := bool(HAS_OBJECTIVE_UP)
    END;

    res <-- has_objective_down = BEGIN
        res := bool(HAS_OBJECTIVE_DOWN)
    END;

    res <-- at_objective_up = BEGIN
        res := bool(HAS_OBJECTIVE_AT_LEVEL_UP)
    END;

    res <-- at_objective_down = BEGIN
        res := bool(HAS_OBJECTIVE_AT_LEVEL_DOWN)
    END;

    res <-- has_objective_above_up = BEGIN
        res := bool(HAS_OBJECTIVE_ABOVE_UP)
    END;

    res <-- has_objective_below_down = BEGIN
        res := bool(HAS_OBJECTIVE_BELOW_DOWN)
    END;

    res <-- must_turn_down = BEGIN
        res := bool(level : down_requests & (GET_OBJECTIVES_UP - {level} = {}))
    END;

    res <-- must_turn_up = BEGIN
        res := bool(level : up_requests & (GET_OBJECTIVES_DOWN - {level} = {}))
    END;

    // Breaks a tie in the optimal manner.
    res <-- preferred_direction = BEGIN
        IF HAS_OBJECTIVE_UP & HAS_OBJECTIVE_DOWN THEN
            IF CLOSEST_UP < CLOSEST_DOWN THEN
                res := kUp
            ELSE
                res := kDown
            END
        ELSE
            res := kStopped
        END
    END;

    tick_buttons = 
    LET 
        next_press_time,
        int_3,
        up_3,
        down_3,
        next_blink_time,
        finished_blinking,
        all_reqs
    BE
        next_press_time = press_time <+ { bb, tt | bb : pressed_buttons & tt : NATURAL & tt = press_time(bb) + 1 } &
    
        int_3 = { nn | nn : requests & (INTERNAL |-> nn) : pressed_buttons & press_time(INTERNAL |-> nn) + 1 = 3 } &
        up_3 = { nn | nn : up_requests & (UP |-> nn) : pressed_buttons & press_time(UP |-> nn) + 1 = 3 } &
        down_3 = { nn | nn : down_requests & (DOWN |-> nn) : pressed_buttons & press_time(DOWN |-> nn) + 1 = 3 } &

        next_blink_time = blink_time <+ { bb, tt | bb : valid_buttons & leds(bb) = BLINK & tt : NATURAL & tt = blink_time(bb) + 1 } &
        finished_blinking = { bb | bb : valid_buttons & leds(bb) = BLINK & blink_time(bb) + 1 >= 2 } &
        
        all_reqs = ({INTERNAL} * requests) \/ ({UP} * up_requests) \/ ({DOWN} * down_requests)
    IN
        press_time := next_press_time <+ 
                      (({INTERNAL} * int_3) * {0}) <+ 
                      (({UP} * up_3) * {0}) <+ 
                      (({DOWN} * down_3) * {0}) ||
        up_requests := up_requests - up_3 ||
        down_requests := down_requests - down_3 ||
    
        IF int_3 /= {} THEN
            IF requests - int_3 /= {} THEN
                requests := requests - int_3 ||
                leds := leds <+ ((finished_blinking /\ all_reqs) * {ON}) <+ ((finished_blinking - all_reqs) * {OFF}) <+
                        (({UP} * up_3) * {OFF}) <+ 
                        (({DOWN} * down_3) * {OFF}) <+ 
                        (({INTERNAL} * int_3) * {OFF}) ||
                blink_time := next_blink_time <+ (finished_blinking * {0})
            ELSE

                ANY chosen WHERE
                    chosen : int_3
                THEN
            
                    requests := requests - (int_3 - {chosen}) ||
            
                    leds := leds <+ 
                            ((finished_blinking /\ all_reqs) * {ON}) <+
                            ((finished_blinking - all_reqs) * {OFF}) <+
                            (({UP} * up_3) * {OFF}) <+
                            (({DOWN} * down_3) * {OFF}) <+
                            (({INTERNAL} * (int_3 - {chosen})) * {OFF}) <+
                            (({INTERNAL} * {chosen}) * {BLINK}) ||
            
                    blink_time := next_blink_time <+
                                  (finished_blinking * {0}) <+
                                  (({INTERNAL} * {chosen}) * {0})
            
                END
            
            END
        ELSE
            leds := leds <+ ((finished_blinking /\ all_reqs) * {ON}) <+ ((finished_blinking - all_reqs) * {OFF}) <+
                    (({UP} * up_3) * {OFF}) <+ 
                    (({DOWN} * down_3) * {OFF}) ||
            blink_time := next_blink_time <+ (finished_blinking * {0})
        END
    END;
    
    press_level(num) = 
    PRE
        num : 1..kNLevels &
        (INTERNAL|->num) /: pressed_buttons
    THEN
        IF is_maintenance = FALSE THEN
            requests := requests \/ {num} ||
            leds(INTERNAL |-> num) := ON ||
            pressed_buttons := pressed_buttons \/ {INTERNAL |-> num} ||
            press_time(INTERNAL |-> num) := 0
        ELSE
            leds(INTERNAL|->num) := BLINK ||
            blink_time(INTERNAL |-> num) := 0
        END
    END;

    press_up(num) = 
    PRE
        num : 1..(kNLevels - 1) &
        (UP|->num) /: pressed_buttons
    THEN
        IF is_maintenance = FALSE THEN
            up_requests := up_requests \/ {num} ||
            leds(UP |-> num) := ON ||
            pressed_buttons := pressed_buttons \/ {UP |-> num} ||
            press_time(UP |-> num) := 0
        ELSE
            leds(UP|->num) := BLINK ||
            blink_time(UP |-> num) := 0
        END
    END;

    press_down(num) = 
    PRE
        num : 2..kNLevels &
        (DOWN|->num) /: pressed_buttons
    THEN
        IF is_maintenance = FALSE THEN
            down_requests := down_requests \/ {num} ||
            leds(DOWN |-> num) := ON ||
            pressed_buttons := pressed_buttons \/ {DOWN |-> num} ||
            press_time(DOWN |-> num) := 0
        ELSE
            leds(DOWN|->num) := BLINK ||
            blink_time(DOWN |-> num) := 0
        END
    END;

    release_level(num) =
    PRE
        num : 1..kNLevels &
        (INTERNAL|->num) : pressed_buttons
    THEN
        pressed_buttons := pressed_buttons - {INTERNAL |-> num} ||
        press_time(INTERNAL |-> num) := 0
    END;

    release_up(num) =
    PRE
        num : 1..(kNLevels - 1) &
        (UP|->num) : pressed_buttons
    THEN
        pressed_buttons := pressed_buttons - {UP |-> num} ||
        press_time(UP |-> num) := 0
    END;

    release_down(num) =
    PRE
        num : 2..kNLevels &
        (DOWN|->num) : pressed_buttons
    THEN
        pressed_buttons := pressed_buttons - {DOWN |-> num} ||
        press_time(DOWN |-> num) := 0
    END;
    
    clear_all = 
    BEGIN
        requests := {} ||
        up_requests := {} ||
        down_requests := {} ||
        press_time := valid_buttons * {0} ||
        leds := valid_buttons * {OFF} ||
        pressed_buttons := {} ||
        blink_time := valid_buttons * {0}
    END;
    
    reach_floor(num, bdir) =
    PRE
        num : 1..kNLevels &
        bdir : Direction
    THEN
        requests := requests - {num} ||
        IF bdir = kUp THEN
            up_requests := up_requests - {num} ||
            leds := leds <+ (({INTERNAL, UP} * {num} /\ valid_buttons) * {OFF})
        ELSIF bdir = kDown THEN
            down_requests := down_requests - {num} ||
            leds := leds <+ (({INTERNAL, DOWN} * {num} /\ valid_buttons) * {OFF})
        ELSE
            up_requests := up_requests - {num} ||
            down_requests := down_requests - {num} ||
            leds := leds <+ (({INTERNAL, UP, DOWN} * {num} /\ valid_buttons) * {OFF})
        END
    END
END