use std::borrow::Cow;
use std::path::{Component, Path, PathBuf};
use tauri::utils::assets::{AssetKey, AssetsIter, CspHash};

pub struct DirAssets {
    root: PathBuf,
}

impl DirAssets {
    pub fn new(root: PathBuf) -> Self {
        Self { root }
    }
}

impl<R: tauri::Runtime> tauri::Assets<R> for DirAssets {
    fn get(&self, key: &AssetKey) -> Option<Cow<'_, [u8]>> {
        let (path, _) = resolve_asset(&self.root, key.as_ref()).ok()?;
        std::fs::read(path).ok().map(Cow::Owned)
    }

    fn iter(&self) -> Box<AssetsIter<'_>> {
        Box::new(std::iter::empty())
    }

    fn csp_hashes(&self, _html_path: &AssetKey) -> Box<dyn Iterator<Item = CspHash<'_>> + '_> {
        Box::new(std::iter::empty())
    }
}

pub fn validate_scene_dir(dir: &Path) -> Result<PathBuf, String> {
    if !dir.exists() {
        return Err(format!("--scene path '{}' does not exist", dir.display()));
    }
    if !dir.is_dir() {
        return Err(format!(
            "--scene path '{}' is not a directory",
            dir.display()
        ));
    }
    let canonical = std::fs::canonicalize(dir)
        .map_err(|e| format!("failed to resolve --scene '{}': {e}", dir.display()))?;
    let index = canonical.join("index.html");
    if !index.is_file() {
        return Err(format!(
            "--scene directory '{}' must contain index.html",
            canonical.display()
        ));
    }
    Ok(canonical)
}

fn percent_decode(input: &str) -> String {
    let bytes = input.as_bytes();
    let mut out = Vec::with_capacity(bytes.len());
    let mut i = 0;
    while i < bytes.len() {
        if bytes[i] == b'%' && i + 2 < bytes.len() {
            if let (Some(hi), Some(lo)) = (hex_val(bytes[i + 1]), hex_val(bytes[i + 2])) {
                out.push((hi << 4) | lo);
                i += 3;
                continue;
            }
        }
        out.push(bytes[i]);
        i += 1;
    }
    String::from_utf8_lossy(&out).into_owned()
}

fn hex_val(b: u8) -> Option<u8> {
    match b {
        b'0'..=b'9' => Some(b - b'0'),
        b'a'..=b'f' => Some(b - b'a' + 10),
        b'A'..=b'F' => Some(b - b'A' + 10),
        _ => None,
    }
}

pub fn mime_for_path(path: &Path) -> &'static str {
    match path
        .extension()
        .and_then(|e| e.to_str())
        .map(|s| s.to_ascii_lowercase())
        .as_deref()
    {
        Some("html") | Some("htm") => "text/html; charset=utf-8",
        Some("js") | Some("mjs") => "application/javascript; charset=utf-8",
        Some("css") => "text/css; charset=utf-8",
        Some("json") => "application/json; charset=utf-8",
        Some("wasm") => "application/wasm",
        Some("png") => "image/png",
        Some("jpg") | Some("jpeg") => "image/jpeg",
        Some("webp") => "image/webp",
        Some("svg") => "image/svg+xml",
        Some("glb") => "model/gltf-binary",
        Some("gltf") => "model/gltf+json",
        Some("ktx2") => "image/ktx2",
        Some("glsl") | Some("vert") | Some("frag") | Some("wgsl") | Some("txt") => {
            "text/plain; charset=utf-8"
        }
        Some("mp4") => "video/mp4",
        Some("webm") => "video/webm",
        Some("woff2") => "font/woff2",
        _ => "application/octet-stream",
    }
}

pub fn resolve_asset(scene_root: &Path, raw_uri_path: &str) -> Result<(PathBuf, &'static str), u16> {
    let without_query = raw_uri_path
        .split(['?', '#'])
        .next()
        .unwrap_or("/");
    let decoded = percent_decode(without_query);
    let trimmed = decoded.trim_start_matches('/');
    let rel = if trimmed.is_empty() {
        "index.html"
    } else {
        trimmed
    };

    let rel_path = Path::new(rel);
    for comp in rel_path.components() {
        match comp {
            Component::Normal(_) | Component::CurDir => {}
            Component::ParentDir | Component::RootDir | Component::Prefix(_) => return Err(403),
        }
    }

    let joined = scene_root.join(rel_path);
    let candidate = if joined.is_dir() {
        joined.join("index.html")
    } else {
        joined
    };
    let canonical = std::fs::canonicalize(&candidate).map_err(|_| 404u16)?;
    if !canonical.starts_with(scene_root) {
        return Err(403);
    }
    if !canonical.is_file() {
        return Err(404);
    }
    let mime = mime_for_path(&canonical);
    Ok((canonical, mime))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn resolves_assets_and_blocks_traversal() {
        let base = std::env::temp_dir().join(format!("three_host_scene_test_{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&base);
        std::fs::create_dir_all(base.join("sub")).unwrap();
        std::fs::write(base.join("index.html"), "<html></html>").unwrap();
        std::fs::write(base.join("sub/app.mjs"), "export default 1;").unwrap();

        let root = validate_scene_dir(&base).unwrap();
        let (idx, mime) = resolve_asset(&root, "/").unwrap();
        assert_eq!(idx, root.join("index.html"));
        assert!(mime.starts_with("text/html"));

        let (js, js_mime) = resolve_asset(&root, "/sub/app.mjs?v=2").unwrap();
        assert_eq!(js, root.join("sub/app.mjs"));
        assert!(js_mime.starts_with("application/javascript"));

        assert_eq!(resolve_asset(&root, "/../etc/passwd"), Err(403));
        assert_eq!(resolve_asset(&root, "/missing.js"), Err(404));

        let _ = std::fs::remove_dir_all(&base);
    }
}
