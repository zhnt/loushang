use crate::Result;
use serde::Deserialize;
use std::{
    net::{IpAddr, Ipv4Addr, SocketAddr},
    path::{Path, PathBuf},
};

#[derive(Deserialize)]
#[serde(default, rename_all = "camelCase")]
pub struct Config {
    pub bind: IpAddr,
    pub port: u16,
    pub dist: Option<PathBuf>,
    pub manage_local: bool,
    #[serde(default = "enabled")]
    pub ensure: bool,
}
fn enabled() -> bool {
    true
}

impl Default for Config {
    fn default() -> Self {
        Self {
            bind: IpAddr::V4(Ipv4Addr::LOCALHOST),
            port: 1422,
            dist: None,
            manage_local: false,
            ensure: true,
        }
    }
}
impl Config {
    pub fn read(root: &Path) -> Result<Self> {
        let document = document(root)?;
        Self::from_web(
            document
                .get("web")
                .cloned()
                .unwrap_or(serde_json::json!({})),
        )
    }
    fn from_web(web: serde_json::Value) -> Result<Self> {
        if web.get("certificate").is_some() || web.get("privateKey").is_some() {
            return Err("TLS deployment is outside the local Web interface".into());
        }
        Ok(serde_json::from_value(web)?)
    }
    pub fn address(&self) -> SocketAddr {
        SocketAddr::new(self.bind, self.port)
    }
}
fn document(root: &Path) -> Result<serde_json::Value> {
    match std::fs::read(root.join("host.json")) {
        Ok(bytes) => Ok(serde_json::from_slice(&bytes)?),
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => Ok(serde_json::json!({})),
        Err(error) => Err(error.into()),
    }
}

#[derive(Deserialize, serde::Serialize)]
pub struct Settings {
    pub bind: IpAddr,
    pub port: u16,
    pub ensure: bool,
}

impl Settings {
    pub fn read(root: &Path) -> Result<Self> {
        let config = Config::read(root)?;
        Ok(Self {
            bind: config.bind,
            port: config.port,
            ensure: config.ensure,
        })
    }
    pub fn save(&self, root: &Path) -> Result<()> {
        use std::io::Write;
        let mut document = document(root)?;
        let fields = document.as_object_mut().ok_or("invalid host settings")?;
        let web = fields.entry("web").or_insert_with(|| serde_json::json!({}));
        let web_fields = web.as_object_mut().ok_or("invalid Web settings")?;
        let serde_json::Value::Object(settings) = serde_json::to_value(self)? else {
            return Err("invalid Web settings".into());
        };
        web_fields.extend(settings);
        Config::from_web(web.clone())?;
        let mut file = tempfile::NamedTempFile::new_in(root)?;
        serde_json::to_writer(file.as_file_mut(), &document)?;
        file.write_all(b"\n")?;
        file.as_file().sync_all()?;
        file.persist(root.join("host.json"))?;
        Ok(())
    }
}
pub fn root() -> Result<PathBuf> {
    let home = std::env::var_os("HOME")
        .or_else(|| std::env::var_os("USERPROFILE"))
        .ok_or("home directory unavailable")?;
    let root = std::env::var_os("LOUSHANG_HOME")
        .filter(|x| !x.is_empty())
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(&home).join(".loushang"));
    if let Ok(suffix) = root.strip_prefix("~") {
        return Ok(PathBuf::from(home).join(suffix));
    }
    Ok(std::path::absolute(root)?)
}
pub fn source_root() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")
}
pub fn state(root: &Path) -> Result<PathBuf> {
    let path = root.join("state/web");
    let mut builder = std::fs::DirBuilder::new();
    builder.recursive(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::DirBuilderExt;
        builder.mode(0o700);
    }
    builder.create(&path)?;
    Ok(path)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn defaults_and_explicit_listener_configuration() {
        let root = tempfile::tempdir().unwrap();
        assert_eq!(
            Config::read(root.path()).unwrap().address().to_string(),
            "127.0.0.1:1422"
        );
        std::fs::write(
            root.path().join("host.json"),
            r#"{"web":{"bind":"::1","port":0}}"#,
        )
        .unwrap();
        assert_eq!(
            Config::read(root.path()).unwrap().address().to_string(),
            "[::1]:0"
        );
        std::fs::write(
            root.path().join("host.json"),
            r#"{"web":{"bind":"0.0.0.0"}}"#,
        )
        .unwrap();
        assert_eq!(
            Config::read(root.path()).unwrap().address().to_string(),
            "0.0.0.0:1422"
        );
        for value in [
            r#"{"web":{"bind":"not-an-ip"}}"#,
            r#"{"web":{"port":65536}}"#,
            r#"{"web":{"certificate":"file"}}"#,
            "invalid",
        ] {
            std::fs::write(root.path().join("host.json"), value).unwrap();
            assert!(Config::read(root.path()).is_err());
        }
    }
}
