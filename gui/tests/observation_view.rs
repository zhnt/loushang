//! Explicit managed-workspace acceptance against the real desktop Backend.
use loushang_app_client::frontend::Backend;
use std::io::{self, BufRead};
use std::sync::mpsc;

fn main() {
    let mut lines = io::stdin().lock().lines();
    let backend = Backend::new(std::env::current_dir().unwrap());
    let first = lines.next().unwrap().unwrap();
    let second = lines.next().unwrap().unwrap();
    let close = lines.next().unwrap().unwrap();
    let snapshot = |request: &str| backend.call(request.parse().unwrap()).unwrap();
    let epoch = snapshot(&first)["connectionEpoch"]
        .as_str()
        .unwrap()
        .to_owned();
    assert_eq!(snapshot(&second)["connectionEpoch"], epoch);
    let mut args = std::env::args().skip(1);
    let id = args.next().unwrap();
    let path = args.next().unwrap();
    let code = args.next().unwrap();
    assert!(backend
        .share_activity(&id, &path, "0", &code, || true, |write| write())
        .is_err());
    let source = backend.clone();
    let (sent, received) = mpsc::channel();
    let worker = std::thread::spawn(move || {
        source.share_activity(
            &id,
            &path,
            &epoch,
            &code,
            || true,
            |write| {
                write()?;
                sent.send(()).unwrap();
                Ok(())
            },
        )
    });
    received
        .recv_timeout(std::time::Duration::from_secs(6))
        .unwrap();
    // A second registration still owns the same controller. Reopening the
    // original id under the same epoch cannot revive its old grant.
    snapshot(&close);
    assert_eq!(
        snapshot(&first)["connectionEpoch"],
        snapshot(&second)["connectionEpoch"]
    );
    assert!(worker.join().unwrap().is_err());
    assert!(received.try_recv().is_err());
}
