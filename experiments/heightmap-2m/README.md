# Resident heightfield experiment

H2 starts at PR #5 (34718723955d2e0590358758b1278b694764690b). The checked-in HEIGHT.BIN contains 513 by 513 little-endian floats in metres, row-major from (-512,-512), columns east (+X), rows +Z. See [the verified manifest](inputs/map.json). To repeat extraction use Python 3.14 with NumPy and run `py -3.14 extract.py PATH_TO_STAGE4_INPUTS.tar.xz`. The pinned archive is in experiments/terrain-dvd/stage4/fixtures at 11db1fc65fd18f7ae529dd27fbc3a1230e95a95a. Extraction checks all samples against the text and the five orientation anchors.
