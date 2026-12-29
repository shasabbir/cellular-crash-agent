#!/usr/bin/env bash
set -euo pipefail

project=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
source_dir=${NS3_DIR:-"$HOME/.local/share/cellular-crash-agent/ns-3.49"}
# Keep WSL's Windows mount paths out of CMake's tool and dependency search.
export PATH="/usr/local/bin:$(getconf PATH)"
compiler=${STUDY_CXX:-g++-14}
ns_revision=418210e8914e9f6bcb5cddbcc94a2cecb7853b68
nr_revision=54a4bfa15f39da749151132b42d8c5e13a776211
nr_dir="$source_dir/contrib/nr"
nr_patch="$project/study/patches/5g-lena-stale-downlink-teid.patch"
nr_x2_patch="$project/study/patches/5g-lena-x2-packet-ownership.patch"
nr_srs_patch="$project/study/patches/5g-lena-half-duplex-window-overlap.patch"
ns_patch="$project/study/patches/ns3-p2p-packet-ownership.patch"
wire_patch="$project/study/patches/ns3-network-order-stores.patch"

if [[ ! -d "$source_dir/.git" ]]; then
    mkdir -p "$(dirname "$source_dir")"
    git clone --depth 1 --branch ns-3.49 https://github.com/nsnam/ns-3-dev-git.git "$source_dir"
fi
if [[ ! -d "$nr_dir/.git" ]]; then
    git clone --depth 1 --branch v5.3 https://gitlab.com/cttc-lena/nr.git "$nr_dir"
fi
[[ "$(git -C "$source_dir" rev-parse HEAD)" == "$ns_revision" ]]
[[ "$(git -C "$nr_dir" rev-parse HEAD)" == "$nr_revision" ]]
if git -C "$source_dir" diff --quiet HEAD -- src/point-to-point/model/point-to-point-net-device.cc; then
    tr -d '\r' < "$ns_patch" | git -C "$source_dir" apply -
fi
if git -C "$source_dir" diff --quiet HEAD -- src/network/model/buffer.h; then
    tr -d '\r' < "$wire_patch" | git -C "$source_dir" apply -
fi
git -C "$source_dir" -c diff.context=3 diff --no-ext-diff --no-color --full-index HEAD -- . |
    cmp -s - <(cat "$wire_patch" "$ns_patch" | tr -d '\r') || {
        echo "ns-3 source differs from the pinned release plus the study patches" >&2
        exit 1
    }
if git -C "$nr_dir" diff --quiet HEAD -- model/nr-epc-sgw-application.cc; then
    tr -d '\r' < "$nr_patch" | git -C "$nr_dir" apply -
fi
if git -C "$nr_dir" diff --quiet HEAD -- model/nr-epc-x2.cc; then
    tr -d '\r' < "$nr_x2_patch" | git -C "$nr_dir" apply -
fi
if git -C "$nr_dir" diff --quiet HEAD -- model/nr-spectrum-phy.cc; then
    tr -d '\r' < "$nr_srs_patch" | git -C "$nr_dir" apply -
fi
git -C "$nr_dir" -c diff.context=3 diff --no-ext-diff --no-color --full-index HEAD -- . |
    cmp -s - <(cat "$nr_patch" "$nr_x2_patch" "$nr_srs_patch" | tr -d '\r') || {
        echo "5G-LENA source differs from the pinned release plus the study patches" >&2
        exit 1
    }

cd "$source_dir"
mkdir -p "$project/.work"
cp "$project/study/disaster-study.cc" scratch/cellular-disaster-study.cc
# Only configure and compile. Neither the runner nor any ns-3 test is invoked.
cmake -G Ninja -S . -B cmake-study -DCMAKE_CXX_COMPILER="$(command -v "$compiler")" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE='-O1 -DNDEBUG' \
    -DNS3_ASSERT=ON -DNS3_LOG=ON -DNS3_WARNINGS_AS_ERRORS=OFF \
    -DNS3_EXAMPLES=OFF -DNS3_TESTS=OFF -DNS3_ENABLED_MODULES=nr
cmake --build cmake-study --target scratch_cellular-disaster-study --parallel "${BUILD_JOBS:-8}"
mapfile -t executables < <(find build/scratch -maxdepth 1 -type f -executable -name '*cellular-disaster-study*')
[[ "${#executables[@]}" == 1 ]]
realpath "${executables[0]}" > "$project/.work/simulator-path"
{
    printf 'ns-3 %s\n5G-LENA %s\n' "$ns_revision" "$nr_revision"
    printf 'ns-3 P2P packet ownership patch SHA-256 %s\n' "$(tr -d '\r' < "$ns_patch" | sha256sum | cut -d ' ' -f 1)"
    printf 'ns-3 network-order stores patch SHA-256 %s\n' "$(tr -d '\r' < "$wire_patch" | sha256sum | cut -d ' ' -f 1)"
    printf '5G-LENA stale downlink TEID patch SHA-256 %s\n' "$(tr -d '\r' < "$nr_patch" | sha256sum | cut -d ' ' -f 1)"
    printf '5G-LENA X2 packet ownership patch SHA-256 %s\n' "$(tr -d '\r' < "$nr_x2_patch" | sha256sum | cut -d ' ' -f 1)"
    printf '5G-LENA half-duplex overlap patch SHA-256 %s\n' "$(tr -d '\r' < "$nr_srs_patch" | sha256sum | cut -d ' ' -f 1)"
    printf 'Study adapter SHA-256 %s\n' "$(sha256sum "$project/study/disaster-study.cc" | cut -d ' ' -f 1)"
    printf 'Simulator binary SHA-256 %s\n' "$(sha256sum "${executables[0]}" | cut -d ' ' -f 1)"
    printf '5G-LENA shared library SHA-256 %s\n' "$(sha256sum "$(find build/lib -name 'libns3.*-nr.so')" | cut -d ' ' -f 1)"
    uname -a
    "$compiler" --version
    cmake --version
    python3 --version
} > "$project/.work/simulator-build.txt"
