//! An idle controller copies no cursors. Only a full poll can satisfy a pull.
use std::io;
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

#[derive(Default)]
enum Pending {
    #[default]
    Idle,
    Waiting,
    Ready(Vec<u64>),
    Closed,
}

#[derive(Clone, Default)]
pub struct ActivitySource(
    Arc<Mutex<Pending>>,
    #[cfg(feature = "frontend")] pub(crate) Option<Arc<Mutex<super::service::Source>>>,
    #[cfg(feature = "frontend")] pub(crate) Option<super::handoff::Receipt>,
);

impl ActivitySource {
    #[cfg(feature = "frontend")]
    pub(crate) fn for_view(enabled: bool) -> Self {
        Self(Arc::default(), enabled.then(Arc::default), None)
    }

    pub fn confirm<'a>(&self, cursors: impl Iterator<Item = &'a str>) {
        let Ok(mut state) = self.0.try_lock() else {
            return;
        };
        if !matches!(*state, Pending::Waiting) {
            return;
        }
        let values = cursors
            .take(65)
            .map(str::parse::<u64>)
            .collect::<Result<Vec<_>, _>>();
        *state = match values {
            Ok(v) if v.len() <= 64 => Pending::Ready(v),
            _ => Pending::Closed,
        };
    }

    pub fn close(&self) {
        #[cfg(feature = "frontend")]
        if let Some(binding) = &self.1 {
            if let Ok(mut source) = binding.lock() {
                *source = Default::default();
            }
        }
        if let Ok(mut state) = self.0.lock() {
            *state = Pending::Closed;
        }
    }

    pub(super) fn fresh(
        &self,
        alive: &impl Fn() -> bool,
        submit: impl FnOnce(&[u64]) -> io::Result<()>,
    ) -> io::Result<()> {
        let deadline = Instant::now() + Duration::from_secs(4);
        let closed = || io::Error::from(io::ErrorKind::BrokenPipe);
        {
            let mut state = self.0.lock().map_err(|_| closed())?;
            if matches!(*state, Pending::Closed) {
                return Err(closed());
            }
            *state = Pending::Waiting;
        }
        loop {
            if !alive() || Instant::now() >= deadline {
                return Err(closed());
            }
            {
                let mut state = self.0.lock().map_err(|_| closed())?;
                match &*state {
                    Pending::Ready(values) => {
                        let result = submit(values);
                        *state = Pending::Idle;
                        return result;
                    }
                    Pending::Waiting => (),
                    _ => return Err(closed()),
                }
            }
            std::thread::sleep(Duration::from_millis(20));
        }
    }
}
