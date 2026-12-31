#!/bin/sh
# Builds the image for each platform, saves it as an archive that
# `docker load` reads, runs the tests and the program inside the image the
# archive gives, and writes the archive's checksum.
#
# The archive names no tag: a tag in it would go onto the machine's Docker
# with the load, in place of whatever image had that name there.
#
# The workflow runs this. So can a person, with Docker, buildx with a builder
# of the docker-container kind (`docker buildx create --use`), and QEMU for
# a platform that is not the machine's own.
#
# Usage: ./build.sh [arch ...]    arch: amd64, arm64. Default: both.
set -eu
[ $# -gt 0 ] || set -- amd64 arm64
for arch in "$@"; do
	name="kinesis-speed-check-$arch"
	docker buildx build --platform "linux/$arch" \
		--output "type=docker,dest=$name.tar" .
	# gzip: every Docker loads it as it is.
	gzip -9 -n -f "$name.tar"

	image="$(docker load -i "$name.tar.gz" |
		sed -n 's/^Loaded image\( ID\)\{0,1\}: //p' | head -n 1)"
	[ -n "$image" ] || { echo "the load named no image" >&2; exit 1; }

	# The rules, against the program the image has.
	docker run --rm --platform "linux/$arch" \
		-v "$PWD/machine_check_test.py:/machine_check_test.py:ro" \
		--entrypoint python3 "$image" /machine_check_test.py

	# The program as a machine runs it. Without the card, which a builder has
	# not, and the line, which fails with somebody else's site. "unknown" is
	# what a verdict says when a part names its numbers differently.
	said="$(docker run --rm --platform "linux/$arch" "$image" --no-card --no-line)"
	echo "$said"
	[ "$(echo "$said" | tail -n 1)" = '{"part": "done"}' ]
	if echo "$said" | grep -e '"error"' -e '"unknown"' > /dev/null; then
		echo "a part gave no result" >&2
		exit 1
	fi

	sha256sum "$name.tar.gz" > "$name.tar.gz.checksum"
done
ls -l kinesis-speed-check-*
