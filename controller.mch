MACHINE
    controller
SEES core
EXTENDS equipments, buttons, objectives
/*
PROMOTES
      press_level, press_up, press_down,
      BlockDoor,ToggleMaintenanceKey,RemovePassenger,AddPassenger,
      release_level, release_up, release_down, tick_buttons
*/
SETS
    MainState = {kNoObjective, kMaintenance, kWorking,kClosing,kOpening}
VARIABLES
    broader_direction,    
    state
INVARIANT
    broader_direction : Direction &
    state: MainState
INITIALISATION
    broader_direction := kStopped ||
    state := kNoObjective 
DEFINITIONS
    
// only algorithm-related invariants, because the others are already in equipemnts
CAN_MOVE_CONT(new_dir) == (
    new_dir: Direction & 
    (new_dir = direction or direction = kStopped) & 
    (new_dir = kUp or new_dir = kDown) &
    (new_dir = kUp => level /= kNLevels) &
    (new_dir = kDown => level /= 1)
);

ALL_OBJECTIVES == (requests \/ up_requests \/ down_requests);

//TODO we can idempotently filter for >= level and save a PO.
GET_OBJECTIVES_UP == (
    {lvr | lvr : requests  & lvr >= level}  \/ {lvu | lvu : up_requests  & lvu >= level} 
    // If theres a down request above all other requests, the elevator will never be above it 
    // to catch it on the way down, so I must go up towards it.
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

// this is trivially idemptotent, but saves a po
HAS_OBJECTIVE_ABOVE_UP == ({lva | lva : GET_OBJECTIVES_UP & lva > level} /= {});
HAS_OBJECTIVE_BELOW_DOWN == ({lvb | lvb : GET_OBJECTIVES_DOWN & lvb < level} /= {});

NEEDS_MOVE_UP == (broader_direction = kUp & level < kNLevels & HAS_OBJECTIVE_ABOVE_UP);
NEEDS_MOVE_DOWN == (broader_direction = kDown & level > 1 & HAS_OBJECTIVE_BELOW_DOWN);
   
CAN_CLOSE == ( (direction = kStopped &
    door = kOpen &
    door_blocked = FALSE &
    is_maintenance = FALSE &
    weight <= kMaxWeight &
    n_passengers <= kMaxPassengers));

FINISHED_DOWNWARDS_BUT_HAS_UPWARDS == (broader_direction /= kUp & not (HAS_OBJECTIVE_DOWN) & HAS_OBJECTIVE_UP & door = kClosed);

FINISHED_UPWARDS_BUT_HAS_DOWNWARDS == (broader_direction /= kDown & not ( HAS_OBJECTIVE_UP) & HAS_OBJECTIVE_DOWN & door = kClosed)
OPERATIONS

button_open =
    PRE
        direction = kStopped &
        is_maintenance = FALSE &
        door = kClosed &
        state /= kOpening
    THEN
        OpenDoor ||
        state := kClosing
    END;

button_close =
    PRE
        direction = kStopped &
        is_maintenance = FALSE &
        door = kOpen
    THEN
        IF CAN_CLOSE THEN
            CloseDoor ||
            state := kNoObjective
        END
    END;

Opening = 
PRE 
    direction = kStopped &
    door = kClosed &
    is_maintenance = FALSE &
    state = kOpening 
THEN
    OpenDoor ||

    IF broader_direction = kUp & level : down_requests & (GET_OBJECTIVES_UP - {level} = {})  THEN
        reach_floor(level, kDown) ||
        broader_direction := kDown

    ELSIF broader_direction = kDown & level : up_requests & (GET_OBJECTIVES_DOWN - {level} = {}) THEN
        reach_floor(level, kUp) ||
        broader_direction := kUp

    ELSE
        reach_floor(level, broader_direction)
    END ||
    
    IF maintenance_requested = TRUE THEN
        state := kMaintenance
    ELSE
        state := kClosing
    END
END;

Maintenance = 
PRE
    direction = kStopped &
    door = kOpen &
    state = kMaintenance
THEN
    IF is_maintenance = FALSE THEN 
        EnableMaintenance ||
        clear_all
    ELSIF maintenance_requested = FALSE THEN
        state:= kClosing ||
        DisableMaintenance
    END
END;

Closing = 
PRE 
    door = kOpen &
    direction = kStopped &
    state = kClosing
THEN
    IF maintenance_requested = TRUE THEN
        EnableMaintenance ||
        clear_all ||
        state := kMaintenance
    ELSIF CAN_CLOSE THEN
        CloseDoor ||
        state :=kNoObjective  
    ELSE
        TickDoor
    END
END;

// Stops at the nearest objective in the direction, Stop and move to NoObjective if has nowhere to go.
Working = 
PRE
    state = kWorking &
    door = kClosed &
    broader_direction /= kStopped &
    is_maintenance = FALSE & 
    (direction = kUp => broader_direction = kUp) & 
    (direction = kDown => broader_direction = kDown) &
    weight <= kMaxWeight & 
    n_passengers <= kMaxPassengers &

    (not(HAS_OBJECTIVE_AT_LEVEL_UP) & NEEDS_MOVE_UP => CAN_MOVE_CONT(kUp)) &
    (not(HAS_OBJECTIVE_AT_LEVEL_DOWN) & NEEDS_MOVE_DOWN => CAN_MOVE_CONT(kDown))
THEN
    IF maintenance_requested = TRUE THEN
        state := kOpening ||
        Stop
    ELSIF broader_direction = kUp & HAS_OBJECTIVE_AT_LEVEL_UP THEN
         Stop ||
         state := kOpening
    ELSIF broader_direction = kDown & HAS_OBJECTIVE_AT_LEVEL_DOWN THEN
        Stop ||
        state := kOpening
    ELSIF NEEDS_MOVE_UP THEN
        Move(broader_direction)
    ELSIF NEEDS_MOVE_DOWN THEN
        Move(broader_direction)
    ELSE
        Stop ||
        broader_direction := kStopped ||
        state := kNoObjective
    END
END;


NoObjective = 
PRE
    direction = kStopped  &
    state = kNoObjective &
    is_maintenance = FALSE &
    door = kClosed
THEN
   // elevator stopped and wants maintenance
   IF maintenance_requested = TRUE & door = kClosed THEN
       state := kOpening
   // is idle and twwo concurrent requests
   ELSIF  HAS_OBJECTIVE_UP & HAS_OBJECTIVE_DOWN & broader_direction = kStopped  & door = kClosed THEN
   
           LET closest_up,closest_down BE 
               closest_up = min(GET_OBJECTIVES_UP) - level &
               closest_down = level - max(GET_OBJECTIVES_DOWN)
           IN 
               IF closest_up < closest_down THEN
                   broader_direction := kUp
               ELSE
                   broader_direction := kDown
               END ||
               state := kWorking
           END

   // continue up
   ELSIF HAS_OBJECTIVE_UP & broader_direction /= kDown & door = kClosed THEN 
       state := kWorking ||
       broader_direction := kUp
   // continue down
   ELSIF HAS_OBJECTIVE_DOWN & broader_direction /= kUp & door = kClosed THEN 
       state := kWorking ||
       broader_direction := kDown  
  ELSIF FINISHED_UPWARDS_BUT_HAS_DOWNWARDS THEN
       broader_direction:= kDown ||
       state := kWorking
  ELSIF FINISHED_DOWNWARDS_BUT_HAS_UPWARDS THEN
       broader_direction:= kUp ||
       state := kWorking
  ELSIF CAN_CLOSE & ( HAS_OBJECTIVE_UP or HAS_OBJECTIVE_DOWN) THEN
       state := kClosing
    //nothing to do.
  ELSIF door = kClosed THEN
      ASSERT  (broader_direction = kUp => not (HAS_OBJECTIVE_UP)) &  (broader_direction = kDown => not (HAS_OBJECTIVE_DOWN)) THEN
           broader_direction := kStopped
      END
  END
END;

res <-- GetState = BEGIN res := state END;
res <-- GetBroaderDirection = BEGIN res := broader_direction END
END