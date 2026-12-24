#!/bin/bash
# Build the relay chain for OMNeT++. OMNeT++, INET and FLoRa must be built already, in release mode.
# Usage: OMNETPP=... INET=... FLORA=... simulation/omnetpp/build.sh BUILD_DIR
set -euo pipefail
source_dir=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1" && cd "$1"
build_dir=$PWD
export PATH=$OMNETPP/bin:$PATH

cp "$source_dir"/relay_chain.cc .
opp_makemake -f --deep -O out -o relay-chain -I"$INET/src" -I"$FLORA/src" \
    -L"$INET/src" -L"$FLORA/src" -lINET -lflora -DINET_IMPORT
make MODE=release

cat > run <<END
#!/bin/bash
export LD_LIBRARY_PATH=$OMNETPP/lib:$INET/src:$FLORA/src
exec $build_dir/relay-chain -n $source_dir:$INET/src:$FLORA/src "\$@"
END
chmod +x run
echo "$(cat "$OMNETPP/Version"), inet $(git -C "$INET" describe --tags), $(cat "$FLORA/Version")" > VERSION
