use crate::{config, startup, Result};
use serde::Deserialize;
use serde_json::{json, Value};
use std::{net::IpAddr, path::Path, time::Duration};

#[derive(Deserialize)]
struct Endpoint {
    url: String,
    implementation: String,
}

struct Listener {
    url: url::Url,
    token: Option<String>,
}

fn send(client: &reqwest::Client, url: &url::Url, body: Value) -> reqwest::RequestBuilder {
    client
        .post(url.join("/api/loushang").expect("HTTP origin"))
        .header("X-Loushang-Client", "1")
        .json(&body)
}

async fn listener(root: &Path, client: &reqwest::Client) -> Result<Option<Listener>> {
    let state = root.join("state/web");
    let bytes = match std::fs::read(state.join("endpoint.json")) {
        Ok(bytes) => bytes,
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => return Ok(None),
        Err(error) => return Err(error.into()),
    };
    let record: Endpoint = serde_json::from_slice(&bytes)?;
    let url = url::Url::parse(&record.url)?;
    let bind = url
        .host_str()
        .and_then(|host| host.trim_matches(['[', ']']).parse::<IpAddr>().ok());
    if !bind.is_some_and(|ip| ip.is_loopback() && startup::local_endpoint(&url, ip)) {
        return Err("invalid local Web address".into());
    }
    let token = std::fs::read_to_string(state.join("managed-token")).ok();
    let check = send(
        client,
        &url,
        json!({"operation":"managed-web-status", "token":token}),
    )
    .send()
    .await;
    match check {
        Err(error) if error.is_connect() => return Ok(None),
        Err(error) => return Err(error.into()),
        Ok(reply)
            if reply.status().is_success() && record.implementation == "gui-app-client/v1" =>
        {
            let body: Value = reply.json().await?;
            return Ok(Some(Listener {
                url,
                token: token.filter(|_| body["result"]["managed"] == true),
            }));
        }
        _ => {}
    }
    // Running listeners from before management support are manual.
    send(client, &url, json!({"operation":"environment"}))
        .send()
        .await?
        .error_for_status()?;
    Ok(Some(Listener { url, token: None }))
}

fn status(listener: Option<&Listener>) -> Value {
    match listener {
        Some(listener) => {
            json!({"state":"running", "managed":listener.token.is_some(), "url":listener.url.as_str().trim_end_matches('/')})
        }
        None => json!({"state":"not_running", "managed":false}),
    }
}

async fn stop(root: &Path, client: &reqwest::Client, current: Option<&Listener>) -> Result<bool> {
    let Some(current) = current.filter(|entry| entry.token.is_some()) else {
        return Ok(false);
    };
    send(
        client,
        &current.url,
        json!({"operation":"shutdown-adapter", "token":current.token}),
    )
    .send()
    .await?
    .error_for_status()?;
    let state = config::state(root)?;
    for _ in 0..80 {
        // The owner transaction is released only after the old request pool drains.
        let lease = rusqlite::Connection::open(state.join("owner.sqlite3"))?;
        lease.busy_timeout(Duration::ZERO)?;
        match lease.execute_batch("BEGIN IMMEDIATE") {
            Ok(()) => return Ok(true),
            Err(rusqlite::Error::SqliteFailure(error, _))
                if error.code == rusqlite::ErrorCode::DatabaseBusy => {}
            Err(error) => return Err(error.into()),
        }
        tokio::time::sleep(Duration::from_millis(100)).await;
    }
    Err("Web is still stopping".into())
}

pub async fn control(
    root: &Path,
    action: &str,
    settings: Option<config::Settings>,
) -> Result<Value> {
    let client = startup::client()?;
    if action == "status" {
        return Ok(status(listener(root, &client).await?.as_ref()));
    }
    let state = config::state(root)?;
    let _lock = startup::startup_lock(&state)?;
    let current = listener(root, &client).await?;
    match action {
        "start" | "open"
            if current.is_none() && (action == "open" || config::Config::read(root)?.ensure) =>
        {
            start(root, &state, &client).await
        }
        "stop" if stop(root, &client, current.as_ref()).await? => Ok(status(None)),
        "apply" | "apply-running" => {
            settings.ok_or("missing Web settings")?.save(root)?;
            if stop(root, &client, current.as_ref()).await?
                || (current.is_none() && action == "apply-running")
            {
                return start(root, &state, &client).await;
            }
            Ok(status(current.as_ref()))
        }
        _ => Ok(status(current.as_ref())),
    }
}

async fn start(root: &Path, state: &Path, client: &reqwest::Client) -> Result<Value> {
    let mut child = startup::spawn(root, state, true)?;
    let url = startup::wait_ready(root, client, &mut child).await?;
    Ok(json!({"state":"running","managed":true,"url":url}))
}

pub(crate) fn own(state: &Path) -> Result<String> {
    use std::io::Write;
    let mut bytes = [0u8; 32];
    getrandom::getrandom(&mut bytes).map_err(|_| "Web ownership unavailable")?;
    let token: String = bytes.iter().map(|byte| format!("{byte:02x}")).collect();
    let mut receipt = tempfile::NamedTempFile::new_in(state)?;
    receipt.write_all(token.as_bytes())?;
    receipt.persist(state.join("managed-token"))?;
    Ok(token)
}
