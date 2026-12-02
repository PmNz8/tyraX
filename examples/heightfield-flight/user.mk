# Stage both runtime raster assets for F5 and command-line builds.
FLIGHT_ASSETS := field.bin bounds.bin
resources: $(addprefix $(TARGETDIR)/heightflight/,$(FLIGHT_ASSETS))

$(TARGETDIR)/heightflight/%.bin: res/heightflight/%.bin
	@mkdir -p $(@D)
	cp $< $@
