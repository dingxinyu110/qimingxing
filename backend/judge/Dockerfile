FROM gcc:13-bookworm
RUN useradd --create-home --uid 10001 judge
WORKDIR /tmp/judge
USER judge
# Runtime invocation must add: --network=none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m --pids-limit=64 --memory=512m --cpus=1
