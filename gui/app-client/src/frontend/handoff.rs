//! Short-lived registration ownership; the application remains the sole controller authority.
use super::{AppClient, Backend, Target, View, ViewRegistration};
use crate::observation::handoff::{self, Receipt};
use std::{io, sync::Arc, time::Instant};

fn denied() -> io::Error {
    io::ErrorKind::PermissionDenied.into()
}

struct Reservation<'a>(&'a Backend);
impl Drop for Reservation<'_> {
    fn drop(&mut self) {
        if let Ok(mut table) = self.0.views.lock() {
            table.reserved -= 1;
        }
    }
}
impl Backend {
    pub(super) fn take_control(&self, receipt: Receipt) -> io::Result<(String, String)> {
        if !self.service_activity || self.tunnel.is_some() {
            return Err(denied());
        }
        let current = || {
            self.configured_record()
                .and_then(|r| self.host_target(r))
                .ok()
                .flatten()
        };
        let target = current().ok_or_else(denied)?;
        {
            let mut table = self.views.lock().map_err(|_| denied())?;
            table.entries.retain(|_, v| v.active());
            if table.entries.len() + table.reserved >= 16 {
                return Err(denied());
            }
            table.reserved += 1;
        }
        let _reservation = Reservation(self);
        let epoch = {
            let mut counter = self.next_view_epoch.lock().map_err(|_| denied())?;
            *counter = counter.checked_add(1).ok_or_else(denied)?;
            *counter
        };
        let mut bytes = [0; 16];
        getrandom::getrandom(&mut bytes).map_err(|_| denied())?;
        bytes[6] = (bytes[6] & 0x0f) | 0x40;
        bytes[8] = (bytes[8] & 0x3f) | 0x80;
        let token = format!("{:032x}", u128::from_be_bytes(bytes));
        let id = format!(
            "{}-{}-{}-{}-{}",
            &token[..8],
            &token[8..12],
            &token[12..16],
            &token[16..20],
            &token[20..]
        );
        let selector = format!("@handoff-{id}");
        let alive = receipt.live.clone();
        let view = Arc::new(
            View::open(target, None, String::new(), epoch, true, Some(receipt))
                .map_err(|_| denied())?,
        );
        let mut table = self.views.lock().map_err(|_| denied())?;
        if !alive()
            || !view.active()
            || current().as_ref() != Some(&view.target)
            || table.entries.contains_key(&id)
            || AppClient::target_binding(view.target.borrow()).ok() != Some(view.credential_binding)
        {
            return Err(denied());
        }
        table.entries.insert(
            id.clone(),
            ViewRegistration {
                selector: selector.clone(),
                workspace_scope: None,
                view,
                last_seen: Instant::now(),
                registration: Arc::new(()),
            },
        );
        Ok((id, selector))
    }

    pub(super) fn give_control(
        &self,
        id: &str,
        path: &str,
        epoch: &str,
        live: impl Fn() -> bool,
        show: impl FnOnce(String),
        approve: impl FnOnce(i32, &str) -> bool,
    ) -> io::Result<()> {
        let (slot, registration, original) = {
            let table = self.views.lock().map_err(|_| denied())?;
            let entry = table.entries.get(id).ok_or_else(denied)?;
            if !self.service_activity
                || self.tunnel.is_some()
                || !matches!(entry.view.target, Target::Local(_))
                || entry.selector != path
                || entry.view.epoch.to_string() != epoch
                || !entry.active()
            {
                return Err(denied());
            }
            (
                entry.view.activity.1.clone().ok_or_else(denied)?,
                Arc::downgrade(&entry.registration),
                Arc::downgrade(&entry.view),
            )
        };
        let source = slot.lock().map_err(|_| denied())?.clone();
        let valid = |entry: &ViewRegistration| {
            entry.active()
                && registration.ptr_eq(&Arc::downgrade(&entry.registration))
                && slot.lock().is_ok_and(|s| *s == source)
        };
        let current = || {
            live()
                && self
                    .views
                    .lock()
                    .is_ok_and(|t| t.entries.get(id).is_some_and(valid))
        };
        handoff::give(&source, current, show, |pid, mux| {
            if !approve(pid, mux) {
                return false;
            }
            // Serialize the last check with ordinary opens, including workspace operations.
            let Ok(_guard) = self.requests.lock() else {
                return false;
            };
            let Ok(mut table) = self.views.lock() else {
                return false;
            };
            let Some(entry) = table.entries.get(id) else {
                return false;
            };
            if !live()
                || !valid(entry)
                || entry.view.mux != mux
                || self
                    .configured_record()
                    .and_then(|r| self.host_target(r))
                    .ok()
                    .flatten()
                    .as_ref()
                    != Some(&entry.view.target)
                || AppClient::target_binding(entry.view.target.borrow()).ok()
                    != Some(entry.view.credential_binding)
            {
                return false;
            }
            let target = entry.view.target.clone();
            if !table.protected(&target, mux) {
                if table.retired.len() >= 16 {
                    return false;
                }
                table.retired.push((target, mux.to_owned()));
            }
            true
        })?;
        // Invalidate all aliases before returning K to the presentation.
        let mut table = self.views.lock().map_err(|_| denied())?;
        table
            .entries
            .retain(|_, v| !original.ptr_eq(&Arc::downgrade(&v.view)));
        Ok(())
    }
}
