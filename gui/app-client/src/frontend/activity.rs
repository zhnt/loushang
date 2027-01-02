//! Borrow one existing local registration, without retaining or renewing its view.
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
            let entry = views.get(view_id).ok_or_else(denied)?;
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
                let entry = views.get(view_id).ok_or_else(denied)?;
                if !registration.ptr_eq(&Arc::downgrade(&entry.registration)) || !entry.active() {
                    return Err(denied());
                }
                authorize(send)
            },
        )
    }
}
