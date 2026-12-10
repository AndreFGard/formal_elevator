MACHINE
    objectives
SEES
    equipments, buttons, core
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
    END

END
