# Builds build/libelevator.so from the Atelier B C in src/ (see copy_files.py).
# -Dstatic= makes the machines' private variables visible, so the GUI can read them
# (the generated code has no getters for the visors / button LEDs).
CC     ?= gcc
CFLAGS += -O2 -fPIC -Wall -Wno-unused-variable -Dstatic= -Isrc -Ibuild -include prelude.h
OBJS   := $(patsubst src/%.c,build/%.o,$(wildcard src/*_i.c))

build/libelevator.so: $(OBJS)
	$(CC) -shared $^ -o $@

build/%.o: src/%.c prelude.h build/constants.h
	$(CC) $(CFLAGS) -c $< -o $@

# the k* constants only exist as #defines inside equipments_i.c; the other units need them too
build/constants.h: src/equipments_i.c
	mkdir -p build
	grep '^#define equipments__k' $< > $@

clean:
	rm -f build/*
