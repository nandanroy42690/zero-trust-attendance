
CC = gcc

CFLAGS = -O2 -Wall -Wextra -Wpedantic -std=c11
CPPFLAGS = -Iinclude -DATTENDANCE_BUILD
LDLIBS = -lcrypto

BUILD = build

ifeq ($(OS),Windows_NT)
    LIB = $(BUILD)/attendance_security.dll
    TEST = $(BUILD)/test_security.exe
    SHARED_FLAGS = -shared
    RUN_TEST = ./$(TEST)
    CLEAN_CMD = rm -rf $(BUILD)
else
    LIB = $(BUILD)/libattendance.so
    TEST = $(BUILD)/test_security
    SHARED_FLAGS = -fPIC -shared
    RUN_TEST = ./$(TEST)
    CLEAN_CMD = rm -rf $(BUILD)
endif

.PHONY: all test clean

all: $(LIB)

$(BUILD):
	mkdir -p $(BUILD)

$(LIB): src/attendance_security.c include/attendance_security.h | $(BUILD)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SHARED_FLAGS) -o $@ src/attendance_security.c $(LDLIBS)

$(TEST): tests/test_security.c src/attendance_security.c include/attendance_security.h | $(BUILD)
	$(CC) $(CPPFLAGS) $(CFLAGS) -o $@ tests/test_security.c src/attendance_security.c $(LDLIBS)

test: $(TEST)
	$(RUN_TEST)

clean:
	$(CLEAN_CMD)
