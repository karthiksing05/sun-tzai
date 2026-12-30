set -eu
umask 077
cd "$HOME"
mkdir -p counsel
cd counsel
if ! test -s cpu/llama-server; then
 curl --retry 2 -fsSL 'https://github.com/ggml-org/llama.cpp/releases/download/b13792/llama-b13792-bin-ubuntu-x64.tar.gz' -o runtime.tgz
 echo '7529fb6e7737c5cabea88703ca02d604482d3557c81c079ae6a5c9054fac32b5  runtime.tgz' | sha256sum -c -
 mkdir -p cpu
 tar -xzf runtime.tgz -C cpu --strip-components=1
 rm runtime.tgz
fi
if ! test -e cpu/libgomp.so.1; then
 sudo apt-get -qq update
 apt-get download libgomp1
 dpkg-deb -x libgomp1*.deb gomp
 cp -L gomp/usr/lib/x86_64-linux-gnu/libgomp.so.1 cpu/
fi
LD_LIBRARY_PATH=cpu cpu/llama-server --version
if ! test -s gemma.gguf; then
 curl -C - --max-time 820 --retry 1 -fsSL 'https://huggingface.co/unsloth/gemma-4-E4B-it-GGUF/resolve/bfc15c382204943c3a8fff0c750b94ae2364d7a3/gemma-4-E4B-it-Q4_K_M.gguf' -o downloading.gguf
 echo '85a896a047553e842f25297ee5b031d64ff30147d9c4af17b1e4b394cd1fab87  downloading.gguf' | sha256sum -c -
 mv downloading.gguf gemma.gguf
fi
du -sh .
