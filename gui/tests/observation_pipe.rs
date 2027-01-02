//! Standalone Linux interoperability probe, linked against the actual client.
use loushang_app_client::observation::{pairing, ActivitySource};
use std::time::Duration;

fn main() {
    let mut args = std::env::args().skip(1);
    match args.next().as_deref() {
        Some("watch") => {
            let mut seen = Vec::new();
            let outcome = pairing::watch(
                || true,
                |code| println!("{code}"),
                |data| {
                    if seen.last().map(Vec::as_slice) != Some(data) {
                        println!("sample {data:?}");
                        seen.push(data.to_vec());
                    }
                },
            );
            assert!(outcome.is_err());
            assert_eq!(seen, [vec![0], vec![1]]);
        }
        Some("share") => {
            let source = ActivitySource::default();
            let worker = source.clone();
            let thread = std::thread::spawn(move || {
                for _ in 0..100 {
                    worker.confirm(["0", "18446744073709551615"].into_iter());
                    std::thread::sleep(Duration::from_millis(20));
                }
                worker.close();
            });
            assert!(
                pairing::share(&args.next().unwrap(), &source, || true, |send| send()).is_err()
            );
            thread.join().unwrap();
        }
        _ => panic!("watch or share expected"),
    }
}
#[cfg(test)]
mod checks {
    use loushang_app_client::observation::ActivityReader;
    fn frame(tag: u8, id: u8, cursors: &[u64]) -> Vec<u8> {
        let mut body = vec![tag];
        body.extend([id; 16]);
        body.extend(cursors.iter().flat_map(|v| v.to_be_bytes()));
        [u32::to_be_bytes(body.len() as u32).to_vec(), body].concat()
    }

    #[test]
    fn empty_and_max_width() {
        for data in [vec![], vec![u64::MAX; 64]] {
            let input = [frame(b'H', 1, &[]), frame(b'D', 2, &data)].concat();
            let mut reader = ActivityReader::open(input.as_slice(), Vec::new()).unwrap();
            assert_eq!(reader.read().unwrap(), data);
        }
    }

    #[test]
    fn fail_closed() {
        for bad in [
            frame(b'H', 3, &[2]),
            frame(b'D', 2, &[2]),
            frame(b'D', 3, &[1]),
            frame(b'D', 3, &[]),
            frame(b'D', 3, &[2; 65]),
            545u32.to_be_bytes().to_vec(),
        ] {
            let input = [
                frame(b'H', 1, &[]),
                frame(b'D', 2, &[2]),
                bad,
                frame(b'D', 4, &[3]),
            ]
            .concat();
            let mut reader = ActivityReader::open(input.as_slice(), Vec::new()).unwrap();
            assert_eq!(reader.read().unwrap(), &[2]);
            assert!(reader.read().is_err());
            assert!(reader.read().is_err());
        }
        assert!(ActivityReader::open(frame(b'D', 1, &[]).as_slice(), Vec::new()).is_err());
    }
}
