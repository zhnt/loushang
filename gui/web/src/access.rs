//! Isolated foreground listener. The default Web adapter never sees this login.
mod lifetime;
mod policy;
use crate::http::{failure, response, Service};
use http_body_util::{BodyExt, Full, Limited};
use hyper::{
    body::{Bytes, Incoming},
    Method, Request, Response, StatusCode,
};
use lifetime::Lifetime;
use loushang_app_client::frontend::{
    activity::operations::{Action, Activity},
    Backend,
};
use serde::Deserialize;
use serde_json::{json, Value};
use std::{io::Write, net::SocketAddr, path::PathBuf, sync::Arc, time::Duration};

pub(crate) struct Access {
    lifetime: Arc<Lifetime>,
    activity: Activity,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Login {
    code: String,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Operation {
    id: String,
    request: Action,
}

type Reply = Response<Full<Bytes>>;
fn denied() -> Reply {
    failure(StatusCode::FORBIDDEN, "forbidden")
}
fn result(value: Value) -> Reply {
    response(
        StatusCode::OK,
        json!({"result":value}).to_string(),
        "application/json",
    )
}

impl Access {
    pub fn close(&self) {
        self.lifetime.close();
        self.activity.stop()
    }
    pub async fn handle(
        &self,
        host: &Service,
        request: Request<Incoming>,
        address: SocketAddr,
        peer: SocketAddr,
    ) -> Reply {
        if !policy::permitted(&request, address, peer) {
            return denied();
        }
        let path = request.uri().path().to_owned();
        if request.method() == Method::GET {
            let mut reply = host.asset(&path).await;
            reply.headers_mut().insert(
                "cross-origin-opener-policy",
                hyper::header::HeaderValue::from_static("same-origin"),
            );
            return reply;
        }
        let token = policy::unique(&request, "x-loushang-tab")
            .unwrap_or_default()
            .to_owned();
        if path != "/api/access" && !self.lifetime.current(&token) {
            return denied();
        }
        let limit = if path == "/api/loushang" {
            1_000_000
        } else {
            4096
        };
        let Ok(Ok(body)) = tokio::time::timeout(
            Duration::from_secs(5),
            Limited::new(request.into_body(), limit).collect(),
        )
        .await
        else {
            return denied();
        };
        let bytes = body.to_bytes();
        match path.as_str() {
            "/api/access" => {
                let Ok(login) = serde_json::from_slice::<Login>(&bytes) else {
                    return denied();
                };
                self.lifetime
                    .login(&login.code)
                    .map_or_else(denied, |tab| result(json!({"tab":tab})))
            }
            "/api/exit" if self.lifetime.current(&token) => {
                self.close();
                let _ = host.stop.send(true);
                result(Value::Null)
            }
            "/api/activity" => {
                let Ok(op) = serde_json::from_slice::<Operation>(&bytes) else {
                    return denied();
                };
                self.lifetime
                    .admit(&token, || {
                        self.activity
                            .service_request(host.backend.clone(), op.id, op.request)
                            .ok()
                    })
                    .map_or_else(denied, result)
            }
            "/api/loushang" => {
                let Ok(value) = serde_json::from_slice::<Value>(&bytes) else {
                    return denied();
                };
                if !policy::business(&value) || !self.lifetime.current(&token) {
                    return denied();
                }
                self.control(host.backend.clone(), &token, value).await
            }
            _ => denied(),
        }
    }
    async fn control(&self, backend: Backend, token: &str, value: Value) -> Reply {
        let waiting = self.lifetime.request();
        let Some(permits) = self.lifetime.reserve().await else {
            return failure(StatusCode::SERVICE_UNAVAILABLE, "host_unavailable");
        };
        let check = waiting.admission(token.to_owned());
        let reply = tokio::task::spawn_blocking(move || {
            let _permits = permits;
            backend.call_if_current(value, check)
        })
        .await;
        if !self.lifetime.current(token) {
            return denied();
        }
        match reply {
            Ok(Ok(value)) => result(value),
            Ok(Err(code)) => failure(StatusCode::BAD_REQUEST, &code),
            Err(_) => failure(StatusCode::SERVICE_UNAVAILABLE, "host_unavailable"),
        }
    }
}

pub async fn serve(root: PathBuf, dist: Option<PathBuf>) -> crate::Result<()> {
    let mut terminal = std::fs::OpenOptions::new().write(true).open("/dev/tty")?;
    let assets = crate::assets(dist)?.ok_or("missing Web assets")?;
    let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await?;
    let address = listener.local_addr()?;
    let code = lifetime::random::<16>()?;
    writeln!(
        terminal,
        "Loushang Web   http://{address}/\nLogin (120s)   {code}"
    )?;
    let lifetime = Arc::new(Lifetime::new(code));
    let (stop, stopped) = tokio::sync::watch::channel(false);
    let service = Arc::new(Service {
        dist: Some(assets),
        backend: Backend::new(root)
            .with_service_discovery()
            .with_service_activity(),
        stop: stop.clone(),
        management_token: None,
        access: Some(Access {
            lifetime: lifetime.clone(),
            activity: Activity::default(),
        }),
    });
    let timer = tokio::spawn(async move {
        lifetime.expire().await;
        let _ = stop.send(true);
    });
    let outcome = crate::accept(listener, stopped, service.clone()).await;
    if let Some(access) = &service.access {
        access.close()
    }
    timer.abort();
    outcome
}
