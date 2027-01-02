//! Borrow one existing local registration, without retaining or renewing its view.
pub mod operations;
use super::{Backend, Target};
use crate::observation::pairing;
use std::{io, sync::Arc};

impl Backend {
    pub fn share_activity(
        &self,
        view_id: &str,
        workspace: &str,
        epoch: &str,
        code: &str,
        alive: impl Fn() -> bool,
        authorize: impl Fn(&mut dyn FnMut() -> io::Result<()>) -> io::Result<()>,
    ) -> io::Result<()> {
        let denied = || io::Error::from(io::ErrorKind::PermissionDenied);
        let (source, registration) = {
            let views = self.views.try_lock().map_err(|_| denied())?;
            let entry = views.entries.get(view_id).ok_or_else(denied)?;
            if self.tunnel.is_some()
                || !matches!(entry.view.target, Target::Local(_))
                || entry.selector != workspace
                || entry.view.epoch.to_string() != epoch
                || !entry.active()
            {
                return Err(denied());
            }
            (
                entry.view.activity.clone(),
                Arc::downgrade(&entry.registration),
            )
        };
        pairing::share(
            code,
            &source,
            || alive() && registration.strong_count() > 0,
            |send| {
                let views = self.views.try_lock().map_err(|_| denied())?;
                let entry = views.entries.get(view_id).ok_or_else(denied)?;
                if !registration.ptr_eq(&Arc::downgrade(&entry.registration)) || !entry.active() {
                    return Err(denied());
                }
                authorize(send)
            },
        )
    }
}

/// Selection captured by the desktop for this single offer.
pub struct ServiceShare<'a> {
    pub view_id: &'a str,
    pub workspace: &'a str,
    pub epoch: &'a str,
    pub code: &'a str,
}
impl Backend {
    pub fn share_service_activity(
        &self,
        selection: ServiceShare<'_>,
        alive: impl Fn() -> bool,
        consent: impl FnOnce(i32, std::time::Instant) -> bool,
        started: impl FnOnce(i32),
    ) -> io::Result<()> {
        let denied = || io::Error::from(io::ErrorKind::PermissionDenied);
        let (slot, registration) = {
            let views = self.views.try_lock().map_err(|_| denied())?;
            let entry = views.entries.get(selection.view_id).ok_or_else(denied)?;
            if self.tunnel.is_some()
                || !matches!(entry.view.target, Target::Local(_))
                || entry.selector != selection.workspace
                || entry.view.epoch.to_string() != selection.epoch
                || !entry.active()
            {
                return Err(denied());
            }
            (
                entry.view.activity.1.clone().ok_or_else(denied)?,
                Arc::downgrade(&entry.registration),
            )
        };
        let source = slot.lock().map_err(|_| denied())?.clone();
        let current = || {
            alive()
                && self.views.try_lock().is_ok_and(|views| {
                    views.entries.get(selection.view_id).is_some_and(|entry| {
                        entry.active()
                            && entry.selector == selection.workspace
                            && entry.view.epoch.to_string() == selection.epoch
                            && registration.ptr_eq(&Arc::downgrade(&entry.registration))
                            && slot.try_lock().is_ok_and(|s| *s == source)
                    })
                })
        };
        crate::observation::service::share(selection.code, &source, current, consent, started)
    }
}
