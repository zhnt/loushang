//! Explicit two-process probe. No desktop runtime or display required.
use loushang_app_client::frontend::{activity::ServiceShare, Backend};
use loushang_app_client::observation::service;
use std::io::{self, BufRead};
use std::time::{Duration, Instant};
fn main() {
    let mut args = std::env::args().skip(1);
    if args.next().unwrap() == "watch" {
        let start = Instant::now();
        let mut total = 0;
        let result = service::watch(
            || start.elapsed() < Duration::from_secs(50),
            |code| println!("{code}"),
            |pid, _| {
                println!("confirm {pid}");
                true
            },
            |values| {
                total += 1;
                println!("sample {}", values.len());
            },
        );
        assert!(result.is_err() && total > 0);
        return;
    }
    let mut lines = io::stdin().lock().lines();
    let backend = Backend::new(std::env::current_dir().unwrap()).with_service_activity();
    let mut input = || lines.next().unwrap().unwrap();
    let (first, second, close) = (input(), input(), input());
    let snapshot = |request: &str| backend.call(request.parse().unwrap()).unwrap();
    let epoch = snapshot(&first)["connectionEpoch"]
        .as_str()
        .unwrap()
        .to_owned();
    assert_eq!(snapshot(&second)["connectionEpoch"], epoch);
    let (id, path, code) = (
        args.next().unwrap(),
        args.next().unwrap(),
        args.next().unwrap(),
    );
    let origin = backend.clone();
    let worker = std::thread::spawn(move || {
        origin.share_service_activity(
            ServiceShare {
                view_id: &id,
                workspace: &path,
                epoch: &epoch,
                code: &code,
            },
            || true,
            |pid, _| {
                println!("confirm {pid}");
                true
            },
            |_| println!("ready"),
        )
    });
    assert_eq!(input(), "close");
    snapshot(&close);
    assert_eq!(
        snapshot(&first)["connectionEpoch"],
        snapshot(&second)["connectionEpoch"]
    );
    worker.join().unwrap().unwrap();
}
