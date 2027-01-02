use crate::{config, Result};
use std::{
    net::{IpAddr, UdpSocket},
    path::{Path, PathBuf},
    process::{Command, Stdio},
    time::Duration,
};

pub fn executable() -> Result<PathBuf> {
    if let Some(path) = std::env::var_os("LOUSHANG_GUI_WEB") {
        return Ok(path.into());
    }
    let name = if cfg!(windows) {
        "loushang-web.exe"
    } else {
        "loushang-web"
    };
    let sibling = std::env::current_exe()?.with_file_name(name);
    let source = config::source_root()
        .join("gui/web/target/debug")
        .join(name);
    [sibling, source]
        .into_iter()
        .find(|path| path.is_file())
        .ok_or_else(|| "build the GUI Web binary first (gui/web/Cargo.toml)".into())
}

async fn probe(
    root: &Path,
    client: &reqwest::Client,
    expected_pid: Option<u32>,
) -> Result<Option<String>> {
    let Ok(bytes) = std::fs::read(root.join("state/web/endpoint.json")) else {
        return Ok(None);
    };
    let value: serde_json::Value = serde_json::from_slice(&bytes)?;
    if expected_pid.is_some_and(|pid| value["pid"] != pid) {
        return Ok(None);
    }
    let url = value["url"].as_str().ok_or("invalid endpoint")?;
    let Some(parsed) = local_endpoint(url)? else {
        return Ok(None);
    };
    let result = client
        .post(parsed.join("/api/loushang")?)
        .header("X-Loushang-Client", "1")
        .json(&serde_json::json!({"operation":"environment"}))
        .send()
        .await;
    let running = result
        .ok()
        .is_some_and(|response| response.status().is_success());
    if running && value["implementation"] != "gui-app-client/v1" {
        return Err("stop the incompatible Web listener before starting this binary".into());
    }
    Ok(running.then(|| url.to_owned()))
}
pub(crate) fn client() -> Result<reqwest::Client> {
    Ok(reqwest::Client::builder()
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .timeout(Duration::from_secs(3))
        .build()?)
}
pub(crate) fn startup_lock(state: &Path) -> Result<rusqlite::Connection> {
    let lock = rusqlite::Connection::open(state.join("startup.sqlite3"))?;
    lock.busy_timeout(Duration::from_secs(30))?;
    lock.execute_batch("BEGIN IMMEDIATE")?;
    Ok(lock)
}
pub(crate) fn spawn(root: &Path, state: &Path, managed: bool) -> Result<std::process::Child> {
    let log = std::fs::OpenOptions::new()
        .create(true)
        .append(true)
        .open(state.join("server.log"))?;
    let mut command = Command::new(executable()?);
    if managed {
        command.arg("--managed-serve");
    }
    command
        .env("LOUSHANG_HOME", root)
        .stdin(Stdio::null())
        .stdout(log.try_clone()?)
        .stderr(log);
    #[cfg(unix)]
    {
        use std::os::unix::process::CommandExt;
        command.process_group(0);
    }
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        command.creation_flags(0x00000200 | 0x00000008);
    }
    Ok(command.spawn()?)
}
pub(crate) async fn wait_ready(
    root: &Path,
    client: &reqwest::Client,
    child: &mut std::process::Child,
) -> Result<String> {
    for _ in 0..150 {
        if child.try_wait()?.is_some() {
            return Err("GUI Web startup failed; see state/web/server.log".into());
        }
        if let Some(url) = probe(root, client, Some(child.id())).await? {
            return Ok(url);
        }
        tokio::time::sleep(Duration::from_millis(100)).await;
    }
    Err("GUI Web startup timed out".into())
}
pub async fn ensure(root: PathBuf) -> Result<String> {
    let client = client()?;
    let state = config::state(&root)?;
    if let Some(url) = probe(&root, &client, None).await? {
        return Ok(url);
    }
    let _lock = startup_lock(&state)?;
    if let Some(url) = probe(&root, &client, None).await? {
        return Ok(url);
    }
    let mut child = spawn(&root, &state, false)?;
    wait_ready(&root, &client, &mut child).await
}

pub(crate) fn local_endpoint(value: &str) -> Result<Option<url::Url>> {
    let url = url::Url::parse(value)?;
    let ip = match url.host() {
        Some(url::Host::Ipv4(ip)) => IpAddr::V4(ip),
        Some(url::Host::Ipv6(ip)) => IpAddr::V6(ip).to_canonical(),
        _ => return Err("invalid local Web address".into()),
    };
    let port = url.port_or_known_default().ok_or("invalid Web port")?;
    let plain_origin = url.scheme() == "http"
        && url.username().is_empty()
        && url.password().is_none()
        && url.path() == "/"
        && url.query().is_none()
        && url.fragment().is_none();
    // Check ownership of an advertised interface address before sending a probe
    // or a management credential. Binding port zero does not contact the network.
    if !plain_origin || port == 0 || ip.is_unspecified() || ip.is_multicast() {
        return Err("invalid local Web address".into());
    }
    // A saved address can disappear when a local interface changes.
    Ok((ip.is_loopback() || UdpSocket::bind((ip, 0)).is_ok()).then_some(url))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn discovered_endpoint_is_only_a_plain_local_origin() {
        assert!(local_endpoint("http://127.0.0.1:1422").unwrap().is_some());
        assert!(local_endpoint("http://192.0.2.1:1422").unwrap().is_none());
        for url in [
            "http://0.0.0.0:1422",
            "http://127.0.0.1:0",
            "https://127.0.0.1:1422",
            "http://name@127.0.0.1:1422",
            "http://name:pass@127.0.0.1:1422",
            "http://127.0.0.1:1422/path",
            "http://127.0.0.1:1422/?query",
            "http://127.0.0.1:1422/#fragment",
        ] {
            assert!(local_endpoint(url).is_err());
        }
        assert!(local_endpoint("http://[::1]:1422").unwrap().is_some());
    }
}
