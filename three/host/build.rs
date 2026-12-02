use std::env;
use std::path::PathBuf;
use std::process::Command;

fn main() {
    let manifest_dir = PathBuf::from(env::var("CARGO_MANIFEST_DIR").expect("CARGO_MANIFEST_DIR"));
    let out_dir = PathBuf::from(env::var("OUT_DIR").expect("OUT_DIR"));
    let frameworks_dir = manifest_dir.join("frameworks");
    let native_dir = manifest_dir.join("native");
    let src_m = native_dir.join("syphon_bridge.m");
    let src_h = native_dir.join("syphon_bridge.h");
    let obj = out_dir.join("syphon_bridge.o");
    let lib = out_dir.join("libsyphon_bridge.a");

    println!("cargo:rerun-if-changed={}", src_m.display());
    println!("cargo:rerun-if-changed={}", src_h.display());

    let status = Command::new("clang")
        .args([
            "-ObjC",
            "-fobjc-arc",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Wno-unused-parameter",
            "-F",
        ])
        .arg(&frameworks_dir)
        .arg("-I")
        .arg(&native_dir)
        .arg("-c")
        .arg(&src_m)
        .arg("-o")
        .arg(&obj)
        .status()
        .expect("failed to invoke clang");
    assert!(status.success(), "clang failed compiling syphon_bridge.m");

    let status = Command::new("ar")
        .args(["rcs"])
        .arg(&lib)
        .arg(&obj)
        .status()
        .expect("failed to invoke ar");
    assert!(status.success(), "ar failed archiving libsyphon_bridge.a");

    println!("cargo:rustc-link-search=native={}", out_dir.display());
    println!("cargo:rustc-link-lib=static=syphon_bridge");
    println!(
        "cargo:rustc-link-search=framework={}",
        frameworks_dir.display()
    );
    println!("cargo:rustc-link-lib=framework=Syphon");
    for fw in [
        "Metal",
        "Foundation",
        "AppKit",
        "QuartzCore",
        "IOSurface",
        "CoreMedia",
        "CoreVideo",
        "CoreGraphics",
        "ScreenCaptureKit",
    ] {
        println!("cargo:rustc-link-lib=framework={fw}");
    }
    println!(
        "cargo:rustc-link-arg=-Wl,-rpath,{}",
        frameworks_dir.display()
    );
    println!("cargo:rustc-link-arg=-Wl,-rpath,@executable_path/../Frameworks");

    tauri_build::build();
}
