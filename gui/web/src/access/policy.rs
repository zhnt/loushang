use hyper::{Method, Request};
use serde_json::Value;
use std::net::SocketAddr;

pub fn unique<'a, T>(request: &'a Request<T>, name: &str) -> Option<&'a str> {
    let mut values = request.headers().get_all(name).iter();
    let value = values.next()?.to_str().ok()?;
    values.next().is_none().then_some(value)
}

pub fn permitted<T>(request: &Request<T>, address: SocketAddr, peer: SocketAddr) -> bool {
    let uri = request.uri();
    if !address.ip().is_loopback()
        || !peer.ip().is_loopback()
        || uri.authority().is_some()
        || uri.scheme().is_some()
        || uri.query().is_some()
        || !uri.path().starts_with('/')
        || uri.path().starts_with("//")
        || unique(request, "host") != Some(address.to_string().as_str())
        || request
            .headers()
            .keys()
            .any(|name| name == "forwarded" || name.as_str().starts_with("x-forwarded-"))
    {
        return false;
    }
    let origin = format!("http://{address}");
    let same = unique(request, "origin") == Some(origin.as_str());
    match *request.method() {
        Method::GET => !request.headers().contains_key("origin") || same,
        Method::POST => {
            same && unique(request, "content-type") == Some("application/json")
                && unique(request, "x-loushang-client") == Some("1")
        }
        _ => false,
    }
}
pub fn business(value: &Value) -> bool {
    match value["operation"].as_str() {
        Some(
            "account" | "preferences" | "remember-workspace" | "environment" | "workspace" | "live",
        ) => true,
        Some("manage") => matches!(value["action"].as_str(), Some("connect" | "status")),
        _ => false,
    }
}
