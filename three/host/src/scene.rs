use std::borrow::Cow;
use std::collections::HashMap;
use std::path::{Component, Path, PathBuf};
use std::sync::{Arc, RwLock};
use tauri::utils::assets::{AssetKey, AssetsIter, CspHash};

pub type SlotAssetMap = Arc<RwLock<HashMap<String, Option<PathBuf>>>>;

pub struct EmptyAssets;

impl<R: tauri::Runtime> tauri::Assets<R> for EmptyAssets {
    fn get(&self, _key: &AssetKey) -> Option<Cow<'_, [u8]>> {
        None
    }

    fn iter(&self) -> Box<AssetsIter<'_>> {
        Box::new(std::iter::empty())
    }

    fn csp_hashes(&self, _html_path: &AssetKey) -> Box<dyn Iterator<Item = CspHash<'_>> + '_> {
        Box::new(std::iter::empty())
    }
}

/// Dynamic multi-slot asset router on `tauri://localhost/__slot/<slot>/<gen>/...`
/// plus validated read-only replay recordings restricted to `docs/port/osc/`.
/// Changing `<gen>` on every scene switch or reload busts WKWebView's ES module cache.
pub struct MultiSlotAssets<R: tauri::Runtime> {
    embedded: Box<dyn tauri::Assets<R>>,
    slots: SlotAssetMap,
    replay_root: Option<PathBuf>,
}

impl<R: tauri::Runtime> MultiSlotAssets<R> {
    pub fn new(
        embedded: Box<dyn tauri::Assets<R>>,
        slots: SlotAssetMap,
        replay_root: Option<PathBuf>,
    ) -> Self {
        let canonical_replay = replay_root.and_then(|p| std::fs::canonicalize(p).ok());
        Self {
            embedded,
            slots,
            replay_root: canonical_replay,
        }
    }
}

/// Validates and resolves read-only replay recording paths restricted strictly to `docs/port/osc/`.
/// Accepts `docs/port/osc/<file>` or `__replay/<file>` (with optional leading slash),
/// blocks `..` traversal, symlinks outside `replay_root`, and non-`.jsonl`/`.jsonl.gz` files.
pub fn resolve_replay_asset(replay_root: &Path, raw_key: &str) -> Result<PathBuf, u16> {
    let without_query = raw_key.split(['?', '#']).next().unwrap_or("");
    let decoded = percent_decode(without_query);
    let trimmed = decoded.trim_start_matches('/');
    let rel = trimmed
        .strip_prefix("docs/port/osc/")
        .or_else(|| trimmed.strip_prefix("__replay/"))
        .ok_or(404u16)?;

    if rel.is_empty() {
        return Err(404);
    }

    let rel_path = Path::new(rel);
    for comp in rel_path.components() {
        match comp {
            Component::Normal(_) | Component::CurDir => {}
            Component::ParentDir | Component::RootDir | Component::Prefix(_) => return Err(403),
        }
    }

    let lower = rel.to_ascii_lowercase();
    if !(lower.ends_with(".jsonl") || lower.ends_with(".jsonl.gz")) {
        return Err(403);
    }

    let canonical_root = std::fs::canonicalize(replay_root).map_err(|_| 404u16)?;
    let candidate = canonical_root.join(rel_path);
    let canonical = std::fs::canonicalize(&candidate).map_err(|_| 404u16)?;
    if !canonical.starts_with(&canonical_root) {
        return Err(403);
    }
    if !canonical.is_file() {
        return Err(404);
    }
    Ok(canonical)
}

/// Pure parser for `__slot/<slot>/<gen>/<rel>` keys.
pub fn parse_slot_asset_key(raw: &str) -> Option<(&str, u64, &str)> {
    let trimmed = raw.trim_start_matches('/');
    let rest = trimmed.strip_prefix("__slot/")?;
    let (slot, after_slot) = rest.split_once('/')?;
    if slot.is_empty() {
        return None;
    }
    let (gen_str, rel) = match after_slot.split_once('/') {
        Some((g, r)) => (g, r),
        None => (after_slot, "index.html"),
    };
    let generation: u64 = gen_str.parse().ok()?;
    if generation == 0 {
        return None;
    }
    let rel_clean = if rel.is_empty() { "index.html" } else { rel };
    Some((slot, generation, rel_clean))
}

pub fn slot_page_path(slot: &str, generation: u64, query: Option<&str>) -> String {
    match query {
        Some(q) if !q.trim().is_empty() => {
            let cleaned = q.trim().trim_start_matches('?');
            format!("__slot/{slot}/{generation}/index.html?{cleaned}")
        }
        _ => format!("__slot/{slot}/{generation}/index.html"),
    }
}

pub fn slot_page_url(slot: &str, generation: u64, query: Option<&str>) -> String {
    format!("tauri://localhost/{}", slot_page_path(slot, generation, query))
}

impl<R: tauri::Runtime> tauri::Assets<R> for MultiSlotAssets<R> {
    fn get(&self, key: &AssetKey) -> Option<Cow<'_, [u8]>> {
        let raw_key = key.as_ref();
        if let Some(ref replay_root) = self.replay_root {
            let trimmed = raw_key.trim_start_matches('/');
            if trimmed.starts_with("docs/port/osc/") || trimmed.starts_with("__replay/") {
                let path = resolve_replay_asset(replay_root, raw_key).ok()?;
                return std::fs::read(path).ok().map(Cow::Owned);
            }
        }
        let (slot, _gen, rel) = parse_slot_asset_key(raw_key)?;
        let root_opt = {
            let guard = self.slots.read().ok()?;
            guard.get(slot)?.clone()
        };
        match root_opt {
            Some(root) => {
                let (path, _) = resolve_asset(&root, rel).ok()?;
                std::fs::read(path).ok().map(Cow::Owned)
            }
            None => {
                let embedded_key = AssetKey::from(rel);
                self.embedded.get(&embedded_key)
            }
        }
    }

    fn iter(&self) -> Box<AssetsIter<'_>> {
        Box::new(std::iter::empty())
    }

    fn csp_hashes(&self, _html_path: &AssetKey) -> Box<dyn Iterator<Item = CspHash<'_>> + '_> {
        Box::new(std::iter::empty())
    }
}

pub fn validate_scene_dir(dir: &Path) -> Result<PathBuf, String> {
    if dir.as_os_str().is_empty() {
        return Err("scene dir must not be empty".to_string());
    }
    for comp in dir.components() {
        if matches!(comp, Component::ParentDir) {
            return Err(format!(
                "scene path '{}' must not contain '..' traversal",
                dir.display()
            ));
        }
    }
    if !dir.exists() {
        return Err(format!("scene path '{}' does not exist", dir.display()));
    }
    if !dir.is_dir() {
        return Err(format!("scene path '{}' is not a directory", dir.display()));
    }
    let canonical = std::fs::canonicalize(dir)
        .map_err(|e| format!("failed to resolve scene '{}': {e}", dir.display()))?;
    let index = canonical.join("index.html");
    if !index.is_file() {
        return Err(format!(
            "scene directory '{}' must contain index.html",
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
    fn parses_slot_asset_keys_and_urls() {
        assert_eq!(
            parse_slot_asset_key("__slot/a/3/kit/kit.js"),
            Some(("a", 3, "kit/kit.js"))
        );
        assert_eq!(
            parse_slot_asset_key("/__slot/planet/1/"),
            Some(("planet", 1, "index.html"))
        );
        assert_eq!(
            parse_slot_asset_key("__slot/b/2"),
            Some(("b", 2, "index.html"))
        );
        assert_eq!(parse_slot_asset_key("__slot/a/0/index.html"), None);
        assert_eq!(parse_slot_asset_key("index.html"), None);
        assert_eq!(
            slot_page_url("a", 4, Some("?scale=1&iters=0")),
            "tauri://localhost/__slot/a/4/index.html?scale=1&iters=0"
        );
    }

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
        assert!(validate_scene_dir(Path::new("../bad")).is_err());

        let _ = std::fs::remove_dir_all(&base);
    }

    #[test]
    fn resolves_replay_assets_only_inside_osc_dir_and_blocks_traversal() {
        let base = std::env::temp_dir().join(format!(
            "three_host_replay_test_{}",
            std::process::id()
        ));
        let _ = std::fs::remove_dir_all(&base);
        let osc_dir = base.join("docs/port/osc");
        std::fs::create_dir_all(&osc_dir).unwrap();
        std::fs::write(osc_dir.join("clip.jsonl.gz"), b"gz").unwrap();
        std::fs::write(osc_dir.join("clip.jsonl"), b"{}\n").unwrap();
        std::fs::write(osc_dir.join("secret.log"), b"log").unwrap();
        std::fs::write(base.join("docs/port/escape.jsonl.gz"), b"bad").unwrap();

        let ok_gz = resolve_replay_asset(&osc_dir, "/docs/port/osc/clip.jsonl.gz").unwrap();
        assert_eq!(ok_gz, std::fs::canonicalize(osc_dir.join("clip.jsonl.gz")).unwrap());
        let ok_alias = resolve_replay_asset(&osc_dir, "__replay/clip.jsonl").unwrap();
        assert_eq!(ok_alias, std::fs::canonicalize(osc_dir.join("clip.jsonl")).unwrap());

        assert_eq!(resolve_replay_asset(&osc_dir, "/docs/port/osc/../escape.jsonl.gz"), Err(403));
        assert_eq!(resolve_replay_asset(&osc_dir, "/docs/port/osc/%2e%2e/escape.jsonl.gz"), Err(403));
        assert_eq!(resolve_replay_asset(&osc_dir, "/docs/port/osc/secret.log"), Err(403));
        assert_eq!(resolve_replay_asset(&osc_dir, "/docs/port/osc/missing.jsonl.gz"), Err(404));
        assert_eq!(resolve_replay_asset(&osc_dir, "/other/clip.jsonl.gz"), Err(404));

        let _ = std::fs::remove_dir_all(&base);
    }
}
