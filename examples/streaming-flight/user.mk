# The disc exporter aliases these binary files and writes the paths in TYRAFS.MAP.
FLIGHT_FILES := $(notdir $(wildcard res/flight/*.bin))
resources: $(addprefix $(TARGETDIR)/flight/,$(FLIGHT_FILES))

$(TARGETDIR)/flight/%.bin: res/flight/%.bin
	@mkdir -p $(@D)
	cp $< $@

LINKFLAGS += -Wl,--wrap=CreateThread,--wrap=DeleteThread
