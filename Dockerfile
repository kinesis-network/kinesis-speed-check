# The container that measures a supplier's machine (README.md).
#
# python 3.13.18 on Debian, by the digest of its multi-arch index: linux/amd64
# and linux/arm64 are in it. It has to be a glibc image: the GPU driver's
# libraries, which the NVIDIA runtime puts in the container, need it.
FROM python:3.13.18-slim-trixie@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f

COPY --chmod=0444 machine_check.py /machine_check.py

# The path is part of the contract: a program on the machine finds the
# container by this command.
ENTRYPOINT ["python3", "/machine_check.py"]
