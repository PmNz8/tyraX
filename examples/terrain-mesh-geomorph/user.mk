# The generated project stages the authored mesh and its VU1 morph targets.
resources: $(TARGETDIR)/terrain.bin $(TARGETDIR)/morph.bin

$(TARGETDIR)/%.bin: res/%.bin | directories
	cp $< $@
