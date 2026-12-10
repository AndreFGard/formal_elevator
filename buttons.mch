MACHINE
    buttons
SEES
    equipments, core
DEFINITIONS
    next_press_time == (
        press_time <+
        { btn, new_time | btn : pressed_buttons & new_time : NATURAL & new_time = press_time(btn) + 1 }
    );

    /* requests whose button reached 3 seconds */
    expired_internal == (
        { lvl | lvl : requests & (INTERNAL |-> lvl) : pressed_buttons & press_time(INTERNAL |-> lvl) + 1 = 3 }
    );
    expired_up == (
        { lvl | lvl : up_requests & (UP |-> lvl) : pressed_buttons & press_time(UP |-> lvl) + 1 = 3 }
    );
    expired_down == (
        { lvl | lvl : down_requests & (DOWN |-> lvl) : pressed_buttons & press_time(DOWN |-> lvl) + 1 = 3 }
    );

    next_blink_time == (
        blink_time <+
        { btn, new_time | btn : valid_buttons & leds(btn) = BLINK & new_time : NATURAL & new_time = blink_time(btn) + 1 }
    );

    finished_blinking == (
        { btn | btn : valid_buttons & leds(btn) = BLINK & blink_time(btn) + 1 >= 2 }
    );

    /* every pending request as a (button type, level) pair */
    pending_requests == (
        ({INTERNAL} * requests) \/
        ({UP} * up_requests) \/
        ({DOWN} * down_requests)
    )

SETS
    ButtonType = {INTERNAL, UP, DOWN}
ABSTRACT_CONSTANTS
    valid_buttons
PROPERTIES
    valid_buttons = ({INTERNAL} * (1..kNLevels)) \/ 
                    ({UP} * (1..kNLevels-1)) \/ 
                    ({DOWN} * (2..kNLevels))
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
ASSERTIONS
    // Saves many POs.
    !nn.(nn : 1..kNLevels => (INTERNAL |-> nn) : valid_buttons);
    !nn.(nn : 1..(kNLevels-1) => (UP |-> nn) : valid_buttons);
    !nn.(nn : 2..kNLevels => (DOWN |-> nn) : valid_buttons)
INITIALISATION
    requests := {} ||
    up_requests := {} ||
    down_requests := {} ||
    press_time := %bb.(bb : valid_buttons | 0) ||
    leds := %bb.(bb : valid_buttons | OFF) ||
    pressed_buttons := {} ||
    blink_time := %bb.(bb : valid_buttons | 0)
OPERATIONS
    res <-- GetRequest(num) = PRE
        num : 1..kNLevels
    THEN
        res := bool(num : requests)
    END;

    res <-- GetUpRequest(num) = PRE
        num : 1..(kNLevels-1)
    THEN
        res := bool(num : up_requests)
    END;

    res <-- GetDownRequest(num) = PRE
        num : 2..kNLevels
    THEN
        res := bool(num : down_requests)
    END;

    tick_buttons =
    BEGIN
        press_time := next_press_time <+ 
                      (({INTERNAL} * expired_internal) * {0}) <+ 
                      (({UP} * expired_up) * {0}) <+ 
                      (({DOWN} * expired_down) * {0}) ||
        up_requests := up_requests - expired_up ||
        down_requests := down_requests - expired_down ||
    
        IF expired_internal /= {} THEN
            IF requests - expired_internal /= {} THEN
                requests := requests - expired_internal ||
                leds := leds <+ ((finished_blinking /\ pending_requests) * {ON}) <+ ((finished_blinking - pending_requests) * {OFF}) <+
                        (({UP} * expired_up) * {OFF}) <+ 
                        (({DOWN} * expired_down) * {OFF}) <+ 
                        (({INTERNAL} * expired_internal) * {OFF}) ||
                blink_time := next_blink_time <+ (finished_blinking * {0})
            ELSE

                ANY chosen WHERE
                    chosen : expired_internal
                THEN
            
                    requests := requests - (expired_internal - {chosen}) ||
            
                    leds := leds <+ 
                            ((finished_blinking /\ pending_requests) * {ON}) <+
                            ((finished_blinking - pending_requests) * {OFF}) <+
                            (({UP} * expired_up) * {OFF}) <+
                            (({DOWN} * expired_down) * {OFF}) <+
                            (({INTERNAL} * (expired_internal - {chosen})) * {OFF}) <+
                            (({INTERNAL} * {chosen}) * {BLINK}) ||
            
                    blink_time := next_blink_time <+
                                  (finished_blinking * {0}) <+
                                  (({INTERNAL} * {chosen}) * {0})
            
                END
            
            END
        ELSE
            leds := leds <+ ((finished_blinking /\ pending_requests) * {ON}) <+ ((finished_blinking - pending_requests) * {OFF}) <+
                    (({UP} * expired_up) * {OFF}) <+ 
                    (({DOWN} * expired_down) * {OFF}) ||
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
        press_time := %bb.(bb : valid_buttons | 0) ||
        leds := %bb.(bb : valid_buttons | OFF) ||
        pressed_buttons := {} ||
        blink_time := %bb.(bb : valid_buttons | 0)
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