use crate::policy;
use http_body_util::{BodyExt, Full, Limited};
use hyper::{
    body::{Bytes, Incoming},
    Method, Request, Response, StatusCode,
};
use loushang_app_client::frontend::Backend;
use std::{convert::Infallible, net::SocketAddr, path::PathBuf, sync::Arc};
use tokio::sync::watch;

pub struct Service {
    #[cfg(target_os = "linux")]
    pub(crate) access: Option<crate::access::Access>,
    pub dist: Option<PathBuf>,
    pub backend: Backend,
    pub stop: watch::Sender<bool>,
    pub management_token: Option<String>,
}
pub(crate) fn response(
    status: StatusCode,
    body: impl Into<Bytes>,
    mime: &str,
) -> Response<Full<Bytes>> {
    Response::builder()
        .status(status)
        .header("content-type", mime)
        .header("cache-control", "no-store")
        .header("x-content-type-options", "nosniff")
        .header("content-security-policy", "frame-ancestors 'none'")
        .body(Full::new(body.into()))
        .expect("constant response headers")
}
pub(crate) fn failure(status: StatusCode, code: &str) -> Response<Full<Bytes>> {
    response(
        status,
        serde_json::json!({"error":code}).to_string(),
        "application/json",
    )
}
impl Service {
    pub async fn handle(
        self: Arc<Self>,
        request: Request<Incoming>,
        local: SocketAddr,
        peer: SocketAddr,
    ) -> Result<Response<Full<Bytes>>, Infallible> {
        #[cfg(target_os = "linux")]
        if let Some(access) = &self.access {
            return Ok(access.handle(&self, request, local, peer).await);
        }
        let reply = if !policy::allowed(&request, local) {
            failure(StatusCode::FORBIDDEN, "forbidden")
        } else if request.method() == Method::GET {
            self.asset(request.uri().path()).await
        } else if request.method() == Method::POST && request.uri().path() == "/api/loushang" {
            let peer = peer.ip().to_canonical();
            self.api(
                request,
                peer.is_loopback() || peer == local.ip().to_canonical(),
            )
            .await
        } else {
            failure(StatusCode::NOT_FOUND, "not_found")
        };
        Ok(reply)
    }
    async fn api(&self, request: Request<Incoming>, local_peer: bool) -> Response<Full<Bytes>> {
        if request
            .headers()
            .get("x-loushang-client")
            .and_then(|v| v.to_str().ok())
            != Some("1")
        {
            return failure(StatusCode::FORBIDDEN, "forbidden");
        }
        let Ok(body) = Limited::new(request.into_body(), 1_000_000).collect().await else {
            return failure(StatusCode::PAYLOAD_TOO_LARGE, "request_too_large");
        };
        let Ok(value) =
            serde_json::from_slice::<serde_json::Map<String, serde_json::Value>>(&body.to_bytes())
        else {
            return failure(StatusCode::BAD_REQUEST, "invalid_request");
        };
        let owns = self.management_token.as_deref().is_some_and(|secret| {
            value.get("token").and_then(serde_json::Value::as_str) == Some(secret)
        });
        let operation = value.get("operation").and_then(serde_json::Value::as_str);
        let host_control = operation == Some("manage")
            && matches!(
                value.get("action").and_then(serde_json::Value::as_str),
                Some("start" | "stop" | "restart")
            );
        if !local_peer
            && (host_control
                || matches!(operation, Some("managed-web-status" | "shutdown-adapter")))
        {
            return failure(StatusCode::FORBIDDEN, "forbidden");
        }
        let hide_management = !local_peer && matches!(operation, Some("manage" | "environment"));
        match operation {
            Some("managed-web-status") => {
                return response(
                    StatusCode::OK,
                    serde_json::json!({"result":{"managed":owns}}).to_string(),
                    "application/json",
                );
            }
            Some("shutdown-adapter") => {
                if self.management_token.is_some() && !owns {
                    return failure(StatusCode::FORBIDDEN, "forbidden");
                }
                let _ = self.stop.send(true);
                return response(StatusCode::OK, "{\"result\":{}}", "application/json");
            }
            _ => {}
        }
        let backend = self.backend.clone();
        let reply = tokio::task::spawn_blocking(move || backend.call(value.into()))
            .await
            .unwrap_or_else(|_| Err("host_unavailable".into()));
        match reply {
            Ok(mut result) => {
                if hide_management && result.get("manageable").is_some() {
                    result["manageable"] = false.into();
                }
                response(
                    StatusCode::OK,
                    serde_json::json!({"result": result}).to_string(),
                    "application/json",
                )
            }
            Err(error) => failure(StatusCode::SERVICE_UNAVAILABLE, &error),
        }
    }
    pub(crate) async fn asset(&self, path: &str) -> Response<Full<Bytes>> {
        let Some(root) = &self.dist else {
            return failure(StatusCode::NOT_FOUND, "web_assets_unavailable");
        };
        let file = root.join(path.trim_start_matches('/'));
        let file = if file.is_dir() {
            file.join("index.html")
        } else {
            file
        };
        let Ok(file) = tokio::fs::canonicalize(file).await else {
            return failure(StatusCode::NOT_FOUND, "not_found");
        };
        if !file.starts_with(root) {
            return failure(StatusCode::FORBIDDEN, "forbidden");
        }
        match tokio::fs::read(&file).await {
            #[cfg(target_os = "linux")]
            Ok(bytes)
                if self.access.is_some() && file.file_name().is_some_and(|n| n == "index.html") =>
            {
                let html = String::from_utf8_lossy(&bytes).replacen(
                    "<head>",
                    r#"<head><meta name="loushang-access" content="foreground">"#,
                    1,
                );
                response(StatusCode::OK, html, "text/html; charset=utf-8")
            }
            Ok(bytes) => response(
                StatusCode::OK,
                bytes,
                mime(file.extension().and_then(|x| x.to_str()).unwrap_or("")),
            ),
            Err(_) => failure(StatusCode::NOT_FOUND, "not_found"),
        }
    }
}
fn mime(extension: &str) -> &'static str {
    const TYPES: &[(&str, &str)] = &[
        ("html", "text/html; charset=utf-8"),
        ("js", "text/javascript"),
        ("mjs", "text/javascript"),
        ("css", "text/css"),
        ("json", "application/json"),
        ("svg", "image/svg+xml"),
        ("png", "image/png"),
        ("ico", "image/x-icon"),
        ("woff2", "font/woff2"),
        ("woff", "font/woff"),
    ];
    TYPES
        .iter()
        .find(|(suffix, _)| *suffix == extension)
        .map_or("application/octet-stream", |(_, mime)| mime)
}
