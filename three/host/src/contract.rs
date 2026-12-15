use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::path::{Path, PathBuf};

/// Group display order matching osc/contract.py GROUPS.
pub const GROUPS: &[&str] = &[
    "Light and colour",
    "Song",
    "Sky, sun and moon",
    "Ground, water and things on it",
    "Fog",
    "Camera",
    "Triggers",
    "Gravity Lattice",
    "Robot",
    "Godot only",
];

pub const OTHER_GROUP: &str = "Other";
pub const KIT_ONLY_ADDRESSES: &[&str] = &["/vj/takeover"];

#[derive(Debug, Clone, Deserialize, Serialize)]
pub struct ContractStop {
    pub wire: f64,
    pub name: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub colour: Option<String>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct ContractThreeMeta {
    #[serde(default)]
    pub effects: HashMap<String, String>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct ContractRow {
    pub address: String,
    #[serde(default)]
    pub group: String,
    #[serde(default)]
    pub label: Option<String>,
    #[serde(default)]
    pub plain: String,
    #[serde(default)]
    pub stops: Option<Vec<ContractStop>>,
    #[serde(default)]
    pub three: Option<ContractThreeMeta>,
}

#[derive(Debug, Deserialize)]
struct ContractFile {
    controls: Vec<ContractRow>,
}

/// Bare row metadata sent by kit.js from built dist/kit/rows.js.
#[derive(Debug, Clone, Deserialize, Serialize, PartialEq)]
pub struct KitRowMeta {
    pub name: String,
    pub address: String,
    pub kind: String,
    pub min: f64,
    pub max: f64,
    pub default: f64,
}

#[derive(Debug, Clone, Serialize)]
pub struct EnrichedRow {
    pub name: String,
    pub address: String,
    pub kind: String,
    pub min: f64,
    pub max: f64,
    pub default: f64,
    pub group: String,
    pub label: String,
    pub plain: String,
    pub effect: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub stops: Option<Vec<ContractStop>>,
    pub kit_only: bool,
}

#[derive(Debug, Clone, Serialize)]
pub struct ControlSection {
    pub title: String,
    pub addresses: Vec<String>,
}

#[derive(Debug, Clone, Default)]
pub struct ContractCatalog {
    by_address: HashMap<String, (usize, ContractRow)>,
}

impl ContractCatalog {
    pub fn from_json_str(raw: &str) -> Result<Self, String> {
        let parsed: ContractFile =
            serde_json::from_str(raw).map_err(|e| format!("parse osc/contract.json: {e}"))?;
        let mut by_address = HashMap::with_capacity(parsed.controls.len());
        for (idx, row) in parsed.controls.into_iter().enumerate() {
            by_address.insert(row.address.clone(), (idx, row));
        }
        Ok(Self { by_address })
    }

    pub fn load_from_path(path: &Path) -> Result<Self, String> {
        let raw = std::fs::read_to_string(path)
            .map_err(|e| format!("read {}: {e}", path.display()))?;
        Self::from_json_str(&raw)
    }

    /// Locates osc/contract.json from the repo root (relative to exe, cwd, or compile-time manifest dir).
    pub fn load_repo_default(repo_root: Option<&Path>) -> Self {
        let mut candidates: Vec<PathBuf> = Vec::new();
        if let Some(root) = repo_root {
            candidates.push(root.join("osc/contract.json"));
        }
        if let Ok(cwd) = std::env::current_dir() {
            candidates.push(cwd.join("osc/contract.json"));
        }
        let manifest_repo = Path::new(env!("CARGO_MANIFEST_DIR"))
            .parent()
            .and_then(|p| p.parent());
        if let Some(r) = manifest_repo {
            candidates.push(r.join("osc/contract.json"));
        }
        for path in candidates {
            if path.is_file() {
                match Self::load_from_path(&path) {
                    Ok(cat) => return cat,
                    Err(err) => eprintln!("three-host: warning: {err}"),
                }
            }
        }
        eprintln!("three-host: warning: osc/contract.json not found; control metadata will use bare fields");
        Self::default()
    }

    pub fn enrich(
        &self,
        scene_name: &str,
        bare_rows: &[KitRowMeta],
    ) -> (Vec<EnrichedRow>, Vec<ControlSection>) {
        let mut keyed: Vec<((usize, usize, String), EnrichedRow)> =
            Vec::with_capacity(bare_rows.len());

        for bare in bare_rows {
            let kit_only = is_kit_only_address(&bare.address);
            let (order, row) = match self.by_address.get(&bare.address) {
                Some((idx, c)) => {
                    let grp = if c.group.is_empty() {
                        OTHER_GROUP.to_string()
                    } else {
                        c.group.clone()
                    };
                    let grp_rank = group_rank(&grp);
                    let label = c
                        .label
                        .clone()
                        .filter(|s| !s.trim().is_empty())
                        .unwrap_or_else(|| bare.name.clone());
                    let effect = c
                        .three
                        .as_ref()
                        .and_then(|t| {
                            t.effects
                                .get(scene_name)
                                .or_else(|| t.effects.get("core"))
                                .cloned()
                        })
                        .filter(|s| !s.trim().is_empty())
                        .unwrap_or_else(|| c.plain.clone());
                    let enriched = EnrichedRow {
                        name: bare.name.clone(),
                        address: bare.address.clone(),
                        kind: bare.kind.clone(),
                        min: bare.min,
                        max: bare.max,
                        default: bare.default,
                        group: grp,
                        label,
                        plain: c.plain.clone(),
                        effect,
                        stops: c.stops.clone(),
                        kit_only,
                    };
                    ((grp_rank, *idx, bare.address.clone()), enriched)
                }
                None => {
                    let enriched = EnrichedRow {
                        name: bare.name.clone(),
                        address: bare.address.clone(),
                        kind: bare.kind.clone(),
                        min: bare.min,
                        max: bare.max,
                        default: bare.default,
                        group: OTHER_GROUP.to_string(),
                        label: bare.name.clone(),
                        plain: String::new(),
                        effect: String::new(),
                        stops: None,
                        kit_only,
                    };
                    ((GROUPS.len(), usize::MAX, bare.address.clone()), enriched)
                }
            };
            keyed.push((order, row));
        }

        keyed.sort_by(|a, b| a.0.cmp(&b.0));

        let rows: Vec<EnrichedRow> = keyed.into_iter().map(|(_, r)| r).collect();
        let mut sections: Vec<ControlSection> = Vec::new();
        for r in &rows {
            if let Some(last) = sections.last_mut() {
                if last.title == r.group {
                    last.addresses.push(r.address.clone());
                    continue;
                }
            }
            sections.push(ControlSection {
                title: r.group.clone(),
                addresses: vec![r.address.clone()],
            });
        }
        (rows, sections)
    }
}

pub fn is_kit_only_address(addr: &str) -> bool {
    KIT_ONLY_ADDRESSES.contains(&addr)
}

fn group_rank(group: &str) -> usize {
    GROUPS
        .iter()
        .position(|&g| g == group)
        .unwrap_or(GROUPS.len())
}

/// Discovers the repository root directory by walking ancestors for osc/contract.json.
pub fn find_repo_root() -> Option<PathBuf> {
    if let Ok(cwd) = std::env::current_dir() {
        for anc in cwd.ancestors() {
            if anc.join("osc/contract.json").is_file() {
                return Some(anc.to_path_buf());
            }
        }
    }
    if let Ok(exe) = std::env::current_exe() {
        for anc in exe.ancestors() {
            if anc.join("osc/contract.json").is_file() {
                return Some(anc.to_path_buf());
            }
        }
    }
    let manifest_repo = Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .and_then(|p| p.parent())
        .map(Path::to_path_buf);
    if let Some(r) = manifest_repo {
        if r.join("osc/contract.json").is_file() {
            return Some(r);
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn enriches_rows_in_groups_order_with_three_effects_and_kit_only_flag() {
        let root = find_repo_root().expect("repo root");
        let cat = ContractCatalog::load_from_path(&root.join("osc/contract.json")).unwrap();
        let bare = vec![
            KitRowMeta {
                name: "shear".into(),
                address: "/vj/shear".into(),
                kind: "float".into(),
                min: 0.0,
                max: 1.0,
                default: 0.15,
            },
            KitRowMeta {
                name: "cam_speed".into(),
                address: "/vj/cam_speed".into(),
                kind: "float".into(),
                min: 0.0,
                max: 1.0,
                default: 0.25,
            },
            KitRowMeta {
                name: "takeover".into(),
                address: "/vj/takeover".into(),
                kind: "float".into(),
                min: 0.0,
                max: 1.0,
                default: 0.33,
            },
            KitRowMeta {
                name: "level".into(),
                address: "/vj/level".into(),
                kind: "float".into(),
                min: 0.0,
                max: 1.0,
                default: 0.5,
            },
            KitRowMeta {
                name: "custom_x".into(),
                address: "/vj/custom_x".into(),
                kind: "float".into(),
                min: 0.0,
                max: 1.0,
                default: 0.0,
            },
        ];

        let (rows, sections) = cat.enrich("gravity_lattice", &bare);
        let addrs: Vec<&str> = rows.iter().map(|r| r.address.as_str()).collect();
        assert_eq!(
            addrs,
            vec!["/vj/level", "/vj/cam_speed", "/vj/takeover", "/vj/shear", "/vj/custom_x"]
        );
        let titles: Vec<&str> = sections.iter().map(|s| s.title.as_str()).collect();
        assert_eq!(
            titles,
            vec!["Light and colour", "Camera", "Gravity Lattice", "Other"]
        );

        let cam_speed = rows.iter().find(|r| r.address == "/vj/cam_speed").unwrap();
        assert_eq!(cam_speed.label, "Camera Speed");
        assert!(cam_speed.effect.contains("drift and climb"));

        let takeover = rows.iter().find(|r| r.address == "/vj/takeover").unwrap();
        assert!(takeover.kit_only);
        assert!(!cam_speed.kit_only);
    }
}
