MACHINE
      equipments
SETS
    DoorState = {kOpen, kClosed};
    Direction = {kUp, kDown, kStopped};
    LedState = {ON, OFF, BLINK}
CONSTANTS
    kNLevels, kMaxDoorOpenTime, kMaxWeight, kMaxPassengers
PROPERTIES
    kNLevels : NAT &
    kNLevels = 5 &
    kMaxDoorOpenTime : NAT &
    // Represetns 120s
    kMaxDoorOpenTime = 4 &
    kMaxWeight : NAT &
    // Represents 450  
    kMaxWeight = 5 &
    kMaxPassengers : NAT &
    kMaxPassengers = 6
VARIABLES
    level,
    direction,
    door,
    door_open_time,
    door_blocked,
    weight,
    n_passengers,
    is_maintenance,
    maintenance_requested
INVARIANT
    level : 1..(kNLevels) &
    direction : Direction &
    door : DoorState &
    door_blocked: BOOL &
    door_open_time : NAT &
    door_open_time <= kMaxDoorOpenTime &
    weight : NAT &
    n_passengers : NAT &
    is_maintenance : BOOL &
    maintenance_requested: BOOL  &
    
    (is_maintenance = TRUE => direction = kStopped & door = kOpen) &
    (direction /= kStopped => door = kClosed) &
    (weight > kMaxWeight => (direction = kStopped & door = kOpen)) &
    (n_passengers > kMaxPassengers => (direction = kStopped & door = kOpen)) &
    (door_open_time > 0 => door = kOpen) &
    (door_blocked = TRUE => door = kOpen) &
    
     // saves many POs in controllers
    (door = kClosed => weight <= kMaxWeight & n_passengers <= kMaxPassengers & is_maintenance = FALSE)
INITIALISATION
    level := 1 ||
    direction := kStopped ||
    door := kClosed ||
    door_blocked := FALSE ||
    door_open_time := 0 ||
    weight := 0 ||
    n_passengers := 0 ||
    is_maintenance := FALSE ||
    maintenance_requested := FALSE
DEFINITIONS
    CAN_MOVE(dir) == (
        weight <= kMaxWeight &
        n_passengers <= kMaxPassengers &
        dir : Direction &
        (dir = direction or direction = kStopped) &
        door = kClosed &
        is_maintenance = FALSE &
        (dir = kUp or dir = kDown) &
        (dir = kUp => level /= kNLevels) &
        (dir = kDown => level /= 1))
OPERATIONS
    is <-- get_maintenance = 
    BEGIN
        is := is_maintenance
    END;
    
    
    Move(new_direction) =
    PRE
        new_direction: Direction &
        new_direction /= kStopped &
        CAN_MOVE(new_direction)
    THEN
        IF new_direction = kUp THEN
            level := level + 1 ||
            direction := new_direction
        ELSE
            level := level - 1 ||
            direction := new_direction
        END
    END;
    // DOOR
    Stop = BEGIN
        direction := kStopped
    END;
    
    OpenDoor =
    PRE
        direction = kStopped
    THEN
        door:= kOpen
    END;
    
    CloseDoor = PRE
        weight <= kMaxWeight &
        is_maintenance = FALSE &
        door_blocked = FALSE &
        n_passengers <= kMaxPassengers
    THEN
        door, door_open_time := kClosed, 0
     END;
    // Updates anything regarding timers.
    TickDoor = BEGIN
        IF door = kOpen THEN
           IF door_open_time + 1 < kMaxDoorOpenTime THEN
               door_open_time :=  door_open_time + 1
           ELSE
            door_open_time := kMaxDoorOpenTime
           END
        END
    END;
    
    AddPassenger(weighs) = 
    PRE
        direction = kStopped & 
        door = kOpen &
        weighs : NAT
    THEN
        weight := weight + weighs ||
        n_passengers := n_passengers + 1
    END;
    
    RemovePassenger(weighs) = 
    PRE
        direction = kStopped & 
        door = kOpen &
        weighs : NAT &
        weighs <= weight &
        n_passengers > 0
    THEN
        weight := weight - weighs ||
        n_passengers := n_passengers - 1
    END;
    
    BlockDoor = 
    PRE
        door = kOpen & door_blocked = FALSE
    THEN
        door_blocked := TRUE
    END;
    
    UnblockDoor = 
    PRE
        door = kOpen &
        door_blocked = TRUE
    THEN
        door_blocked := FALSE
    END;
        
    //MAINTENANCE
    EnableMaintenance = 
    PRE
        direction = kStopped  &
        door = kOpen
    THEN
        is_maintenance := TRUE
    END;
     
     DisableMaintenance = 
     PRE 
        is_maintenance = TRUE &
        direction = kStopped
     THEN 
         is_maintenance := FALSE
     END;
    
    ToggleMaintenanceKey = BEGIN
        maintenance_requested := bool(maintenance_requested = FALSE)
    END
END