//! Process boundary for the managed six-direction control probe. No model calls.
use loushang_app_client::frontend::{
    activity::operations::{Action, Activity},
    Backend,
};
use serde_json::{json, Value};
use std::{
    io::{self, BufRead},
    time::{Duration, Instant},
};

fn main() {
    let backend = Backend::new(std::env::current_dir().unwrap()).with_service_activity();
    let activity = Activity::default();
    let mut lines = io::stdin().lock().lines();
    let mut input = || lines.next().unwrap().unwrap();
    let live = |id: &str, path: &str, action: &str| {
        backend.call(
            json!({"operation":"live","viewId":id,"workspace":path,"action":action,"input":{}}),
        )
    };
    let snapshot = |id: &str, path: &str| live(id, path, "snapshot").expect("snapshot");
    let call = |id: &str, action| {
        activity
            .request(backend.clone(), id.into(), action)
            .expect("operation")
    };
    let poll = |op: &str, want: &str, id: &str, path: &str| -> Value {
        let start = Instant::now();
        loop {
            let state = call(op, Action::Status);
            if state["phase"] == want {
                return state;
            }
            assert!(
                state["phase"] != "disconnected" && start.elapsed() < Duration::from_secs(90),
                "waiting for {want}"
            );
            if !id.is_empty() {
                snapshot(id, path);
            }
            std::thread::sleep(Duration::from_millis(250));
        }
    };
    let op = "a".repeat(36);
    let first = std::env::args().nth(1).as_deref() == Some("first");
    let (id, path) = if first {
        let id = "1".repeat(36);
        let path = "@temporary";
        let old = snapshot(&id, path);
        assert!(old["sessions"].as_array().is_some_and(|s| !s.is_empty()));
        for i in 2..=16 {
            assert_eq!(
                snapshot(&format!("{i:036x}"), path)["connectionEpoch"],
                old["connectionEpoch"]
            );
        }
        assert!(live(&"e".repeat(36), path, "snapshot").is_err());
        for i in 3..=16 {
            live(&format!("{i:036x}"), path, "close").unwrap();
        }
        (id, path.to_owned())
    } else {
        let code = input();
        call(&op, Action::Receive { code });
        poll(&op, "confirm", "", "");
        call(&op, Action::Confirm);
        let result = poll(&op, "received", "", "");
        let id = result["viewId"].as_str().unwrap();
        let path = result["workspace"].as_str().unwrap();
        for action in ["create", "create-composed", "client-directory-reference"] {
            assert!(live(id, path, action).is_err())
        }
        assert!(live(&"e".repeat(36), path, "snapshot").is_err());
        (id.to_owned(), path.to_owned())
    };
    let state = snapshot(&id, &path);
    assert!(!state["sessions"].as_array().unwrap().is_empty());
    println!("ready");
    if std::env::args().nth(1).as_deref() == Some("last") {
        live(&id, &path, "close").unwrap();
        println!("closed");
        return;
    }
    let offer = "b".repeat(36);
    call(
        &offer,
        Action::Give {
            view_id: id.clone(),
            workspace: path.clone(),
            epoch: state["connectionEpoch"].as_str().unwrap().into(),
        },
    );
    let code = poll(&offer, "waiting", &id, &path);
    println!("{}", code["code"].as_str().unwrap());
    poll(&offer, "confirm", &id, &path);
    call(&offer, Action::Confirm);
    poll(&offer, "transferred", "", "");
    if first {
        assert!(live(&"e".repeat(36), &path, "snapshot").is_err());
        live(&format!("{:036x}", 2), &path, "close").unwrap();
    }
    live(&id, &path, "close").unwrap();
    assert!(live(&id, &path, "snapshot").is_err());
    println!("closed");
}
