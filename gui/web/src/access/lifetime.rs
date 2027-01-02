// One interactive login per short-lived listener. Browser state is never persisted.
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use tokio::sync::{OwnedSemaphorePermit, Semaphore};

pub struct Lifetime {
    state: Mutex<State>,
    capacity: Arc<Semaphore>,
    serial: Arc<Semaphore>,
}
struct State {
    code: Option<String>,
    session: Option<String>,
    deadline: Instant,
    limit: Instant,
}

pub fn random<const N: usize>() -> crate::Result<String> {
    let mut bytes = [0u8; N];
    getrandom::getrandom(&mut bytes).map_err(|_| "secure random unavailable")?;
    Ok(bytes.iter().map(|b| format!("{b:02x}")).collect())
}
impl State {
    fn valid(&self, token: &str) -> bool {
        self.session.as_deref() == Some(token) && Instant::now() < self.deadline
    }
    fn refresh(&mut self) {
        self.deadline = self.limit.min(Instant::now() + Duration::from_secs(300));
    }
}

impl Lifetime {
    pub fn new(code: String) -> Self {
        let deadline = Instant::now() + Duration::from_secs(120);
        Self {
            state: Mutex::new(State {
                code: Some(code),
                session: None,
                deadline,
                limit: deadline,
            }),
            capacity: Arc::new(Semaphore::new(8)),
            serial: Arc::new(Semaphore::new(1)),
        }
    }
    pub fn login(&self, code: &str) -> Option<String> {
        let mut s = self.state.lock().ok()?;
        if s.code.as_deref() != Some(code) || Instant::now() >= s.deadline {
            return None;
        }
        let token = random::<32>().ok()?;
        s.code = None;
        s.limit = Instant::now() + Duration::from_secs(8 * 60 * 60);
        s.refresh();
        s.session = Some(token.clone());
        Some(token)
    }
    pub fn current(&self, token: &str) -> bool {
        self.state.lock().is_ok_and(|s| s.valid(token))
    }
    pub fn admit<T>(&self, token: &str, f: impl FnOnce() -> Option<T>) -> Option<T> {
        let mut s = self.state.lock().ok()?;
        if !s.valid(token) {
            return None;
        }
        let value = f()?;
        s.refresh();
        Some(value)
    }
    pub fn close(&self) {
        if let Ok(mut s) = self.state.lock() {
            s.code = None;
            s.session = None;
            s.deadline = Instant::now();
        }
        self.serial.close();
        self.capacity.close();
    }
    pub async fn expire(&self) {
        loop {
            let Ok(next) = self.state.lock().map(|s| s.deadline) else {
                return;
            };
            if next <= Instant::now() {
                return;
            }
            tokio::time::sleep_until(next.into()).await;
        }
    }
    pub async fn reserve(&self) -> Option<(OwnedSemaphorePermit, OwnedSemaphorePermit)> {
        let quota = self.capacity.clone().try_acquire_owned().ok()?;
        Some((quota, self.serial.clone().acquire_owned().await.ok()?))
    }
    pub fn request(self: &Arc<Self>) -> Waiting {
        Waiting {
            lifetime: self.clone(),
            cancelled: Arc::default(),
        }
    }
}

pub struct Waiting {
    lifetime: Arc<Lifetime>,
    cancelled: Arc<std::sync::atomic::AtomicBool>,
}
impl Waiting {
    pub fn admission(&self, token: String) -> impl FnOnce() -> bool + Send + 'static {
        let life = self.lifetime.clone();
        let cancelled = self.cancelled.clone();
        move || {
            life.admit(&token, || {
                (!cancelled.load(std::sync::atomic::Ordering::Acquire)).then_some(())
            })
            .is_some()
        }
    }
}
impl Drop for Waiting {
    fn drop(&mut self) {
        let _guard = self.lifetime.state.lock();
        self.cancelled
            .store(true, std::sync::atomic::Ordering::Release);
    }
}
