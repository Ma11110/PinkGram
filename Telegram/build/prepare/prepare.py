cargo add --path ../tinylid --features c-api
    cargo add --path ../tmath/ffi
    cargo add --path ../tmarkdown/ffi
    buildOneArch() {
        cargo rustc --lib --release \\
            --crate-type staticlib --crate-type cdylib \\
            --target $1 \\
            --config "profile.release.opt-level='z'" \\
            --config "profile.release.lto='thin'" \\
            --config "profile.release.codegen-units=1" \\
            --config "profile.release.panic='unwind'" \\
            --config "profile.release.package.tlottie.opt-level=3" \\
            --config "profile.release.package.tinyasr.opt-level=3" \\
            --config "profile.release.package.tinylid.opt-level=3" \\
            --config "profile.release.package.tmath.opt-level=3" \\
            --config "profile.release.package.tmarkdown.opt-level=3" \\
            --config "profile.release.build-override.strip=false" \\
            -- --print native-static-libs
    }
    buildOneArch aarch64-apple-darwin
    buildOneArch x86_64-apple-darwin
    mkdir -p $USED_PREFIX/lib $USED_PREFIX/include/tlottie $USED_PREFIX/include/wallet_engine $USED_PREFIX/include/tinyasr $USED_PREFIX/include/tinylid $USED_PREFIX/include/tmath $USED_PREFIX/include/tmarkdown $USED_PREFIX/src/wallet_engine
    lipo -create target/aarch64-apple-darwin/release/libtdesktop_rust.a target/x86_64-apple-darwin/release/libtdesktop_rust.a -output $USED_PREFIX/lib/libtdesktop_rust.a
    cp ../tlottie/include/tlottie.h $USED_PREFIX/include/tlottie/tlottie.h
    cp ../tinyasr/include/tinyasr.h $USED_PREFIX/include/tinyasr/tinyasr.h
    cp ../tinylid/include/tinylid.h $USED_PREFIX/include/tinylid/tinylid.h
    cp ../tmath/include/tmath.h $USED_PREFIX/include/tmath/
    cp -R ../tmath/replay/. $USED_PREFIX/include/tmath/
    cp ../tmarkdown/include/tmarkdown.h $USED_PREFIX/include/tmarkdown/
    cargo run --manifest-path ../wallet-engine/bindgen/cpp/bindgen/Cargo.toml --locked -- \\
        --library --out-dir $USED_PREFIX/include/wallet_engine \\
        target/aarch64-apple-darwin/release/libtdesktop_rust.dylib
    mv $USED_PREFIX/include/wallet_engine/wallet_engine.cpp $USED_PREFIX/src/wallet_engine/wallet_engine.cpp
""")

if win:
    currentCodePage = subprocess.run('chcp', capture_output=True, shell=True, text=True, env=modifiedEnv).stdout.strip().split()[-1]
    subprocess.run('chcp 65001 > nul', shell=True, env=modifiedEnv)
    runStages()
    subprocess.run('chcp ' + currentCodePage + ' > nul', shell=True, env=modifiedEnv)
else:
    runStages()
