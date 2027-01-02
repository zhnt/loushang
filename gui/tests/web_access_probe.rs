//! Manual-only source probe linked against the Web lockfile dependencies.
pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;
mod lifetime {
    include!("../web/src/access/lifetime.rs");
    pub fn past(life: &Lifetime) {
        life.state.lock().unwrap().deadline = std::time::Instant::now();
    }
}
#[path = "../web/src/access/policy.rs"]
mod policy;
use hyper::Request;
use lifetime::Lifetime;
use std::sync::Arc;

#[test]
fn exact_origin_and_route() {
    let address = "127.0.0.1:15000".parse().unwrap();
    let post = || {
        Request::builder()
            .method("POST")
            .uri("/api/access")
            .header("host", "127.0.0.1:15000")
            .header("content-type", "application/json")
            .header("x-loushang-client", "1")
    };
    let same = || post().header("origin", "http://127.0.0.1:15000");
    assert!(policy::permitted(
        &same().body(()).unwrap(),
        address,
        address
    ));
    for request in [
        post(),
        post().header("origin", "null"),
        post().header("origin", "http://localhost:15000"),
        same().header("origin", "http://127.0.0.1:15000"),
        same().header("host", "localhost:15000"),
        same().header("forwarded", "x"),
        same().uri("/api/access?x=y"),
        same().method("OPTIONS"),
    ] {
        assert!(!policy::permitted(
            &request.body(()).unwrap(),
            address,
            address
        ));
    }
    for action in ["connect", "status", "start", "restart", "stop"] {
        assert_eq!(
            policy::business(&serde_json::json!({"operation":"manage","action":action})),
            matches!(action, "connect" | "status")
        );
    }
}

#[tokio::test]
async fn single_login_expiry_and_queued_dispatch() {
    let life = Arc::new(Lifetime::new("single".into()));
    let attempts: Vec<_> = (0..8)
        .map(|_| {
            let l = life.clone();
            std::thread::spawn(move || l.login("single"))
        })
        .collect();
    let keys: Vec<_> = attempts
        .into_iter()
        .filter_map(|h| h.join().unwrap())
        .collect();
    assert_eq!(keys.len(), 1);
    let key = keys[0].clone();
    assert!(!Lifetime::new("other".into()).current(&key));
    let waiting = life.request();
    let check = waiting.admission(key.clone());
    drop(waiting);
    assert!(!check());
    let active = life.reserve().await.unwrap();
    let mut pending = Vec::new();
    for _ in 0..7 {
        let l = life.clone();
        pending.push(tokio::spawn(async move { l.reserve().await }));
    }
    tokio::task::yield_now().await;
    assert!(life.reserve().await.is_none());
    assert!(life.admit(&key, || Some(())).is_some());
    let next = life.request();
    let check = next.admission(key.clone());
    lifetime::past(&life);
    life.expire().await;
    assert!(!check());
    life.close();
    drop(active);
    for worker in pending {
        assert!(worker.await.unwrap().is_none())
    }
    assert!(!life.current(&key));
}
