# kinesis-speed-check

The container Kinesis runs on a supplier's machine to measure it before
anybody rents it: does the graphics card compute at the speed it is built
for and with the right answers, how fast are the disk and the internet line.
It takes about a minute.

The image is the official `python` slim image, pinned by digest, plus
`machine_check.py`. Nothing else is added: the program uses python's
standard library only, and talks to the GPU driver itself.

## The contract

Kinesis starts one container from this image, with every GPU of the machine,
and reads its log. It relies on what follows. A change to any of it is a
change to the readers too.

**Command:** `python3 /machine_check.py`, the image's entrypoint. A program
on the machine finds the container by it.

| Argument | What |
|---|---|
| `--no-card` | Leaves out the graphics card (`idle` and `gpu`). |
| `--no-line` | Leaves out the internet line (`line`). |
| `--run ID` | Puts `"run": "ID"` in every line. The log of one machine can hold the lines of earlier runs. |

**Output:** one JSON object a line for each part, printed as soon as it is
known, in this order. **A field may be added, never renamed.**

| `part` | `verdict` | Fields that are read |
|---|---|---|
| `idle` | | none: it waits, up to a minute, until no card is busy |
| `gpu` | `good`, `slow`, `busy`, `faulty`, `unknown` | `cards`, each with `name`, `percent` (of the speed the card is built for), `teraflops`, `memoryGBps`, `slotGBps` |
| `processor` | | `sha256MBps` |
| `disk` | `good`, `slow`, `faulty`, `unknown` | `readMBps`, `writeMBps` |
| `line` | `good`, `slow`, `unknown` | `downMBps`, `upMBps`, `delayMs` |
| `done` | | none: the last line, always |

`busy`: another program uses the card or most of its memory. `faulty`: wrong
answers. `unknown`: the part gave no result. The verdict is given here and
nowhere else.

A part that fails has an `error`, and the others go on: each runs in a
process of its own with a time limit. All of them together end within ten
minutes.

## Build

```
docker build -t kinesis-speed-check .
docker run --rm --gpus all kinesis-speed-check
```

The rules alone need no Docker: `python3 machine_check_test.py`.

`build.sh` makes what a machine loads. For each CPU type it builds the image,
saves it as a gzip archive that `docker load` reads, and runs the tests and
the program inside the image the archive gives:

| File | What |
|---|---|
| `kinesis-speed-check-<arch>.tar.gz` | The image for one CPU type, `amd64` or `arm64`. The archive names no tag: `docker load` prints the image's id. |
| `kinesis-speed-check-<arch>.tar.gz.checksum` | The archive's sha256. |

The workflow (`.github/workflows/build.yml`) runs `build.sh` for a release
tag only. A pull request and a push to main run nothing: run `./build.sh`
before a change is merged. No build has a GPU: run the image on a machine
with one before a release that changes the `gpu` part.

## Releases

A tag `v<version>` makes a release of that name with the four files. When a
test or the build fails, no release is made.

```
git tag v1.0.0 && git push origin v1.0.0
```

A release's files never change. A new image is a new tag.

## How a machine gets the image

It downloads the archive for its CPU type from the release, over https:

```
https://github.com/kinesis-network/kinesis-speed-check/releases/download/<tag>/kinesis-speed-check-<arch>.tar.gz
```

- There is no registry in between: many machines can share one internet
  address, and registries limit how often one address may pull.
- The node agent reads the `.checksum` file beside the archive first. It
  refuses an archive that does not match, and downloads nothing when it still
  has the image of that checksum.
- A new release reaches the machines when Kinesis's setting names its tag.

## A new python

Change the tag and the digest in the `Dockerfile`. The digest is the one of
the multi-arch index:

```
docker buildx imagetools inspect python:<tag>
```
