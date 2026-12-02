use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, HashSet};
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Mutex;

pub const BUILTIN_DEFAULTS: &str = "defaults";
pub const MAX_PRESET_NAME_LEN: usize = 40;
static PRESET_TMP_SEQ: AtomicU64 = AtomicU64::new(0);

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct StoredPreset {
    pub values: BTreeMap<String, f64>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
struct PresetFileData {
    #[serde(default = "default_version")]
    version: u32,
    #[serde(default)]
    scenes: BTreeMap<String, BTreeMap<String, StoredPreset>>,
}

fn default_version() -> u32 {
    1
}

/// Scene-scoped preset store with atomic temp+rename writes and built-in "defaults" protection.
pub struct PresetStore {
    path: PathBuf,
    lock: Mutex<()>,
}

impl PresetStore {
    pub fn new(path: PathBuf) -> Self {
        Self {
            path,
            lock: Mutex::new(()),
        }
    }

    pub fn default_path() -> PathBuf {
        if let Ok(env_path) = std::env::var("BOSSI3DJ_THREE_PRESETS") {
            let trimmed = env_path.trim();
            if !trimmed.is_empty() {
                return PathBuf::from(trimmed);
            }
        }
        if let Ok(home) = std::env::var("HOME") {
            return PathBuf::from(home).join(".bossi3dj/three-presets.json");
        }
        std::env::temp_dir().join("bossi3dj-three-presets.json")
    }

    pub fn list(&self, scene: &str) -> BTreeMap<String, StoredPreset> {
        let _g = self.lock.lock().unwrap_or_else(|e| e.into_inner());
        let data = self.read_locked();
        data.scenes.get(scene).cloned().unwrap_or_default()
    }

    pub fn get(&self, scene: &str, name: &str) -> Option<StoredPreset> {
        let clean = name.trim();
        let _g = self.lock.lock().unwrap_or_else(|e| e.into_inner());
        let data = self.read_locked();
        data.scenes.get(scene).and_then(|m| m.get(clean)).cloned()
    }

    pub fn save(
        &self,
        scene: &str,
        raw_name: &str,
        values: &BTreeMap<String, f64>,
        allowed_non_trigger: &HashSet<String>,
    ) -> Result<BTreeMap<String, StoredPreset>, String> {
        let scene_clean = validate_scene_key(scene)?;
        let name = validate_preset_name(raw_name)?;
        if values.is_empty() {
            return Err("preset must contain at least one control value".to_string());
        }
        let mut clean_vals = BTreeMap::new();
        for (addr, &v) in values {
            if !allowed_non_trigger.contains(addr) {
                return Err(format!("control '{addr}' is not a savable non-trigger control for scene '{scene_clean}'"));
            }
            if !v.is_finite() {
                return Err(format!("control '{addr}' value must be finite"));
            }
            clean_vals.insert(addr.clone(), (v * 1_000_000.0).round() / 1_000_000.0);
        }

        let _g = self.lock.lock().unwrap_or_else(|e| e.into_inner());
        let mut data = self.read_locked();
        data.version = 1;
        let scene_map = data.scenes.entry(scene_clean).or_default();
        scene_map.insert(name, StoredPreset { values: clean_vals });
        let snapshot = scene_map.clone();
        self.write_atomic_locked(&data)?;
        Ok(snapshot)
    }

    pub fn delete(
        &self,
        scene: &str,
        raw_name: &str,
    ) -> Result<BTreeMap<String, StoredPreset>, String> {
        let scene_clean = validate_scene_key(scene)?;
        let name = raw_name.trim();
        if name.eq_ignore_ascii_case(BUILTIN_DEFAULTS) {
            return Err("built-in preset 'defaults' cannot be deleted".to_string());
        }
        if name.is_empty() {
            return Err("preset name must not be empty".to_string());
        }

        let _g = self.lock.lock().unwrap_or_else(|e| e.into_inner());
        let mut data = self.read_locked();
        let removed = data
            .scenes
            .get_mut(&scene_clean)
            .and_then(|m| m.remove(name));
        if removed.is_none() {
            return Err(format!("no preset named '{name}' for scene '{scene_clean}'"));
        }
        let snapshot = data.scenes.get(&scene_clean).cloned().unwrap_or_default();
        self.write_atomic_locked(&data)?;
        Ok(snapshot)
    }

    fn read_locked(&self) -> PresetFileData {
        match std::fs::read_to_string(&self.path) {
            Ok(text) => serde_json::from_str::<PresetFileData>(&text).unwrap_or_default(),
            Err(_) => PresetFileData::default(),
        }
    }

    fn write_atomic_locked(&self, data: &PresetFileData) -> Result<(), String> {
        write_json_atomic(&self.path, data)
    }
}

fn validate_scene_key(scene: &str) -> Result<String, String> {
    let s = scene.trim();
    if s.is_empty() {
        return Err("no active scene for presets".to_string());
    }
    Ok(s.to_string())
}

pub fn validate_preset_name(raw: &str) -> Result<String, String> {
    let name = raw.trim();
    if name.is_empty() || name.len() > MAX_PRESET_NAME_LEN {
        return Err(format!(
            "preset name must be 1 to {MAX_PRESET_NAME_LEN} characters"
        ));
    }
    if name.eq_ignore_ascii_case(BUILTIN_DEFAULTS) {
        return Err("built-in preset 'defaults' is protected and cannot be overwritten".to_string());
    }
    if name.chars().any(|c| c.is_control()) {
        return Err("preset name must not contain control characters".to_string());
    }
    Ok(name.to_string())
}

fn write_json_atomic<T: Serialize>(path: &Path, value: &T) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        if !parent.as_os_str().is_empty() {
            std::fs::create_dir_all(parent)
                .map_err(|e| format!("create dir {}: {e}", parent.display()))?;
        }
    }
    let json = serde_json::to_string_pretty(value)
        .map_err(|e| format!("serialize presets: {e}"))?;
    let seq = PRESET_TMP_SEQ.fetch_add(1, Ordering::Relaxed);
    let fname = path
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or("presets.json");
    let tmp = path.with_file_name(format!(".{fname}.{}.{}.tmp", std::process::id(), seq));
    std::fs::write(&tmp, format!("{json}\n"))
        .map_err(|e| format!("write tmp {}: {e}", tmp.display()))?;
    if let Err(e) = std::fs::rename(&tmp, path) {
        let _ = std::fs::remove_file(&tmp);
        return Err(format!("rename {} -> {}: {e}", tmp.display(), path.display()));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn saves_recalls_scopes_deletes_and_protects_defaults_atomically() {
        let base = std::env::temp_dir().join(format!(
            "three_host_presets_test_{}",
            std::process::id()
        ));
        let _ = std::fs::remove_dir_all(&base);
        let file = base.join("presets.json");
        let store = PresetStore::new(file.clone());

        let allowed_smoke: HashSet<String> =
            ["/vj/level".to_string(), "/vj/beat".to_string()].into_iter().collect();
        let allowed_gl: HashSet<String> =
            ["/vj/level".to_string(), "/vj/shear".to_string()].into_iter().collect();

        // Protect built-in "defaults" against overwrite and deletion.
        let mut vals = BTreeMap::new();
        vals.insert("/vj/level".to_string(), 0.8);
        assert!(store.save("smoke", "defaults", &vals, &allowed_smoke).is_err());
        assert!(store.save("smoke", "DEFAULTS", &vals, &allowed_smoke).is_err());
        assert!(store.delete("smoke", "defaults").is_err());

        // Reject triggers / unknown addresses.
        let mut bad_vals = vals.clone();
        bad_vals.insert("/vj/shock".to_string(), 1.0);
        assert!(store.save("smoke", "bad", &bad_vals, &allowed_smoke).is_err());

        // Save in scene "smoke", verify scene isolation from "gravity_lattice".
        store.save("smoke", "chorus", &vals, &allowed_smoke).unwrap();
        assert!(store.get("smoke", "chorus").is_some());
        assert!(store.get("gravity_lattice", "chorus").is_none());

        let mut gl_vals = BTreeMap::new();
        gl_vals.insert("/vj/shear".to_string(), 0.75);
        store
            .save("gravity_lattice", "cantilever", &gl_vals, &allowed_gl)
            .unwrap();
        assert_eq!(store.list("smoke").len(), 1);
        assert_eq!(store.list("gravity_lattice").len(), 1);

        // Delete existing succeeds, deleting again fails.
        store.delete("smoke", "chorus").unwrap();
        assert!(store.list("smoke").is_empty());
        assert!(store.delete("smoke", "chorus").is_err());
        assert_eq!(store.list("gravity_lattice").len(), 1);

        // No leftover tmp files.
        let tmps: Vec<_> = std::fs::read_dir(&base)
            .unwrap()
            .filter_map(|e| e.ok())
            .filter(|e| e.file_name().to_string_lossy().ends_with(".tmp"))
            .collect();
        assert!(tmps.is_empty());

        let _ = std::fs::remove_dir_all(&base);
    }
}
